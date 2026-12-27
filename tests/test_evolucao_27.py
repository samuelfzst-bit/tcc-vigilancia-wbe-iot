import pandas as pd
from frontend.evolucao import serie


def exemplo():
    return pd.DataFrame([dict(tipo_previsao="prospectiva", horizonte=2,
        gerado_em="2026-12-27T17:37:00-03:00", inicio_semana_alvo="2027-01-03",
        inicio_semana_t="2026-12-20", data_corte="2026-12-26",
        data_limite_clima="2026-12-26", clima_essencial_completo=True,
        previsto=9.21, nivel_previsto="alerta", limiar_atencao=2, limiar_alerta=4,
        n_imputadas=9)])


def test_lacunas_e_horizontes():
    agora = pd.Timestamp("2026-12-27 21:00Z")
    um, dois = [serie(exemplo(), h, agora) for h in (1, 2)]
    assert um.previsto.count() == 8 and dois.previsto.count() == 7
    assert um.emitida.count() == 0 and dois.emitida.count() == 1
    assert dois.loc["2027-01-03", "emitida"] == 9.21
    assert pd.isna(dois.loc["2027-01-03", "previsto"])
    assert dois.loc["2026-11-01":"2026-11-22", "previsto"].isna().all()
    assert dois.loc["2026-12-27", "previsto"] == 13.200356
    assert serie(exemplo(), 2, agora + pd.Timedelta(days=14)).emitida.count() == 1


def test_sem_retrodatacao():
    f = exemplo()
    assert serie(f, 2, pd.Timestamp("2026-12-27 19:00Z")).emitida.count() == 0
    f["gerado_em"] = "2027-01-03T09:00:00-03:00"
    assert serie(f, 2, pd.Timestamp("2027-01-04 19:00Z")).emitida.count() == 0
