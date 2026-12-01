"""Carga do histórico local para o BigQuery e execução das camadas SQL.

Carga: cada tabela do SQLite vira um load job WRITE_TRUNCATE no dataset `raw`
(load jobs são gratuitos e funcionam no sandbox, que não aceita DML nem streaming).
Modelos: arquivos `modelos/<camada>/NN_nome.sql`, executados em ordem de camada e
de número, cada um um `CREATE OR REPLACE TABLE`. Testes de dados: `modelos/testes/*.sql`
devolvem as linhas que violam a regra; qualquer linha reprova.
"""
import io
import json
import sqlite3
from pathlib import Path
from typing import Iterable

CAMADAS = ("staging", "marts")
RAIZ_MODELOS = Path(__file__).resolve().parent.parent / "modelos"

# tabela local -> (esquema BigQuery, coluna de partição)
TABELAS_RAW = {
    "jogos": ([("appid", "INT64"), ("nome", "STRING"), ("desenvolvedora", "STRING"), ("publicadora", "STRING"),
               ("donos_estimados", "STRING"), ("avaliacoes_positivas", "INT64"), ("avaliacoes_negativas", "INT64"),
               ("atualizado_em", "TIMESTAMP")], None),
    "jogadores": ([("appid", "INT64"), ("coletado_em", "TIMESTAMP"), ("jogadores", "INT64")], "coletado_em"),
    "loja": ([("appid", "INT64"), ("pais", "STRING"), ("dia", "DATE"), ("nome", "STRING"), ("gratuito", "BOOL"),
              ("generos", "STRING"), ("lancamento", "STRING"), ("em_breve", "BOOL"), ("moeda", "STRING"),
              ("preco_inicial", "FLOAT64"), ("preco_final", "FLOAT64"), ("desconto_pct", "INT64"),
              ("capa", "STRING"), ("fundo", "STRING")], None),
    "ptax": ([("dia", "DATE"), ("ptax", "FLOAT64")], None),
    "salario_minimo": ([("mes", "DATE"), ("valor", "FLOAT64")], None),
    "boletins": ([("semana", "DATE"), ("texto", "STRING"), ("por_ia", "BOOL")], None),
    "execucoes": ([("quando", "TIMESTAMP"), ("etapa", "STRING"), ("segundos", "FLOAT64"), ("linhas", "STRING"),
                   ("testes", "STRING"), ("aprovado", "BOOL")], None),
    "previsoes": ([("feita_em", "DATE"), ("appid", "INT64"), ("hora", "TIMESTAMP"), ("previsto", "FLOAT64"),
                   ("minimo", "FLOAT64"), ("maximo", "FLOAT64")], None),
}


def ndjson(conn: sqlite3.Connection, tabela: str) -> bytes:
    esquema, _ = TABELAS_RAW[tabela]
    tipos = dict(esquema)
    saida = io.StringIO()
    for linha in conn.execute(f"SELECT * FROM {tabela}"):
        registro = dict(linha)
        for coluna, tipo in tipos.items():
            if tipo == "BOOL" and registro.get(coluna) is not None:
                registro[coluna] = bool(registro[coluna])
        saida.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return saida.getvalue().encode("utf-8")


def carregar_raw(conn: sqlite3.Connection, cliente, projeto: str) -> dict[str, int]:
    from google.cloud import bigquery

    totais = {}
    for tabela, (esquema, particao) in TABELAS_RAW.items():
        config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            schema=[bigquery.SchemaField(n, t) for n, t in esquema],
        )
        if particao:
            # Sem expiração de partição: o histórico inteiro é reenviado a cada carga.
            config.time_partitioning = bigquery.TimePartitioning(field=particao, type_=bigquery.TimePartitioningType.DAY)
            config.clustering_fields = ["appid"]
        dados = ndjson(conn, tabela)
        if not dados:
            # Load job de arquivo vazio falha; a tabela vazia nasce por DDL, para os modelos rodarem.
            colunas = ", ".join(f"{n} {t}" for n, t in esquema)
            cliente.query(f"CREATE OR REPLACE TABLE `{projeto}.raw.{tabela}` ({colunas})").result()
            totais[tabela] = 0
            continue
        job = cliente.load_table_from_file(io.BytesIO(dados), f"{projeto}.raw.{tabela}", job_config=config)
        job.result()
        totais[tabela] = job.output_rows
    return totais


