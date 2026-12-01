"""Guarda do SQL que o modelo escreve: só leitura, só o dataset `marts`, sempre com limite.

É a primeira barreira. A segunda é a conta de serviço do agente, que só tem leitura
no dataset `marts`; a terceira é o teto de bytes de cada consulta no BigQuery.
"""
import re

PROIBIDAS = ("insert", "update", "delete", "merge", "create", "drop", "alter", "truncate", "grant",
             "revoke", "export", "call", "declare", "execute", "begin", "load", "set")
LIMITE_LINHAS = 50


class SqlRecusado(ValueError):
    pass


def _sem_comentarios(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*|#[^\n]*", " ", sql)


def validar(sql: str, projeto: str) -> str:
    """Devolve o SQL pronto para rodar (com LIMIT) ou levanta SqlRecusado com o motivo."""
    limpo = _sem_comentarios(sql).strip().rstrip(";").strip()
    if ";" in limpo:
        raise SqlRecusado("apenas uma consulta por vez")
    if not re.match(r"(?is)^\s*(select|with)\b", limpo):
        raise SqlRecusado("só consultas SELECT")
    sem_textos = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", "''", limpo)
    for palavra in PROIBIDAS:
        if re.search(rf"(?i)\b{palavra}\b", sem_textos):
            raise SqlRecusado(f"comando não permitido: {palavra.upper()}")
    tabelas = re.findall(r"`([^`]+)`", sem_textos)
    if not tabelas:
        raise SqlRecusado(f"use o nome completo entre crases, ex. `{projeto}.marts.dim_jogo`")
    for tabela in tabelas:
        if not tabela.startswith(f"{projeto}.marts."):
            raise SqlRecusado(f"tabela fora do catálogo: {tabela}")
    if re.search(r"(?i)\b(from|join)\s+(?!`)(?!\(|unnest\b)([a-z_][\w.]*)", sem_textos):
        nomes = re.findall(r"(?i)\b(?:from|join)\s+(?!`)(?!\(|unnest\b)([a-z_][\w.]*)", sem_textos)
        ctes = set(re.findall(r"(?i)\b(\w+)\s+as\s*\(", sem_textos))
        soltas = [n for n in nomes if n not in ctes]
        if soltas:
            raise SqlRecusado(f"tabela sem nome completo: {soltas[0]}")
    if not re.search(r"(?i)\blimit\s+\d+\s*$", limpo):
        limpo = f"{limpo}\nLIMIT {LIMITE_LINHAS}"
    return limpo
