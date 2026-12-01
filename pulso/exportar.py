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
        SELECT d.appid, d.nome, d.capa_url, f.preco_brl, f.preco_usd, f.ptax, f.preco_usd_em_brl, f.preco_br_vs_eua_pct,
               f.salario_minimo, f.horas_trabalho_br, f.horas_trabalho_eua, f.horas_br_vs_eua
        FROM `{p}.marts.fct_precos_dia` AS f JOIN `{p}.marts.dim_jogo` AS d USING (appid)
        WHERE f.dia = (SELECT MAX(dia) FROM `{p}.marts.fct_precos_dia`)
          AND NOT f.gratuito AND f.preco_br_vs_eua_pct IS NOT NULL AND f.desconto_pct = 0
        ORDER BY f.preco_br_vs_eua_pct
    """,
    "destaques": """
        WITH ranking AS (SELECT * FROM `{p}.marts.mart_ranking_atual`),
        precos AS (
          SELECT f.*, d.nome, d.capa_url, d.fundo_url FROM `{p}.marts.fct_precos_dia` AS f
          JOIN `{p}.marts.dim_jogo` AS d USING (appid)
          WHERE f.dia = (SELECT MAX(dia) FROM `{p}.marts.fct_precos_dia`) AND NOT f.gratuito
        )
        SELECT * FROM (
          SELECT 1 AS ordem, 'mais_jogado' AS tipo, r.appid, r.nome, d.fundo_url, d.capa_url,
                 r.pico AS valor, NULL AS extra, r.dia
          FROM ranking AS r JOIN `{p}.marts.dim_jogo` AS d USING (appid) WHERE r.posicao = 1
          UNION ALL
          SELECT 2, 'maior_alta', r.appid, r.nome, d.fundo_url, d.capa_url, r.variacao_7d_pct, r.pico, r.dia
          FROM ranking AS r JOIN `{p}.marts.dim_jogo` AS d USING (appid)
          WHERE r.variacao_7d_pct IS NOT NULL AND r.pico_7_dias_antes >= 2000
          QUALIFY ROW_NUMBER() OVER (ORDER BY r.variacao_7d_pct DESC) = 1
          UNION ALL
          SELECT 3, 'maior_promocao', appid, nome, fundo_url, capa_url, desconto_pct, preco_brl, dia
          FROM precos WHERE desconto_pct > 0
          QUALIFY ROW_NUMBER() OVER (ORDER BY desconto_pct DESC, preco_cheio_brl DESC) = 1
          UNION ALL
          SELECT 4, 'mais_barato_no_brasil', appid, nome, fundo_url, capa_url, preco_br_vs_eua_pct, preco_brl, dia
          FROM precos WHERE desconto_pct = 0 AND preco_br_vs_eua_pct IS NOT NULL AND preco_usd >= 10
          QUALIFY ROW_NUMBER() OVER (ORDER BY preco_br_vs_eua_pct) = 1
          UNION ALL
          SELECT 5, 'anomalia', a.appid, d.nome, d.fundo_url, d.capa_url, a.variacao_pct, a.pico, a.dia
          FROM `{p}.marts.mart_anomalias` AS a JOIN `{p}.marts.dim_jogo` AS d USING (appid)
          QUALIFY ROW_NUMBER() OVER (ORDER BY a.dia DESC, ABS(a.z) DESC) = 1
        ) ORDER BY ordem
    """,
    "previsao": """
        SELECT appid, nome, hora, previsto, minimo, maximo, real
        FROM `{p}.marts.mart_previsao`
        WHERE hora >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 24 HOUR)
          AND appid IN (SELECT appid FROM `{p}.marts.mart_ranking_atual` WHERE posicao <= 5)
        ORDER BY appid, hora
    """,
    "acuracia": """
        SELECT escopo, nome, horas_avaliadas, mape_pct, cobertura_pct FROM `{p}.marts.mart_acuracia`
        ORDER BY escopo = 'todos' DESC, horas_avaliadas DESC LIMIT 15
    """,
    "execucoes": """
        SELECT quando, etapa, segundos, linhas, testes, aprovado FROM `{p}.marts.mart_execucoes`
        ORDER BY quando DESC LIMIT 48
    """,
    "tabelas": """
        SELECT table_id AS tabela, row_count AS linhas, size_bytes AS bytes,
               TIMESTAMP_MILLIS(last_modified_time) AS atualizada_em
        FROM `{p}.marts.__TABLES__` ORDER BY table_id
    """,
    "boletins": """
        SELECT semana, texto, por_ia FROM `{p}.marts.mart_boletins` ORDER BY semana DESC LIMIT 4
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


