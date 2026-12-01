"""Agente: guarda do SQL, teto de gasto, loop de ferramentas e comandos do bot, sem rede."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from agente import analista
from agente.bot import Assinaturas, Bot, texto_ranking
from agente.orcamento import Orcamento
from agente.sql_seguro import SqlRecusado, validar

P = "proj"


@pytest.mark.parametrize("sql", [
    "DELETE FROM `proj.marts.dim_jogo` WHERE true",
    "SELECT * FROM `proj.raw.jogadores`",
    "SELECT * FROM `outro.marts.dim_jogo`",
    "SELECT 1; DROP TABLE `proj.marts.dim_jogo`",
    "SELECT * FROM dim_jogo",
    "CREATE TABLE `proj.marts.x` AS SELECT 1",
])
def test_guarda_recusa(sql):
    with pytest.raises(SqlRecusado):
        validar(sql, P)


def test_guarda_aceita_select_com_cte_e_poe_limite():
    sql = ("WITH t AS (SELECT appid FROM `proj.marts.dim_jogo` WHERE nome LIKE '%delete%') "
           "SELECT * FROM t JOIN `proj.marts.fct_jogadores_dia` USING (appid)")
    pronto = validar(sql, P)
    assert pronto.endswith("LIMIT 50")


def test_orcamento_bloqueia_no_teto_e_por_pessoa(tmp_path):
    o = Orcamento(tmp_path / "a.db", teto_mensal_usd=0.001, perguntas_por_dia=2)
    agora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
    assert o.pode_perguntar("c", agora) is None
    o.registrar("c", 1000, 100, agora)
    assert o.pode_perguntar("c", agora) is None          # US$ 0,00015 < 0,001
    o.registrar("c", 10_000, 0, agora.replace(minute=1))
    assert "limite" in o.pode_perguntar("outro", agora).lower()

    o2 = Orcamento(tmp_path / "b.db", teto_mensal_usd=5, perguntas_por_dia=2)
    o2.registrar("c", 1, 1, agora)
    o2.registrar("c", 1, 1, agora.replace(minute=5))
    assert "2 perguntas" in o2.pode_perguntar("c", agora)


class ClienteIAFalso:
    """Primeiro pede uma consulta (uma recusada, uma válida), depois responde em texto."""

    def __init__(self):
        self.chamadas = []

    def create(self, **kw):
        self.chamadas.append(kw)
        uso = SimpleNamespace(input_tokens=100, output_tokens=20)
        if len(self.chamadas) == 1:
            return SimpleNamespace(stop_reason="tool_use", usage=uso, content=[
                SimpleNamespace(type="tool_use", id="t1", input={"sql": "SELECT * FROM `proj.raw.x`", "objetivo": "x"}),
                SimpleNamespace(type="tool_use", id="t2", input={"sql": "SELECT nome FROM `proj.marts.dim_jogo`", "objetivo": "y"}),
            ])
        return SimpleNamespace(stop_reason="end_turn", usage=uso, content=[SimpleNamespace(type="text", text="Dota 2 lidera.")])


def test_loop_roda_ferramentas_e_soma_tokens():
    ia = ClienteIAFalso()
    cliente = SimpleNamespace(messages=ia)
    executadas = []

    r = analista.responder(cliente, P, lambda sql: executadas.append(sql) or [{"nome": "Dota 2"}], [], "quem lidera?")

    assert r["texto"] == "Dota 2 lidera."
    assert (r["entrada"], r["saida"]) == (200, 40)
    assert len(executadas) == 1 and "proj.marts.dim_jogo" in executadas[0]
    resultados = ia.chamadas[1]["messages"][-1]["content"]
    assert resultados[0]["is_error"] is True and resultados[1]["is_error"] is False
    assert ia.chamadas[0]["model"] == "claude-haiku-5-5"


def test_bot_ranking_sem_ia_e_alertas(tmp_path):
    enviadas = []
    linhas = [{"posicao": 1, "nome": "Counter-Strike 2", "pico": 1500000, "variacao_7d_pct": 3.2, "dia": date(2026, 12, 1)}]
    bot = Bot(None, P, lambda sql: linhas, Orcamento(tmp_path / "a.db"), Assinaturas(tmp_path / "a.db"),
              lambda chat, texto: enviadas.append((chat, texto)))

    bot.tratar("1", "/ranking")
    bot.tratar("1", "/alertas")

    assert "1. Counter-Strike 2 — 1.500.000" in enviadas[0][1]
    assert "ligados" in enviadas[1][1]
    assert bot.assinaturas.todos() == ["1"]


def test_texto_ranking_vazio():
    assert "não tenho dados" in texto_ranking([]).lower()
