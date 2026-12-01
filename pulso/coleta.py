"""Coleta para o histórico local (SQLite), a fonte da verdade do projeto.

O BigQuery em modo sandbox apaga tabelas e partições com mais de 60 dias, então o
histórico completo fica aqui e a carga reenvia tudo (load job, que é gratuito).
"""
import json
import sqlite3
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .fontes import bcb, steam

ESQUEMA = """
CREATE TABLE IF NOT EXISTS jogos (
    appid INTEGER PRIMARY KEY, nome TEXT, desenvolvedora TEXT, publicadora TEXT,
    donos_estimados TEXT, avaliacoes_positivas INTEGER, avaliacoes_negativas INTEGER,
    atualizado_em TEXT
);
CREATE TABLE IF NOT EXISTS jogadores (
    appid INTEGER, coletado_em TEXT, jogadores INTEGER,
    PRIMARY KEY (appid, coletado_em)
);
CREATE TABLE IF NOT EXISTS loja (
    appid INTEGER, pais TEXT, dia TEXT, nome TEXT, gratuito INTEGER, generos TEXT,
    lancamento TEXT, em_breve INTEGER, moeda TEXT, preco_inicial REAL, preco_final REAL,
    desconto_pct INTEGER, capa TEXT, fundo TEXT,
    PRIMARY KEY (appid, pais, dia)
);
CREATE TABLE IF NOT EXISTS ptax (dia TEXT PRIMARY KEY, ptax REAL);
CREATE TABLE IF NOT EXISTS salario_minimo (mes TEXT PRIMARY KEY, valor REAL);
CREATE TABLE IF NOT EXISTS boletins (semana TEXT PRIMARY KEY, texto TEXT, por_ia INTEGER);
CREATE TABLE IF NOT EXISTS execucoes (
    quando TEXT PRIMARY KEY, etapa TEXT, segundos REAL, linhas TEXT, testes TEXT, aprovado INTEGER
);
CREATE TABLE IF NOT EXISTS previsoes (
    feita_em TEXT, appid INTEGER, hora TEXT, previsto REAL, minimo REAL, maximo REAL,
    PRIMARY KEY (feita_em, appid, hora)
);
"""


def abrir(banco: Path) -> sqlite3.Connection:
    banco.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(banco)
    conn.row_factory = sqlite3.Row
    conn.executescript(ESQUEMA)
    colunas = {c[1] for c in conn.execute("PRAGMA table_info(loja)")}
    for coluna in ("capa", "fundo"):  # bancos criados antes das colunas existirem
        if coluna not in colunas:
            conn.execute(f"ALTER TABLE loja ADD COLUMN {coluna} TEXT")
    return conn


def atualizar_catalogo(conn: sqlite3.Connection, baixar=steam.baixar_json, agora: datetime | None = None,
                       pausa: float = 3.0) -> int:
    agora = agora or datetime.now(timezone.utc)
    jogos = steam.catalogo(baixar, pausa)
    conn.executemany(
        "INSERT OR REPLACE INTO jogos VALUES (:appid, :nome, :desenvolvedora, :publicadora, :donos_estimados,"
        " :avaliacoes_positivas, :avaliacoes_negativas, :atualizado_em)",
        [{**j, "atualizado_em": agora.isoformat(timespec="seconds")} for j in jogos])
    conn.commit()
    return len(jogos)


def coletar_jogadores(conn: sqlite3.Connection, baixar=steam.baixar_json, agora: datetime | None = None,
                      pausa: float = 0.2) -> int:
    """Uma leitura por jogo do catálogo, carimbada na hora cheia (UTC)."""
    hora = (agora or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    gravados = 0
    for (appid,) in conn.execute("SELECT appid FROM jogos").fetchall():
        try:
            n = steam.jogadores_agora(appid, baixar)
        except Exception:
            n = None  # uma falha isolada não derruba a coleta da hora
        if n is not None:
            conn.execute("INSERT OR REPLACE INTO jogadores VALUES (?, ?, ?)",
                         (appid, hora.isoformat(timespec="seconds"), n))
            gravados += 1
        time.sleep(pausa)
    conn.commit()
    return gravados


def coletar_loja(conn: sqlite3.Connection, baixar=steam.baixar_json, hoje: date | None = None,
                 paises=("br", "us"), pausa: float = 1.6) -> int:
    hoje = hoje or datetime.now(timezone.utc).date()
    gravados = 0
    for (appid,) in conn.execute("SELECT appid FROM jogos").fetchall():
        for pais in paises:
            ja = conn.execute("SELECT 1 FROM loja WHERE appid=? AND pais=? AND dia=?",
                              (appid, pais, hoje.isoformat())).fetchone()
            if ja:
                continue
            try:
                d = steam.detalhes_loja(appid, pais, baixar)
            except Exception:
                d = None
            if d:
                conn.execute(
                    "INSERT OR REPLACE INTO loja VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (appid, pais, hoje.isoformat(), d["nome"], int(d["gratuito"]), json.dumps(d["generos"], ensure_ascii=False),
                     d["lancamento"], int(d["em_breve"]), d["moeda"], d["preco_inicial"], d["preco_final"], d["desconto_pct"], d["capa"], d["fundo"]))
                gravados += 1
            time.sleep(pausa)
        conn.commit()
    return gravados


def coletar_ptax(conn: sqlite3.Connection, baixar=steam.baixar_json, hoje: date | None = None, dias: int = 30) -> int:
    hoje = hoje or datetime.now(timezone.utc).date()
    linhas = bcb.ptax((hoje - timedelta(days=dias)).isoformat(), hoje.isoformat(), baixar)
    conn.executemany("INSERT OR REPLACE INTO ptax VALUES (:dia, :ptax)", linhas)
    conn.commit()
    return len(linhas)


def coletar_salario(conn: sqlite3.Connection, baixar=steam.baixar_json, hoje: date | None = None, meses: int = 24) -> int:
    hoje = hoje or datetime.now(timezone.utc).date()
    linhas = bcb.salario_minimo((hoje - timedelta(days=31 * meses)).isoformat(), hoje.isoformat(), baixar)
    conn.executemany("INSERT OR REPLACE INTO salario_minimo VALUES (:mes, :valor)", linhas)
    conn.commit()
    return len(linhas)
