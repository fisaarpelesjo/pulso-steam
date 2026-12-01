"""`python -m agente [ouvir|alertas|perguntar "texto"]`."""
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def montar(enviar=None):
    import anthropic
    from google.cloud import bigquery
    from google.oauth2 import service_account

    from . import analista
    from .bot import Assinaturas, Bot, Porteiro, Telegram
    from .orcamento import Orcamento

    projeto = os.environ["GCP_PROJETO"]
    credenciais = service_account.Credentials.from_service_account_file(os.environ["AGENTE_CREDENCIAIS"])
    bq = bigquery.Client(project=projeto, credentials=credenciais, location="US")
    dados = Path(os.environ.get("PULSO_DADOS", "dados"))
    telegram = Telegram(os.environ["TELEGRAM_TOKEN"]) if os.environ.get("TELEGRAM_TOKEN") else None
    # Sem chave da Anthropic o bot sobe assim mesmo: comandos fixos funcionam e as
    # perguntas livres avisam que a IA ainda não está ligada.
    cliente_ia = anthropic.Anthropic() if os.environ.get("ANTHROPIC_API_KEY") else None
    bot = Bot(
        cliente_ia, projeto, analista.executor_bigquery(bq),
        Orcamento(dados / "agente.db", float(os.environ.get("AGENTE_TETO_USD", "5")),
                  int(os.environ.get("AGENTE_PERGUNTAS_DIA", "20"))),
        Assinaturas(dados / "agente.db"),
        enviar or (telegram.enviar if telegram else (lambda chat, texto: print(texto))),
        porteiro=None if enviar else Porteiro(dados / "agente.db"),
        enviar_botoes=telegram.enviar_botoes if (telegram and not enviar) else None,
    )
    return bot, telegram


def main(argv: list[str]) -> int:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    etapa = argv[0] if argv else ""
    if etapa == "perguntar":
        bot, _ = montar(enviar=lambda chat, texto: print(texto))
        bot.tratar("terminal", " ".join(argv[1:]))
        return 0
    bot, telegram = montar()
    if etapa == "ouvir":
        telegram.ouvir(bot.tratar, bot.tratar_botao)
        return 0
    if etapa == "boletim":
        from datetime import date
        from . import boletim
        base = boletim.fatos(bot.executar, bot.projeto)
        texto, por_ia = boletim.escrever(bot.cliente_ia, base)
        boletim.gravar(Path(os.environ.get("PULSO_DADOS", "dados")) / "pulso.db", date.today(), texto, por_ia)
        if telegram:  # Telegram desligado desde 01/12/2026: o boletim vai só para o site
            for chat in bot.assinaturas.todos():
                telegram.enviar(chat, "📰 Boletim da semana\n\n" + texto)
        logging.info("Boletim gravado (IA: %s)", por_ia)
        return 0
    if etapa == "alertas":
        logging.info("Alertas enviados: %s", bot.alertar())
        if dono := os.environ.get("AGENTE_DONO_CHAT"):
            telegram.enviar(dono, bot.relatorio())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
