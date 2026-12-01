"""Teto de gasto com a API da Anthropic, por mês, e limite de perguntas por pessoa por dia.

Preço do Claude Haiku 5.5 (até 100 mil tokens de entrada): US$ 0,10 por milhão de
tokens de entrada e US$ 0,50 por milhão de saída.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

PRECO_ENTRADA = 0.10 / 1_000_000
PRECO_SAIDA = 0.50 / 1_000_000


class Orcamento:
    def __init__(self, banco: Path, teto_mensal_usd: float = 5.0, perguntas_por_dia: int = 10):
        self.teto = teto_mensal_usd
        self.perguntas_por_dia = perguntas_por_dia
        banco.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(banco, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS gasto (quando TEXT, chat TEXT, entrada INT, saida INT, usd REAL)")
        self.conn.commit()

    @staticmethod
    def custo(entrada: int, saida: int) -> float:
        return entrada * PRECO_ENTRADA + saida * PRECO_SAIDA

    def gasto_no_mes(self, agora: datetime | None = None) -> float:
        mes = (agora or datetime.now(timezone.utc)).strftime("%Y-%m")
        return self.conn.execute("SELECT COALESCE(SUM(usd), 0) FROM gasto WHERE quando LIKE ?", (f"{mes}%",)).fetchone()[0]

    def gasto_no_dia(self, agora: datetime | None = None) -> float:
        dia = (agora or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
        return self.conn.execute("SELECT COALESCE(SUM(usd), 0) FROM gasto WHERE quando LIKE ?", (f"{dia}%",)).fetchone()[0]

    def perguntas_hoje(self, chat: str, agora: datetime | None = None) -> int:
        dia = (agora or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
        return self.conn.execute("SELECT COUNT(DISTINCT quando) FROM gasto WHERE chat = ? AND quando LIKE ?",
                                 (chat, f"{dia}%")).fetchone()[0]

    def pode_perguntar(self, chat: str, agora: datetime | None = None) -> str | None:
        """None se pode; senão, o motivo para mostrar à pessoa."""
        if self.gasto_no_mes(agora) >= self.teto:
            return "O limite de uso do mês foi atingido. As perguntas voltam no mês que vem; os comandos /ranking e /anomalias continuam funcionando."
        # Teto do dia = teto do mês / 30: ninguém consegue gastar o mês inteiro num dia só,
        # nem com várias contas.
        if self.gasto_no_dia(agora) >= self.teto / 30:
            return "As perguntas de hoje esgotaram. Volte amanhã! Os comandos /ranking e /anomalias continuam funcionando."
        if self.perguntas_hoje(chat, agora) >= self.perguntas_por_dia:
            return f"Você já fez {self.perguntas_por_dia} perguntas hoje. Volte amanhã!"
        return None

    def registrar(self, chat: str, entrada: int, saida: int, quando: datetime) -> float:
        usd = self.custo(entrada, saida)
        self.conn.execute("INSERT INTO gasto VALUES (?, ?, ?, ?, ?)",
                          (quando.isoformat(timespec="seconds"), chat, entrada, saida, usd))
        self.conn.commit()
        return usd