SQL_JOGOS = """
    WITH dias AS (
      SELECT appid, ARRAY_AGG(STRUCT(dia, pico, media, minimo) ORDER BY dia) AS dias
      FROM `{p}.marts.fct_jogadores_dia` GROUP BY appid
    ),
    horas AS (
      SELECT appid, ARRAY_AGG(STRUCT(coletado_em, jogadores) ORDER BY coletado_em) AS horas
      FROM `{p}.marts.mart_horas_recentes` GROUP BY appid
    ),
    preco AS (
      SELECT appid, ARRAY_AGG(STRUCT(preco_brl, preco_cheio_brl, desconto_pct, preco_usd, preco_br_vs_eua_pct,
                                     horas_trabalho_br, horas_trabalho_eua, horas_br_vs_eua, dia)
                              ORDER BY dia DESC LIMIT 1)[OFFSET(0)] AS preco
      FROM `{p}.marts.fct_precos_dia` GROUP BY appid
    ),
    promocoes AS (
      SELECT appid, ARRAY_AGG(STRUCT(inicio, fim, desconto_pct, efeito_pct) ORDER BY inicio DESC) AS promocoes
      FROM `{p}.marts.mart_efeito_promocao` GROUP BY appid
    )
    SELECT d.appid, d.nome, d.desenvolvedora, d.publicadora, d.donos_estimados, d.nota_positiva_pct, d.gratuito,
           d.genero_principal, d.generos, d.lancamento_texto, d.url_loja, d.capa_url, d.fundo_url,
           dias.dias, horas.horas, preco.preco, IFNULL(promocoes.promocoes, []) AS promocoes, r.posicao
    FROM `{p}.marts.dim_jogo` AS d
    JOIN dias USING (appid)
    LEFT JOIN horas USING (appid)
    LEFT JOIN preco USING (appid)
    LEFT JOIN promocoes USING (appid)
    LEFT JOIN `{p}.marts.mart_ranking_atual` AS r USING (appid)
"""


def _limpar(valor):
    if isinstance(valor, dict):
        return {k: _limpar(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_limpar(v) for v in valor]
    return _valor(valor)


def exportar_jogos(cliente, projeto: str, destino: Path) -> int:
    pasta = destino / "jogos"
    pasta.mkdir(parents=True, exist_ok=True)
    indice = []
    for linha in cliente.query(SQL_JOGOS.format(p=projeto)).result():
        jogo = _limpar(dict(linha))
        (pasta / f"{jogo['appid']}.json").write_text(json.dumps(jogo, ensure_ascii=False), encoding="utf-8")
        indice.append({"appid": jogo["appid"], "nome": jogo["nome"], "posicao": jogo["posicao"]})
    (destino / "jogos.json").write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
    return len(indice)


def exportar(cliente, projeto: str, destino: Path) -> dict[str, int]:
    destino.mkdir(parents=True, exist_ok=True)
    totais = {}
    for nome, sql in CONSULTAS.items():
        linhas = [{k: _valor(v) for k, v in dict(l).items()} for l in cliente.query(sql.format(p=projeto)).result()]
        (destino / f"{nome}.json").write_text(json.dumps(linhas, ensure_ascii=False), encoding="utf-8")
        totais[nome] = len(linhas)
    totais["jogos"] = exportar_jogos(cliente, projeto, destino)
    return totais


if __name__ == "__main__":
    from google.cloud import bigquery
    projeto = os.environ["GCP_PROJETO"]
    print(exportar(bigquery.Client(project=projeto, location="US"), projeto, Path(sys.argv[1] if len(sys.argv) > 1 else "site/public/dados")))
