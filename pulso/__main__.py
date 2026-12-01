"""Linha de comando do pipeline: `python -m pulso <etapa>`.

Etapas:
  hora     coleta os jogadores online de todo o catálogo e recarrega o BigQuery (timer de hora em hora)
  dia      atualiza catálogo, loja (BR e EUA) e câmbio, carrega o BigQuery,
           roda os modelos e os testes de dados (timer diário)
  carregar só a carga + modelos + testes
"""
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from . import armazem, coleta

log = logging.getLogger("pulso")


def _banco() -> Path:
    return Path(os.environ.get("PULSO_DADOS", "dados")) / "pulso.db"


def _bigquery():
    from google.cloud import bigquery
    projeto = os.environ["GCP_PROJETO"]
    return bigquery.Client(project=projeto, location="US"), projeto


def carregar() -> int:
    cliente, projeto = _bigquery()
    conn = coleta.abrir(_banco())
    log.info("Carga raw: %s", armazem.carregar_raw(conn, cliente, projeto))
    log.info("Modelos: %s", armazem.executar_modelos(cliente, projeto))
    falhas = armazem.testar_dados(cliente, projeto)
    ruins = {k: v for k, v in falhas.items() if v}
    log.info("Testes de dados: %s", "todos passaram" if not ruins else ruins)
    return 1 if ruins else 0


def main(argv: list[str]) -> int:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    etapa = argv[0] if argv else ""
    conn = coleta.abrir(_banco())
    if etapa == "hora":
        if not conn.execute("SELECT 1 FROM jogos LIMIT 1").fetchone():
            log.info("Catálogo vazio: %s jogos", coleta.atualizar_catalogo(conn))
        log.info("Jogadores: %s leituras", coleta.coletar_jogadores(conn))
        # Carga + modelos levam menos de um minuto e load jobs são gratuitos: o site e o
        # agente veem a hora que acabou de ser coletada.
        return carregar() if os.environ.get("GCP_PROJETO") else 0
    if etapa == "dia":
        log.info("Catálogo: %s jogos", coleta.atualizar_catalogo(conn))
        log.info("Câmbio: %s dias", coleta.coletar_ptax(conn))
        log.info("Loja: %s páginas", coleta.coletar_loja(conn))
        return carregar()
    if etapa == "carregar":
        return carregar()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
