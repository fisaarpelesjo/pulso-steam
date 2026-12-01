"""Exporta os marts em JSON para o site estático (site/public/dados/*.json).

Roda no build do site (GitHub Actions), com a conta de serviço de leitura.
`python -m pulso.exportar site/public/dados`
"""
import json
import os
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

CONSULTAS = {
    "resumo": """
        SELECT (SELECT COUNT(*) FROM `{p}.marts.dim_jogo`) AS jogos,
               (SELECT SUM(leituras) FROM `{p}.marts.fct_jogadores_dia`) AS leituras,
               (SELECT COUNT(DISTINCT dia) FROM `{p}.marts.fct_jogadores_dia`) AS dias,
               (SELECT MIN(dia) FROM `{p}.marts.fct_jogadores_dia`) AS desde,
               (SELECT MAX(coletado_em) FROM `{p}.marts.mart_calor_recente`) AS atualizado_em
    """,
    "calor": """
        SELECT appid, nome, capa_url, pico_periodo, coletado_em, jogadores
        FROM `{p}.marts.mart_calor_recente` ORDER BY pico_periodo DESC, coletado_em
    """,
    "ranking": """
        SELECT posicao, appid, nome, capa_url, genero_principal, gratuito, pico, variacao_7d_pct, preco_brl, desconto_pct, dia
        FROM `{p}.marts.mart_ranking_atual` ORDER BY posicao LIMIT 25
    """,
    "movimentos": """
        SELECT appid, nome, capa_url, pico, pico_7_dias_antes, variacao_7d_pct FROM `{p}.marts.mart_ranking_atual`
        WHERE variacao_7d_pct IS NOT NULL AND pico_7_dias_antes >= 2000
        ORDER BY ABS(variacao_7d_pct) DESC LIMIT 10
    """,
    "promocoes": """
        SELECT d.appid, d.nome, d.capa_url, e.inicio, e.fim, e.dias_de_promocao, e.desconto_pct, e.pico_medio_antes,
               e.pico_medio_durante, e.efeito_pct
        FROM `{p}.marts.mart_efeito_promocao` AS e JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        WHERE e.efeito_pct IS NOT NULL ORDER BY e.inicio DESC LIMIT 12
    """,
    "precos": """
        SELECT d.appid, d.nome, d.capa_url, f.preco_brl, f.preco_usd, f.ptax, f.preco_usd_em_brl, f.preco_br_vs_eua_pct
        FROM `{p}.marts.fct_precos_dia` AS f JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        WHERE f.dia = (SELECT MAX(dia) FROM `{p}.marts.fct_precos_dia`)
          AND NOT f.gratuito AND f.preco_br_vs_eua_pct IS NOT NULL AND f.desconto_pct = 0
        ORDER BY f.preco_br_vs_eua_pct
    """,
    "anomalias": """
        SELECT d.appid, d.nome, d.capa_url, a.dia, a.pico, a.media_28d, a.variacao_pct, a.tipo
        FROM `{p}.marts.mart_anomalias` AS a JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        ORDER BY a.dia DESC, ABS(a.z) DESC LIMIT 10
    """,
}


def _valor(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    return v


def exportar(cliente, projeto: str, destino: Path) -> dict[str, int]:
    destino.mkdir(parents=True, exist_ok=True)
    totais = {}
    for nome, sql in CONSULTAS.items():
        linhas = [{k: _valor(v) for k, v in dict(l).items()} for l in cliente.query(sql.format(p=projeto)).result()]
        (destino / f"{nome}.json").write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")
        totais[nome] = len(linhas)
    return totais


if __name__ == "__main__":
    from google.cloud import bigquery
    projeto = os.environ["GCP_PROJETO"]
    print(exportar(bigquery.Client(project=projeto, location="US"), projeto, Path(sys.argv[1] if len(sys.argv) > 1 else "site/public/dados")))
