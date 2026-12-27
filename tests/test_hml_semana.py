"""Regressão da apresentação. Datas e valores são dados de teste."""
from unittest.mock import Mock

import pandas as pd

from frontend import presentation


def test_horizonte_e_cobertura(monkeypatch):
    st = Mock()
    monkeypatch.setattr(presentation, "st", st)
    row = dict(
        gerado_em="2026-12-27T17:37:00-03:00", inicio_semana_alvo="2027-01-03",
        inicio_semana_t="2026-12-20", data_corte="2026-12-26",
        tipo_previsao="prospectiva", horizonte=2, data_limite_clima="2026-12-26",
        clima_essencial_completo=True, previsto=9.21, nivel_previsto="alerta",
        limiar_atencao=2, limiar_alerta=4, versao_modelo="poisson_t2_a701_24h_v1",
    )

    def tela(**campos):
        st.reset_mock()
        frame = pd.DataFrame([{**row, **campos}])
        presentation.render_prediction(frame, now="2026-12-27T19:00:00-03:00")
        return " ".join(k.args[0] for k in st.mock_calls)

    texto = tela(n_imputadas=9)
    for trecho in ("9,21", "03/01/2027 a 09/01/2027", "segunda semana", "168 horas", "9 de 39"):
        assert trecho in texto
    assert "preenchidas indisponível" in tela()
    assert "0 de 39" in tela(n_imputadas=0)
    assert "Sem previsão válida" in tela(tipo_previsao="reconstruida")
    assert "Sem previsão válida" in tela(clima_essencial_completo=False)
