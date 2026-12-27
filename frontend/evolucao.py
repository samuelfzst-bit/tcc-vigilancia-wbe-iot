"""Reconstruções ficam fora do semáforo e da avaliação de desempenho."""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .analytics import next_week_prediction


def serie(frame, h, agora):
    dados = pd.read_csv(Path(__file__).with_name("a701_2026.csv"), parse_dates=["alvo", "corte"])
    dados = dados.loc[dados.h.eq(h)].set_index("alvo").sort_index()
    dados["tipo"] = "Simulação"
    dados.loc[dados.previsto.isna(), "tipo"] = "Cobertura insuficiente"
    dados["emitida"] = float("nan")
    dados["registro"] = ""
    if "tipo_previsao" in frame:
        reais = frame.loc[frame.tipo_previsao.eq("prospectiva") & frame.horizonte.eq(h)]
        for _, row in reais.iterrows():
            dt = pd.to_datetime(row.get("gerado_em"), utc=True, errors="coerce")
            if pd.isna(dt) or dt > agora:
                continue
            local = dt.tz_convert("America/Sao_Paulo")
            alvo, valida = next_week_prediction(row.to_frame().T, local)
            if valida is None:
                continue
            dia = pd.Timestamp(alvo)
            dados.loc[dia, ["tipo", "emitida", "registro", "corte", "imputadas", "horas"]] = [
                "Emissão prospectiva", float(row.previsto), local.strftime("%d/%m/%Y %H:%M"),
                pd.Timestamp(row.data_corte).tz_localize(None), row.get("n_imputadas"), 168,
            ]
            dados.loc[dia, "previsto"] = float("nan")
    calendario = pd.date_range(dados.index.min(), dados.index.max(), freq="W-SUN")
    return dados.reindex(calendario).fillna({"tipo": "Sem registro", "registro": ""})


def exibir(frame, show):
    st.subheader("Evolução das estimativas semanais")
    h = st.radio("Horizonte a partir do corte", [2, 1], horizontal=True,
                 format_func=lambda v: "T+2 · segunda semana" if v == 2 else "T+1 · primeira semana",
                 key="horizonte_evolucao")
    dados = serie(frame, h, pd.Timestamp.now(tz="UTC"))
    st.write("A linha azul mostra simulações feitas depois do início das semanas. "
             "Os espaços em branco indicam dados insuficientes ou semanas sem registro.")
    fig = go.Figure()
    fig.add_scatter(x=dados.index, y=dados.previsto, name="Simulação", mode="lines+markers",
                    line_color="#67c5da", connectgaps=False)
    pontos = dados.dropna(subset=["emitida"])
    if not pontos.empty:
        fig.add_scatter(x=pontos.index, y=pontos.emitida, mode="markers",
                        name="Previsão emitida antes da semana",
                        marker=dict(color="#54e2a5", symbol="diamond", size=13))
        st.write("O losango verde indica uma previsão registrada antes da semana-alvo. "
                 "A cor identifica a origem da estimativa, independentemente do nível de alerta.")
    else:
        st.caption("Sem previsão prospectiva registrada para este horizonte no recorte.")
    for y, cor, nome in [(2, "#f59e0b", "Atenção"), (4, "#ef4444", "Alerta")]:
        fig.add_hline(y=y, line_dash="dot", line_color=cor, annotation_text=f"{nome} ≥ {y}",
                      annotation_position="top left")
    fig.update_yaxes(rangemode="tozero")
    fig.update_layout(title=f"Casos estimados · T+{h}", xaxis_title="Início da semana-alvo",
                      yaxis_title="Casos", hovermode="x unified")
    show(fig, date_only=True)
    st.caption("Reconstruções complementares de outubro a dezembro de 2026 com a regra de 168 horas. "
               "As lacunas não valem zero. A contagem observada ainda não foi incorporada a esta série.")
    with st.expander("Conferir datas, cobertura e estimativas"):
        tabela = dados.sort_index(ascending=False).copy()
        tabela["valor"] = tabela.emitida.combine_first(tabela.previsto).round(2)
        tabela["corte"] = tabela.corte.dt.strftime("%d/%m/%Y")
        tabela.index = tabela.index.strftime("%d/%m/%Y")
        tabela.index.name = "Semana-alvo"
        st.dataframe(tabela[["tipo", "valor", "corte", "registro", "horas", "imputadas"]].rename(
            columns=dict(tipo="Origem", valor="Casos estimados", corte="Corte",
                         registro="Emissão (Brasília)", horas="Horas válidas", imputadas="Imputadas")),
            width="stretch")
