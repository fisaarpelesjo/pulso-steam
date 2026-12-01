"""O analista: pergunta em linguagem natural -> SQL no BigQuery -> resposta simples.

Loop manual de tool use na Messages API (o agente roda na VPS, com teto de gasto
próprio): o modelo chama a ferramenta `consultar` quantas vezes precisar, até
`MAX_PASSOS`, e cada SQL passa pela guarda de `sql_seguro` antes de rodar.
"""
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Callable

from .sql_seguro import SqlRecusado, validar

MODELO = "claude-haiku-5-5"
MAX_PASSOS = 6
FORA_DO_ASSUNTO = (
    "Eu só respondo sobre os dados de jogadores, preços e promoções dos jogos da Steam que acompanho. "
    "Tente, por exemplo: quais jogos mais cresceram essa semana? Ou mande /ranking."
)
CATALOGO = Path(__file__).with_name("catalogo.md")

FERRAMENTA_CONSULTAR = {
    "name": "consultar",
    "description": (
        "Roda uma consulta SELECT no BigQuery (GoogleSQL) sobre as tabelas do catálogo e devolve as "
        "linhas em JSON. Use o nome completo das tabelas entre crases. Máximo de 50 linhas."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {"type": "string", "description": "Consulta SELECT completa"},
            "objetivo": {"type": "string", "description": "Em uma frase, o que a consulta responde"},
        },
        "required": ["sql", "objetivo"],
        "additionalProperties": False,
    },
    "strict": True,
}

Executar = Callable[[str], list[dict]]  # SQL validado -> linhas


def _json(valor):
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return float(valor)
    return str(valor)


def sistema(projeto: str) -> str:
    return CATALOGO.read_text(encoding="utf-8").replace("{{projeto}}", projeto)


def responder(cliente, projeto: str, executar: Executar, historico: list[dict], pergunta: str) -> dict:
    """Devolve {"texto", "entrada", "saida", "consultas"}; `historico` são as trocas anteriores (só texto)."""
    mensagens = historico + [{"role": "user", "content": pergunta}]
    entrada = saida = 0
    consultas: list[str] = []
    for _ in range(MAX_PASSOS):
        resposta = cliente.messages.create(
            model=MODELO,
            max_tokens=1500,
            system=sistema(projeto),
            output_config={"effort": "low"},
            tools=[FERRAMENTA_CONSULTAR],
            messages=mensagens,
        )
        entrada += resposta.usage.input_tokens
        saida += resposta.usage.output_tokens
        if resposta.stop_reason == "refusal":
            return {"texto": "Não consigo responder essa pergunta.", "entrada": entrada, "saida": saida, "consultas": consultas}
        if resposta.stop_reason != "tool_use":
            texto = "".join(b.text for b in resposta.content if b.type == "text").strip()
            if not consultas:
                # Sem nenhuma consulta aos dados, a resposta veio do conhecimento geral do
                # modelo: fora do assunto. Não é mostrada, mesmo que o prompt tenha sido contornado.
                texto = FORA_DO_ASSUNTO
            return {"texto": texto or "Não encontrei uma resposta.", "entrada": entrada, "saida": saida, "consultas": consultas}

        mensagens.append({"role": "assistant", "content": resposta.content})
        resultados = []
        for bloco in resposta.content:
            if bloco.type != "tool_use":
                continue
            try:
                sql = validar(bloco.input["sql"], projeto)
                linhas = executar(sql)
                consultas.append(sql)
                conteudo, erro = json.dumps(linhas, ensure_ascii=False, default=_json)[:20000], False
            except SqlRecusado as e:
                conteudo, erro = f"Consulta recusada: {e}", True
            except Exception as e:  # erro do BigQuery volta para o modelo corrigir o SQL
                conteudo, erro = f"Erro do BigQuery: {str(e)[:500]}", True
            resultados.append({"type": "tool_result", "tool_use_id": bloco.id, "content": conteudo, "is_error": erro})
        mensagens.append({"role": "user", "content": resultados})
    return {"texto": "A pergunta ficou complexa demais para mim. Tente dividir em partes.",
            "entrada": entrada, "saida": saida, "consultas": consultas}


def executor_bigquery(cliente_bq, max_bytes: int = 200 * 1024 * 1024) -> Executar:
    """Roda o SQL com teto de bytes processados por consulta."""
    from google.cloud import bigquery

    def executar(sql: str) -> list[dict]:
        config = bigquery.QueryJobConfig(maximum_bytes_billed=max_bytes, use_query_cache=True)
        return [dict(linha) for linha in cliente_bq.query(sql, job_config=config).result()]

    return executar


def agora() -> datetime:
    return datetime.now(timezone.utc)
