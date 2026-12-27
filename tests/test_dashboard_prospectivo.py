"""Testes locais. Não executa o aplicativo nem se conecta à rede."""

import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from frontend import presentation
import pandas as pd
from frontend.analytics import (
    prepare_forecasts,
    latest_forecast_series,
    next_week_prediction,
)

tz = "America/Sao_Paulo"
now = pd.Timestamp("2026-12-26 22:45", tz=tz)
base = dict(
    inicio_semana_alvo="2026-12-27",
    inicio_semana_t="2026-12-13",
    horizonte=2,
    gerado_em="2026-12-27T01:40:00Z",
    criado_em="2026-12-27T01:40:00Z",
    data_corte="2026-12-19",
    data_limite_clima="2026-12-19",
    previsto=5.25,
    observado=None,
    nivel_previsto="alerta",
    tipo_previsao="prospectiva",
    limiar_atencao=2,
    limiar_alerta=4,
    clima_essencial_completo=True,
    execucao_id="simulado",
)


def frame(*rows):
    return prepare_forecasts(pd.DataFrame(rows))[0]


def pick(**kw):
    return next_week_prediction(frame(dict(base, **kw)), now)[1]


class Checks(unittest.TestCase):
    def test_semana(self):
        target, row = next_week_prediction(frame(base), now)
        self.assertEqual(str(target), "2026-12-27")
        self.assertEqual(row.previsto, 5.25)

    def test_domingo(self):
        target, row = next_week_prediction(
            frame(base), pd.Timestamp("2026-12-27T03:00Z")
        )
        self.assertEqual(str(target), "2027-01-03")
        self.assertIsNone(row)

    def test_vencida(self):
        self.assertIsNone(pick(inicio_semana_alvo="2026-10-04"))

    def test_reconstrucao(self):
        self.assertIsNone(pick(tipo_previsao="reconstruida"))

    def test_futuro(self):
        self.assertIsNone(pick(gerado_em="2026-12-27T02:00Z"))

    def test_corte(self):
        self.assertIsNone(pick(gerado_em="2026-12-19T20:00Z"))
        self.assertIsNone(pick(data_corte="2026-12-20"))
        self.assertIsNone(pick(inicio_semana_t="2026-12-12"))

    def test_clima(self):
        self.assertIsNone(pick(clima_essencial_completo=False))
        self.assertIsNone(pick(data_limite_clima="2026-12-20"))

    def test_classificacao(self):
        self.assertIsNone(pick(nivel_previsto="normal"))
        self.assertIsNone(pick(previsto=float("nan")))
        self.assertEqual(pick(previsto=4).previsto, 4)

    def test_hora_utc_sem_fuso(self):
        self.assertIsNotNone(pick(gerado_em="2026-12-27 01:40:00"))

    def test_vazio(self):
        self.assertIsNone(next_week_prediction(pd.DataFrame(), now)[1])

    def test_historico_separado(self):
        hist = dict(
            base,
            horizonte=1,
            execucao_id="anterior",
            tipo_previsao="reconstruida",
            inicio_semana_alvo="2026-09-27",
            criado_em="2026-10-30T00:00:00Z",
        )
        p = frame(hist, base)
        self.assertEqual(
            latest_forecast_series(p[p.tipo_previsao == "reconstruida"])
            .iloc[0]
            .execucao_id,
            "anterior",
        )
        self.assertEqual(next_week_prediction(p, now)[1].execucao_id, "simulado")

    def test_cartao_simulado(self):
        st = Mock()
        with patch.object(presentation, "st", st), patch.object(
            presentation,
            "next_week_prediction",
            side_effect=lambda f, n: next_week_prediction(f, now),
        ):
            presentation.render_prediction(frame(base))
            self.assertIn("5,25", st.markdown.call_args.args[0])
            presentation.render_prediction(
                frame(dict(base, tipo_previsao="reconstruida"))
            )
            self.assertIn("Sem previsão válida", st.info.call_args.args[0])
