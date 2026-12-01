"""Bot do Telegram: comandos prontos (sem custo de IA) e perguntas livres para o analista."""
import json
import logging
import random
import sqlite3
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Callable
from urllib.request import Request, urlopen

from . import analista
from .orcamento import Orcamento

log = logging.getLogger("agente")

AJUDA = (
    "Oi! Eu sou o Pulso, um analista de dados dos jogos da Steam.\n\n"
    "Pergunte do seu jeito, por exemplo:\n"
    "• Quais jogos mais cresceram essa semana?\n"
    "• A promoção do Cyberpunk trouxe jogadores?\n"
    "• Quais jogos são mais baratos no Brasil que nos EUA?\n\n"
    "Comandos rápidos:\n"
    "/ranking — os 10 jogos com mais jogadores ontem\n"
    "/anomalias — jogos que dispararam ou despencaram\n"
    "/alertas — liga ou desliga o aviso diário de anomalias\n\n"
    "Dados: API oficial da Steam, SteamSpy e Banco Central, atualizados de hora em hora."
)

TAMANHO_MAXIMO = 300
INTERVALO_SEGUNDOS = 30
CACHE_SEGUNDOS = 3600

SQL_RANKING = """
SELECT posicao, nome, pico, variacao_7d_pct, dia
FROM `{p}.marts.mart_ranking_atual` ORDER BY posicao LIMIT 10
"""
SQL_ANOMALIAS = """
SELECT d.nome, a.dia, a.pico, a.media_28d, a.variacao_pct, a.tipo
FROM `{p}.marts.mart_anomalias` AS a JOIN `{p}.marts.dim_jogo` AS d USING (appid)
WHERE a.dia >= DATE_SUB((SELECT MAX(dia) FROM `{p}.marts.mart_anomalias`), INTERVAL {dias} DAY)
ORDER BY ABS(a.z) DESC LIMIT 10
"""


def milhar(n) -> str:
    return f"{int(n):,}".replace(",", ".") if n is not None else "—"


def texto_ranking(linhas: list[dict]) -> str:
    if not linhas:
        return "Ainda não tenho dados suficientes para o ranking."
    dia = linhas[0]["dia"]
    partes = [f"🎮 Mais jogados em {dia:%d/%m} (pico de jogadores online):"]
    for l in linhas:
        var = "" if l["variacao_7d_pct"] is None else f" ({l['variacao_7d_pct']:+.0f}% em 7 dias)".replace(".", ",")
        partes.append(f"{l['posicao']}. {l['nome']} — {milhar(l['pico'])}{var}")
    return "\n".join(partes)


def texto_anomalias(linhas: list[dict]) -> str:
    if not linhas:
        return "Nenhum jogo saiu do normal nos últimos dias (ou ainda faltam dias de coleta para medir)."
    partes = ["📈📉 Fora do normal (pico do dia contra a média dos 28 dias anteriores):"]
    for l in linhas:
        seta = "disparou" if l["tipo"] == "disparada" else "despencou"
        partes.append(f"• {l['nome']} {seta} em {l['dia']:%d/%m}: {milhar(l['pico'])} contra média de "
                      f"{milhar(l['media_28d'])} ({l['variacao_pct']:+.0f}%)")
    return "\n".join(partes)