def arquivos_sql(raiz: Path = RAIZ_MODELOS, camadas: Iterable[str] = CAMADAS) -> list[Path]:
    """Modelos em ordem: primeiro staging, depois marts; dentro da camada, pelo prefixo numérico."""
    return [arquivo for camada in camadas for arquivo in sorted((raiz / camada).glob("*.sql"))]


def renderizar(sql: str, projeto: str) -> str:
    return sql.replace("{{projeto}}", projeto)


def executar_modelos(cliente, projeto: str, raiz: Path = RAIZ_MODELOS) -> list[str]:
    feitos = []
    for arquivo in arquivos_sql(raiz):
        cliente.query(renderizar(arquivo.read_text(encoding="utf-8"), projeto)).result()
        feitos.append(f"{arquivo.parent.name}/{arquivo.stem}")
    return feitos


def testar_dados(cliente, projeto: str, raiz: Path = RAIZ_MODELOS) -> dict[str, int]:
    """Quantas linhas violam cada regra; tudo zero = dados aprovados."""
    falhas = {}
    for arquivo in sorted((raiz / "testes").glob("*.sql")):
        linhas = list(cliente.query(renderizar(arquivo.read_text(encoding="utf-8"), projeto)).result())
        falhas[arquivo.stem] = len(linhas)
    return falhas


# Previsão com BigQuery ML: um ARIMA_PLUS por jogo (time_series_id_col) para os 50 jogos de
# maior pico, treinado com até 28 dias de leituras horárias. A previsão das próximas 24 horas
# volta para o SQLite (o sandbox não aceita INSERT) e é recarregada em raw.previsoes; o mart
# de acurácia compara cada previsão com o que de fato aconteceu.
HORAS_MINIMAS = 72
JOGOS_PREVISTOS = 50

SQL_HORAS_DISPONIVEIS = "SELECT COUNT(DISTINCT coletado_em) AS n FROM `{projeto}.staging.stg_jogadores`"
SQL_MODELO = """
CREATE OR REPLACE MODEL `{projeto}.marts.modelo_jogadores`
OPTIONS (model_type = 'ARIMA_PLUS', time_series_timestamp_col = 'coletado_em',
         time_series_data_col = 'jogadores', time_series_id_col = 'appid',
         data_frequency = 'HOURLY', horizon = 48, auto_arima = TRUE, decompose_time_series = TRUE) AS
SELECT appid, coletado_em, jogadores
FROM `{projeto}.staging.stg_jogadores`
WHERE coletado_em >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 28 DAY)
  AND appid IN (
    SELECT appid FROM `{projeto}.marts.fct_jogadores_dia`
    WHERE dia >= DATE_SUB(CURRENT_DATE('America/Sao_Paulo'), INTERVAL 7 DAY)
    GROUP BY appid ORDER BY MAX(pico) DESC LIMIT {jogos})
"""
SQL_PREVER = """
SELECT appid, forecast_timestamp AS hora, forecast_value AS previsto,
       prediction_interval_lower_bound AS minimo, prediction_interval_upper_bound AS maximo
FROM ML.FORECAST(MODEL `{projeto}.marts.modelo_jogadores`, STRUCT(24 AS horizon, 0.9 AS confidence_level))
"""


def prever(conn: sqlite3.Connection, cliente, projeto: str, hoje: str) -> int:
    """Treina o modelo e guarda as próximas 24 horas; 0 se ainda não há histórico suficiente."""
    disponiveis = list(cliente.query(SQL_HORAS_DISPONIVEIS.format(projeto=projeto)).result())[0]["n"]
    if disponiveis < HORAS_MINIMAS:
        return 0
    cliente.query(SQL_MODELO.format(projeto=projeto, jogos=JOGOS_PREVISTOS)).result()
    linhas = list(cliente.query(SQL_PREVER.format(projeto=projeto)).result())
    conn.executemany(
        "INSERT OR REPLACE INTO previsoes VALUES (?, ?, ?, ?, ?, ?)",
        [(hoje, l["appid"], l["hora"].isoformat(), max(0.0, l["previsto"]), max(0.0, l["minimo"]), l["maximo"])
         for l in linhas])
    conn.commit()
    return len(linhas)
