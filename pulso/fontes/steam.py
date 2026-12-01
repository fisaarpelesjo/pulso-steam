"""Fontes públicas e gratuitas da Steam.

- Steam Web API: jogadores online agora (sem chave).
- Loja da Steam (appdetails): nome, gêneros, lançamento e preço por região.
- SteamSpy: listas de jogos mais jogados, que formam o catálogo acompanhado.
"""
import json
import time
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL_JOGADORES = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={appid}"
URL_LOJA = "https://store.steampowered.com/api/appdetails?appids={appid}&cc={pais}&l=portuguese"
URL_STEAMSPY = "https://steamspy.com/api.php?request={lista}"
LISTAS_STEAMSPY = ("top100in2weeks", "top100forever", "top100owned", "all&page=0")
# Da lista "all" (1.000 jogos com mais donos) ficam os de maior pico de jogadores do dia anterior.
TOP_POR_PICO = 300

Baixar = Callable[[str], dict]


def baixar_json(url: str, tentativas: int = 3) -> dict:
    """GET com espera crescente em 429/5xx; a loja da Steam limita ~200 chamadas a cada 5 minutos."""
    for tentativa in range(tentativas):
        try:
            req = Request(url, headers={"User-Agent": "pulso-steam/1.0 (+github.com/fisaarpelesjo/pulso-steam)"})
            with urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except HTTPError as e:
            if e.code in (429, 500, 502, 503) and tentativa < tentativas - 1:
                time.sleep(20 * (tentativa + 1))
                continue
            raise
        except (URLError, TimeoutError):
            if tentativa < tentativas - 1:
                time.sleep(5)
                continue
            raise
    raise RuntimeError(f"sem resposta: {url}")


def catalogo(baixar: Baixar = baixar_json, pausa: float = 3.0) -> list[dict]:
    """Jogos acompanhados: a união das listas do SteamSpy, sem repetir appid.

    O SteamSpy limita chamadas seguidas (a lista "all", uma por minuto), por isso a pausa."""
    jogos: dict[int, dict] = {}
    for i, lista in enumerate(LISTAS_STEAMSPY):
        if i:
            time.sleep(max(pausa, 61) if pausa and lista.startswith("all") else pausa)
        resposta = baixar(URL_STEAMSPY.format(lista=lista))
        if lista.startswith("all"):
            resposta = dict(sorted(resposta.items(), key=lambda kv: -int(kv[1].get("ccu") or 0))[:TOP_POR_PICO])
        for appid, dados in resposta.items():
            appid = int(appid)
            if appid not in jogos:
                jogos[appid] = {
                    "appid": appid,
                    "nome": dados.get("name") or "",
                    "desenvolvedora": dados.get("developer") or "",
                    "publicadora": dados.get("publisher") or "",
                    "donos_estimados": dados.get("owners") or "",
                    "avaliacoes_positivas": int(dados.get("positive") or 0),
                    "avaliacoes_negativas": int(dados.get("negative") or 0),
                }
    return sorted(jogos.values(), key=lambda j: j["appid"])


def jogadores_agora(appid: int, baixar: Baixar = baixar_json) -> int | None:
    """Jogadores online neste momento; None quando a Steam não informa (jogo sem estatística)."""
    resposta = baixar(URL_JOGADORES.format(appid=appid)).get("response", {})
    return resposta.get("player_count") if resposta.get("result") == 1 else None


def detalhes_loja(appid: int, pais: str, baixar: Baixar = baixar_json) -> dict | None:
    """Detalhes e preço do jogo na loja de um país (br, us). None se a loja não tem a página."""
    bloco = baixar(URL_LOJA.format(appid=appid, pais=pais)).get(str(appid), {})
    if not bloco.get("success"):
        return None
    dados = bloco["data"]
    preco = dados.get("price_overview") or {}
    lancamento = (dados.get("release_date") or {})
    return {
        "appid": appid,
        "pais": pais,
        "nome": dados.get("name") or "",
        "gratuito": bool(dados.get("is_free")),
        "generos": [g.get("description", "") for g in dados.get("genres") or []],
        "lancamento": lancamento.get("date") or "",
        "em_breve": bool(lancamento.get("coming_soon")),
        "moeda": preco.get("currency"),
        "preco_inicial": preco.get("initial", 0) / 100 if preco else None,
        "preco_final": preco.get("final", 0) / 100 if preco else None,
        "desconto_pct": preco.get("discount_percent", 0) if preco else 0,
        # Jogos recentes têm a capa num endereço com hash; a loja informa o certo.
        "capa": dados.get("capsule_image") or dados.get("header_image") or "",
        "fundo": dados.get("background_raw") or dados.get("background") or "",
    }
