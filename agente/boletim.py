"""Boletim semanal: os fatos da semana saem do SQL; a IA só escreve o texto.

Para a IA não inventar número, o texto é conferido: todo número do boletim precisa
aparecer nos fatos. Se não passar, o boletim sai num modelo fixo, sem IA.
"""
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

from .analista import MODELO, _json

SQL_FATOS = {
    "mais_jogados": """
        SELECT nome, pico, variacao_7d_pct FROM `{p}.marts.mart_ranking_atual` ORDER BY posicao LIMIT 5
    """,
    "maiores_altas": """
        SELECT nome, pico, variacao_7d_pct FROM `{p}.marts.mart_ranking_atual`
        WHERE variacao_7d_pct IS NOT NULL AND pico_7_dias_antes >= 2000 ORDER BY variacao_7d_pct DESC LIMIT 3
    """,
    "maiores_quedas": """
        SELECT nome, pico, variacao_7d_pct FROM `{p}.marts.mart_ranking_atual`
        WHERE variacao_7d_pct IS NOT NULL AND pico_7_dias_antes >= 2000 ORDER BY variacao_7d_pct LIMIT 3
    """,
    "anomalias": """
        SELECT d.nome, a.dia, a.tipo, a.variacao_pct FROM `{p}.marts.mart_anomalias` AS a
        JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        WHERE a.dia >= DATE_SUB(CURRENT_DATE('America/Sao_Paulo'), INTERVAL 7 DAY) ORDER BY ABS(a.z) DESC LIMIT 3
    """,
    "promocoes": """
        SELECT d.nome, e.desconto_pct, e.efeito_pct FROM `{p}.marts.mart_efeito_promocao` AS e
        JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        WHERE e.inicio >= DATE_SUB(CURRENT_DATE('America/Sao_Paulo'), INTERVAL 14 DAY) AND e.efeito_pct IS NOT NULL
        ORDER BY e.efeito_pct DESC LIMIT 3
    """,
}

INSTRUCAO = """Você escreve o boletim semanal do Pulso, sobre jogadores online na Steam.
Use APENAS os fatos em JSON abaixo. Não cite nenhum número que não esteja nos fatos.
Português do Brasil, tom de analista explicando para quem não é técnico, no máximo 170 palavras,
três parágrafos curtos, sem título e sem listas. Números grandes com ponto de milhar (1.234.567),
percentuais arredondados como estão nos fatos. Se uma lista de fatos estiver vazia, não fale dela."""


def fatos(executar, projeto: str) -> dict:
    return {nome: json.loads(json.dumps(executar(sql.format(p=projeto)), default=_json)) for nome, sql in SQL_FATOS.items()}


def _numeros(texto: str) -> set[str]:
    """Números do texto normalizados (sem separador de milhar, vírgula decimal virando ponto)."""
    achados = re.findall(r"\d[\d.]*(?:,\d+)?", texto)
    return {f"{float(n.rstrip('.').replace('.', '').replace(',', '.')):g}" for n in achados}


def confere(texto: str, base: dict) -> bool:
    """Todo número do texto existe nos fatos (inteiros e percentuais arredondados contam)."""
    permitidos = set()
    for valor in re.findall(r"-?\d+(?:\.\d+)?", json.dumps(base)):
        numero = abs(float(valor))
        permitidos |= {f"{numero:g}", str(round(numero)), f"{round(numero, 1):g}"}
    return _numeros(texto) <= permitidos | {"7", "14", "28", "24"}


def modelo_fixo(base: dict) -> str:
    def milhar(n):
        return f"{int(n):,}".replace(",", ".")

    partes = []
    if base["mais_jogados"]:
        topo = base["mais_jogados"][0]
        partes.append(f"{topo['nome']} segue como o jogo mais jogado, com pico de {milhar(topo['pico'])} jogadores online.")
    if base["maiores_altas"]:
        a = base["maiores_altas"][0]
        partes.append(f"A maior alta da semana foi {a['nome']}, com {a['variacao_7d_pct']:+.0f}% no pico contra 7 dias antes.")
    if base["anomalias"]:
        an = base["anomalias"][0]
        partes.append(f"{an['nome']} teve um dia fora do normal ({an['tipo']}).")
    return " ".join(partes) or "Ainda não há dados suficientes para o boletim desta semana."


def escrever(cliente_ia, base: dict) -> tuple[str, bool]:
    """(texto, escrito_pela_ia). Sem chave de IA ou com número estranho, usa o modelo fixo."""
    if cliente_ia is None:
        return modelo_fixo(base), False
    resposta = cliente_ia.messages.create(
        model=MODELO, max_tokens=1200, output_config={"effort": "low"},
        system=INSTRUCAO, messages=[{"role": "user", "content": json.dumps(base, ensure_ascii=False)}],
    )
    texto = "".join(b.text for b in resposta.content if b.type == "text").strip()
    if resposta.stop_reason != "end_turn" or not texto or not confere(texto, base):
        return modelo_fixo(base), False
    return texto, True


def gravar(banco: Path, semana: date, texto: str, por_ia: bool) -> None:
    """Grava no histórico do pipeline (pulso.db), que leva o boletim ao BigQuery e ao site."""
    conn = sqlite3.connect(banco)
    conn.execute("CREATE TABLE IF NOT EXISTS boletins (semana TEXT PRIMARY KEY, texto TEXT, por_ia INTEGER)")
    conn.execute("INSERT OR REPLACE INTO boletins VALUES (?, ?, ?)", (semana.isoformat(), texto, int(por_ia)))
    conn.commit()
    conn.close()
