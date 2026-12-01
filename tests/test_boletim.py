"""Boletim semanal: a IA só escreve; número que não está nos fatos derruba o texto da IA."""
from types import SimpleNamespace

from agente import boletim

FATOS = {
    "mais_jogados": [{"nome": "Counter-Strike 2", "pico": 1042513, "variacao_7d_pct": 3.4}],
    "maiores_altas": [{"nome": "Rust", "pico": 79256, "variacao_7d_pct": 41.2}],
    "maiores_quedas": [], "anomalias": [], "promocoes": [],
}


def _ia(texto):
    return SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: SimpleNamespace(
        stop_reason="end_turn", content=[SimpleNamespace(type="text", text=texto)])))


def test_texto_com_numeros_dos_fatos_passa():
    texto = "O Counter-Strike 2 chegou a 1.042.513 jogadores. Rust subiu 41% em 7 dias."
    assert boletim.escrever(_ia(texto), FATOS) == (texto, True)


def test_numero_inventado_cai_no_modelo_fixo():
    texto, por_ia = boletim.escrever(_ia("O Counter-Strike 2 chegou a 2.000.000 jogadores."), FATOS)
    assert not por_ia and "1.042.513" in texto


def test_sem_ia_usa_modelo_fixo():
    texto, por_ia = boletim.escrever(None, FATOS)
    assert not por_ia and "Rust" in texto and "+41%" in texto
