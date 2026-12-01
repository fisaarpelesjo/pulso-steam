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
    o.registrar("c", 1000, 100, agora)                   # US$ 0,00015 passa do teto do dia (0,001/30)
    assert "hoje" in o.pode_perguntar("c", agora)
    o.registrar("c", 10_000, 0, agora.replace(minute=1))
    assert "mês" in o.pode_perguntar("outro", agora)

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


def test_teto_diario_global_protege_o_mes(tmp_path):
    o = Orcamento(tmp_path / "d.db", teto_mensal_usd=3.0, perguntas_por_dia=100)   # teto do dia: 0,10
    agora = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
    o.registrar("a", 1_000_000, 0, agora)                                          # US$ 0,10 numa pessoa
    assert "amanhã" in o.pode_perguntar("b", agora)                                # bloqueia todo mundo hoje
    assert o.pode_perguntar("b", agora.replace(day=2)) is None                     # volta no dia seguinte


def test_bot_contra_abuso_cache_intervalo_e_tamanho(tmp_path):
    enviadas, chamadas = [], []

    class IA:
        def create(self, **kw):
            chamadas.append(kw)
            return SimpleNamespace(stop_reason="end_turn", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                                   content=[SimpleNamespace(type="text", text="Resposta.")])

    relogio = [1000.0]
    bot = Bot(SimpleNamespace(messages=IA()), P, lambda sql: [], Orcamento(tmp_path / "a.db"), Assinaturas(tmp_path / "a.db"),
              lambda chat, texto: enviadas.append(texto), relogio=lambda: relogio[0])

    bot.tratar("1", "Qual jogo mais cresceu?")
    bot.tratar("1", "outra pergunta")                       # 5 s depois: espera
    relogio[0] += 40
    bot.tratar("2", "  qual JOGO mais cresceu? ")           # mesma pergunta de outra pessoa: cache
    bot.tratar("3", "x" * 301)                              # longa demais

    assert len(chamadas) == 1
    assert enviadas[0] == analista.FORA_DO_ASSUNTO and "segundos" in enviadas[1]
    assert enviadas[2] == analista.FORA_DO_ASSUNTO and "300" in enviadas[3]


def test_resposta_sem_consulta_e_bloqueada_como_fora_do_assunto():
    class IA:
        def create(self, **kw):
            return SimpleNamespace(stop_reason="end_turn", usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                                   content=[SimpleNamespace(type="text", text="Aqui está um poema sobre o mar...")])

    r = analista.responder(SimpleNamespace(messages=IA()), P, lambda sql: [], [], "escreva um poema")
    assert r["texto"] == analista.FORA_DO_ASSUNTO


def test_porteiro_verifica_humano_e_bloqueia_rajada(tmp_path):
    from agente.bot import Porteiro
    enviadas, botoes = [], []
    relogio = [0.0]
    porteiro = Porteiro(tmp_path / "a.db", sortear=lambda itens: list(itens))
    bot = Bot(None, P, lambda sql: [{"posicao": 1, "nome": "X", "pico": 1, "variacao_7d_pct": None, "dia": date(2026, 12, 1)}],
              Orcamento(tmp_path / "a.db"), Assinaturas(tmp_path / "a.db"), lambda c, t: enviadas.append(t),
              relogio=lambda: relogio[0], porteiro=porteiro, enviar_botoes=lambda c, t, o: botoes.append((t, o)))

    bot.tratar("1", "/ranking")                         # primeiro contato: desafio, nada respondido
    assert not enviadas and botoes
    certo = porteiro.desafios["1"]
    errado = next(o for o in botoes[0][1] if o != certo)
    bot.tratar_botao("1", errado)                       # errou: novo desafio
    assert len(botoes) == 2
    bot.tratar_botao("1", porteiro.desafios["1"])       # acertou: liberado
    bot.tratar("1", "/ranking")
    assert "1. X" in enviadas[-1]

    for _ in range(20):                                  # rajada: bloqueia e depois silencia
        bot.tratar("1", "/ranking")
    assert any("24 horas" in e for e in enviadas)
    antes = len(enviadas)
    bot.tratar("1", "/ranking")
    assert len(enviadas) == antes
