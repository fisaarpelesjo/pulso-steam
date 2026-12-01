"""Coleta com fontes falsas: catálogo sem repetição, leitura por hora cheia e preço em reais."""
from datetime import date, datetime, timezone

from pulso import coleta

ALL = {"440": {"name": "TF2", "ccu": 50}, "10": {"name": "CS", "ccu": 5}}
STEAMSPY = {"570": {"name": "Dota 2", "developer": "Valve", "publisher": "Valve", "owners": "200M", "positive": 10, "negative": 2},
            "730": {"name": "Counter-Strike 2", "developer": "Valve", "publisher": "Valve", "owners": "100M"}}


def falso(url: str):
    if "steamspy" in url:
        return ALL if "request=all" in url else STEAMSPY
    if "GetNumberOfCurrentPlayers" in url:
        return {"response": {"player_count": 1000, "result": 1}} if "730" in url else {"response": {"result": 42}}
    if "appdetails" in url:
        appid = url.split("appids=")[1].split("&")[0]
        if appid == "570":
            return {"570": {"success": False}}
        return {"730": {"success": True, "data": {
            "name": "Counter-Strike 2", "is_free": False, "genres": [{"description": "Ação"}],
            "release_date": {"date": "21 ago. 2012", "coming_soon": False},
            "price_overview": {"currency": "BRL", "initial": 5999, "final": 2999, "discount_percent": 50},
            "header_image": "https://cdn/730/header_abc.jpg"}}}
    if "sgs.1619" in url:
        return [{"data": "01/11/2026", "valor": "1621.00"}]
    if "bcb.gov.br" in url:
        return [{"data": "28/11/2026", "valor": "5.4321"}]
    raise AssertionError(url)


def test_catalogo_une_listas_sem_repetir(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    assert coleta.atualizar_catalogo(conn, falso, pausa=0) == 4
    assert coleta.atualizar_catalogo(conn, falso, pausa=0) == 4
    assert conn.execute("SELECT COUNT(*) FROM jogos").fetchone()[0] == 4


def test_jogadores_na_hora_cheia_e_sem_dado_fica_de_fora(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    coleta.atualizar_catalogo(conn, falso, pausa=0)
    agora = datetime(2026, 12, 1, 14, 37, tzinfo=timezone.utc)

    assert coleta.coletar_jogadores(conn, falso, agora=agora, pausa=0) == 1
    linha = conn.execute("SELECT * FROM jogadores").fetchone()
    assert (linha["appid"], linha["coletado_em"], linha["jogadores"]) == (730, "2026-12-01T14:00:00+00:00", 1000)


def test_loja_grava_preco_em_reais_e_nao_repete_no_dia(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    coleta.atualizar_catalogo(conn, falso, pausa=0)
    hoje = date(2026, 12, 1)

    assert coleta.coletar_loja(conn, falso, hoje=hoje, paises=("br",), pausa=0) == 1
    assert coleta.coletar_loja(conn, falso, hoje=hoje, paises=("br",), pausa=0) == 0
    linha = conn.execute("SELECT * FROM loja").fetchone()
    assert (linha["preco_final"], linha["desconto_pct"], linha["moeda"]) == (29.99, 50, "BRL")
    assert linha["capa"] == "https://cdn/730/header_abc.jpg"


def test_ptax(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    assert coleta.coletar_ptax(conn, falso, hoje=date(2026, 12, 1)) == 1
    assert tuple(conn.execute("SELECT dia, ptax FROM ptax").fetchone()) == ("2026-11-28", 5.4321)


def test_salario_minimo(tmp_path):
    conn = coleta.abrir(tmp_path / "p.db")
    assert coleta.coletar_salario(conn, falso, hoje=date(2026, 12, 1)) == 1
    assert tuple(conn.execute("SELECT mes, valor FROM salario_minimo").fetchone()) == ("2026-11-01", 1621.0)
