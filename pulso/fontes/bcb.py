"""Câmbio do dólar (PTAX de venda) pela API de séries do Banco Central (SGS, série 1)."""
from datetime import datetime

from .steam import Baixar, baixar_json

URL_SALARIO = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1619/dados?formato=json&dataInicial={inicio}&dataFinal={fim}"
URL_PTAX = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial={inicio}&dataFinal={fim}"


def ptax(inicio: str, fim: str, baixar: Baixar = baixar_json) -> list[dict]:
    """Cotações entre duas datas (AAAA-MM-DD), uma por dia útil."""
    def br(data: str) -> str:
        return datetime.strptime(data, "%Y-%m-%d").strftime("%d/%m/%Y")

    linhas = baixar(URL_PTAX.format(inicio=br(inicio), fim=br(fim)))
    return [{"dia": datetime.strptime(l["data"], "%d/%m/%Y").strftime("%Y-%m-%d"), "ptax": float(l["valor"])}
            for l in linhas]


def salario_minimo(inicio: str, fim: str, baixar: Baixar = baixar_json) -> list[dict]:
    """Salário mínimo nacional por mês (SGS, série 1619)."""
    def br(data: str) -> str:
        return datetime.strptime(data, "%Y-%m-%d").strftime("%d/%m/%Y")

    linhas = baixar(URL_SALARIO.format(inicio=br(inicio), fim=br(fim)))
    return [{"mes": datetime.strptime(l["data"], "%d/%m/%Y").strftime("%Y-%m-%d"), "valor": float(l["valor"])}
            for l in linhas]