class Assinaturas:
    def __init__(self, banco: Path):
        self.conn = sqlite3.connect(banco, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS alertas (chat TEXT PRIMARY KEY)")

    def alternar(self, chat: str) -> bool:
        if self.conn.execute("SELECT 1 FROM alertas WHERE chat = ?", (chat,)).fetchone():
            self.conn.execute("DELETE FROM alertas WHERE chat = ?", (chat,))
            self.conn.commit()
            return False
        self.conn.execute("INSERT INTO alertas VALUES (?)", (chat,))
        self.conn.commit()
        return True

    def todos(self) -> list[str]:
        return [c for (c,) in self.conn.execute("SELECT chat FROM alertas")]


EMOJIS = ["🎮", "🚀", "🍕", "⚽", "🎸", "🐱", "🌵", "🍩"]
RAJADA_MENSAGENS = 15      # mais que isso em 60 s bloqueia o chat
BLOQUEIO_SEGUNDOS = 24 * 3600


class Porteiro:
    """Verificação humana no primeiro contato e bloqueio de quem manda rajadas."""

    def __init__(self, banco: Path, sortear: Callable[[list], list] | None = None):
        self.conn = sqlite3.connect(banco, check_same_thread=False)
        self.conn.execute("CREATE TABLE IF NOT EXISTS verificados (chat TEXT PRIMARY KEY)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS bloqueados (chat TEXT PRIMARY KEY, ate REAL)")
        self.conn.commit()
        self.sortear = sortear or (lambda itens: random.sample(itens, len(itens)))
        self.desafios: dict[str, str] = {}
        self.mensagens: dict[str, deque] = defaultdict(lambda: deque(maxlen=RAJADA_MENSAGENS + 1))

    def verificado(self, chat: str) -> bool:
        return bool(self.conn.execute("SELECT 1 FROM verificados WHERE chat = ?", (chat,)).fetchone())

    def desafio(self, chat: str) -> tuple[str, list[str]]:
        opcoes = self.sortear(EMOJIS)[:4]
        certo = random.choice(opcoes)
        self.desafios[chat] = certo
        return f"Antes de começar, toque no {certo} para confirmar que você é uma pessoa.", opcoes

    def responder(self, chat: str, escolha: str) -> bool:
        if self.desafios.pop(chat, None) == escolha:
            self.conn.execute("INSERT OR IGNORE INTO verificados VALUES (?)", (chat,))
            self.conn.commit()
            return True
        return False

    def bloqueado(self, chat: str, agora: float) -> bool:
        linha = self.conn.execute("SELECT ate FROM bloqueados WHERE chat = ?", (chat,)).fetchone()
        return bool(linha and linha[0] > agora)

    def contar(self, chat: str, agora: float) -> bool:
        """Registra a mensagem; True se o chat acabou de ser bloqueado por rajada."""
        fila = self.mensagens[chat]
        fila.append(agora)
        if len(fila) > RAJADA_MENSAGENS and agora - fila[0] < 60:
            self.conn.execute("INSERT OR REPLACE INTO bloqueados VALUES (?, ?)", (chat, agora + BLOQUEIO_SEGUNDOS))
            self.conn.commit()
            return True
        return False

    def bloqueados_ativos(self, agora: float) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM bloqueados WHERE ate > ?", (agora,)).fetchone()[0]


class Bot:
    def __init__(self, cliente_ia, projeto: str, executar: analista.Executar, orcamento: Orcamento,
                 assinaturas: Assinaturas, enviar: Callable[[str, str], None], relogio: Callable[[], float] = time.time,
                 porteiro: Porteiro | None = None, enviar_botoes: Callable[[str, str, list], None] | None = None):
        self.cliente_ia, self.projeto, self.executar = cliente_ia, projeto, executar
        self.orcamento, self.assinaturas, self.enviar = orcamento, assinaturas, enviar
        self.porteiro = porteiro
        self.enviar_botoes = enviar_botoes or (lambda chat, texto, opcoes: enviar(chat, texto + " " + " ".join(opcoes)))
        self.historico: dict[str, deque] = defaultdict(lambda: deque(maxlen=6))
        self.relogio = relogio
        self.ultima: dict[str, float] = {}                  # chat -> hora da última pergunta à IA
        self.cache: dict[str, tuple[float, str]] = {}      # pergunta normalizada -> (hora, resposta)

    def tratar(self, chat: str, texto: str) -> None:
        if self.porteiro:
            agora = self.relogio()
            if self.porteiro.bloqueado(chat, agora):
                return  # silêncio: não gasta nada com quem está bloqueado
            if self.porteiro.contar(chat, agora):
                self.enviar(chat, "Muitas mensagens seguidas. O bot fica indisponível para você por 24 horas.")
                return
            if not self.porteiro.verificado(chat):
                pergunta, opcoes = self.porteiro.desafio(chat)
                self.enviar_botoes(chat, pergunta, opcoes)
                return
        texto = (texto or "").strip()
        comando = texto.split()[0].split("@")[0].lower() if texto.startswith("/") else ""
        if comando in ("/start", "/ajuda", "/help"):
            self.enviar(chat, AJUDA)
        elif comando == "/ranking":
            self.enviar(chat, texto_ranking(self.executar(SQL_RANKING.format(p=self.projeto))))
        elif comando == "/anomalias":
            self.enviar(chat, texto_anomalias(self.executar(SQL_ANOMALIAS.format(p=self.projeto, dias=7))))
        elif comando == "/alertas":
            ligado = self.assinaturas.alternar(chat)
            self.enviar(chat, "🔔 Alertas ligados: aviso todo dia quando um jogo sair do normal." if ligado
                        else "🔕 Alertas desligados.")
        elif comando:
            self.enviar(chat, "Não conheço esse comando. Mande /ajuda.")
        elif texto:
            self.perguntar(chat, texto)

    def perguntar(self, chat: str, pergunta: str) -> None:
        """Proteções contra abuso, da mais barata para a mais cara: tamanho, intervalo,
        cache (mesma pergunta na última hora sai de graça) e só então o orçamento."""
        if self.cliente_ia is None:
            self.enviar(chat, "As perguntas livres ainda estão sendo ligadas. Por enquanto, use /ranking ou /anomalias.")
            return
        if len(pergunta) > TAMANHO_MAXIMO:
            self.enviar(chat, f"Pergunta longa demais: use até {TAMANHO_MAXIMO} caracteres.")
            return
        agora = self.relogio()
        chave = " ".join(pergunta.lower().strip(" ?!.").split())
        guardada = self.cache.get(chave)
        if guardada and agora - guardada[0] < CACHE_SEGUNDOS:
            self.enviar(chat, guardada[1])
            return
        if agora - self.ultima.get(chat, -INTERVALO_SEGUNDOS) < INTERVALO_SEGUNDOS:
            self.enviar(chat, f"Espere {INTERVALO_SEGUNDOS} segundos entre uma pergunta e outra.")
            return
        motivo = self.orcamento.pode_perguntar(chat)
        if motivo:
            self.enviar(chat, motivo)
            return
        self.ultima[chat] = agora
        resultado = analista.responder(self.cliente_ia, self.projeto, self.executar, list(self.historico[chat])[-4:],
                                       pergunta)
        self.orcamento.registrar(chat, resultado["entrada"], resultado["saida"], analista.agora())
        self.historico[chat].extend([{"role": "user", "content": pergunta},
                                     {"role": "assistant", "content": resultado["texto"]}])
        self.cache[chave] = (agora, resultado["texto"])
        self.enviar(chat, resultado["texto"])

    def tratar_botao(self, chat: str, escolha: str) -> None:
        if not self.porteiro or self.porteiro.bloqueado(chat, self.relogio()):
            return
        if self.porteiro.responder(chat, escolha):
            self.enviar(chat, "Pronto! " + AJUDA)
        else:
            pergunta, opcoes = self.porteiro.desafio(chat)
            self.enviar_botoes(chat, "Não foi esse. " + pergunta, opcoes)

    def relatorio(self) -> str:
        """Resumo de uso para o dono do bot: perguntas, pessoas, gasto e bloqueios."""
        o = self.orcamento
        hoje = analista.agora()
        perguntas, pessoas = o.conn.execute(
            "SELECT COUNT(*), COUNT(DISTINCT chat) FROM gasto WHERE quando LIKE ?", (hoje.strftime("%Y-%m-%d") + "%",)).fetchone()
        bloqueados = self.porteiro.bloqueados_ativos(self.relogio()) if self.porteiro else 0
        return "\n".join([
            f"📊 Pulso, uso de hoje ({hoje:%d/%m})",
            f"Perguntas à IA: {perguntas}, de {pessoas} pessoa(s)",
            f"Gasto do dia: US$ {o.gasto_no_dia():.3f} de US$ {o.teto / 30:.3f}",
            f"Gasto do mês: US$ {o.gasto_no_mes():.2f} de US$ {o.teto:.2f}",
            f"Chats bloqueados por rajada: {bloqueados}",
        ])

    def alertar(self) -> int:
        linhas = self.executar(SQL_ANOMALIAS.format(p=self.projeto, dias=0))
        if not linhas:
            return 0
        texto = "🔔 Alerta do dia\n\n" + texto_anomalias(linhas)
        enviados = 0
        for chat in self.assinaturas.todos():
            self.enviar(chat, texto)
            enviados += 1
        return enviados


class Telegram:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def _post(self, metodo: str, dados: dict, timeout: int = 40) -> dict:
        req = Request(f"{self.base}/{metodo}", data=json.dumps(dados).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())

    def enviar(self, chat: str, texto: str) -> None:
        for i in range(0, len(texto), 4000):
            self._post("sendMessage", {"chat_id": chat, "text": texto[i:i + 4000]})

    def enviar_botoes(self, chat: str, texto: str, opcoes: list) -> None:
        teclado = {"inline_keyboard": [[{"text": o, "callback_data": o} for o in opcoes]]}
        self._post("sendMessage", {"chat_id": chat, "text": texto, "reply_markup": teclado})

    def digitando(self, chat: str) -> None:
        try:
            self._post("sendChatAction", {"chat_id": chat, "action": "typing"}, timeout=10)
        except Exception:
            pass

    def ouvir(self, tratar: Callable[[str, str], None], tratar_botao: Callable[[str, str], None] | None = None) -> None:
        deslocamento = 0
        while True:
            try:
                resposta = self._post("getUpdates", {"offset": deslocamento, "timeout": 30}, timeout=40)
            except Exception as e:
                log.warning("getUpdates falhou: %s", e)
                time.sleep(5)
                continue
            for atualizacao in resposta.get("result", []):
                deslocamento = atualizacao["update_id"] + 1
                botao = atualizacao.get("callback_query")
                if botao and tratar_botao:
                    try:
                        self._post("answerCallbackQuery", {"callback_query_id": botao["id"]}, timeout=10)
                        origem = botao.get("message") or {}
                        if (origem.get("chat") or {}).get("type") == "private":
                            tratar_botao(str(origem["chat"]["id"]), botao.get("data", ""))
                    except Exception:
                        log.exception("falha no botão")
                    continue
                mensagem = atualizacao.get("message") or {}
                if (mensagem.get("chat") or {}).get("type") != "private":
                    continue  # só conversa privada: grupos expõem o bot a muita gente de uma vez
                chat, texto = str((mensagem.get("chat") or {}).get("id", "")), mensagem.get("text")
                if not chat or not texto:
                    continue
                self.digitando(chat)
                try:
                    tratar(chat, texto)
                except Exception:
                    log.exception("falha ao responder %s", chat)
                    self.enviar(chat, "Tive um problema para responder agora. Tente de novo em instantes.")
