# Pulso Steam

Quantas pessoas estão jogando agora na Steam, hora a hora. Um projeto de dados de ponta a ponta com dados públicos: coleta por API, data warehouse no Google BigQuery, modelagem em SQL com testes de dados, modelo semântico no Power BI, agente de IA de analytics no Telegram e um site estático com os resultados.

Feito por [Filipe Sales](https://linkedin.com/in/fisaarpelesjo), engenheiro de dados e analytics engineer.

## O que o projeto responde

- Quais jogos têm mais jogadores online, e como isso varia ao longo do dia.
- Quem mais cresceu ou caiu na semana.
- Se uma promoção na loja trouxe jogadores, comparando a média do pico diário durante a promoção com os 7 dias anteriores.
- Se o jogo é mais barato no Brasil do que nos EUA, com o preço americano convertido pelo dólar PTAX do Banco Central.
- Quais dias saíram do normal: o pico do dia contra a média e o desvio padrão dos 28 dias anteriores.

## Arquitetura

```
API da Steam ─┐
SteamSpy ─────┼─► Python (VPS, systemd) ─► SQLite (histórico) ─► BigQuery raw ─► staging ─► marts
Banco Central ┘         de hora em hora          load job diário          SQL + testes de dados
                                                                                         │
                         ┌───────────────────────────────────────────────────────────────┤
                         ▼                               ▼                               ▼
              Site Next.js (GitHub Pages)     Agente no Telegram (Claude)        Power BI (TMDL)
              GitHub Actions exporta os       pergunta → SQL → resposta,         medidas DAX sobre
              marts e publica todo dia        conta só de leitura                os marts
```

### Coleta (`pulso/`)

- `fontes/steam.py`: jogadores online pela Steam Web API (sem chave), página da loja por país e as listas do SteamSpy, que definem o catálogo: os 300 jogos com maior pico, mais os mais jogados das últimas duas semanas e de todos os tempos.
- `fontes/bcb.py`: dólar PTAX (série 1 do SGS do Banco Central).
- `coleta.py`: grava tudo num SQLite, que é a fonte da verdade. A leitura de jogadores é carimbada na hora cheia (UTC).
- Agendamento por systemd (`deploy/`): `pulso-hora.timer` de hora em hora e `pulso-dia.timer` uma vez por dia (catálogo, loja, câmbio, carga, modelos e testes).

### BigQuery (`modelos/`)

O projeto usa o BigQuery no modo gratuito (sandbox), que tem duas restrições e uma decisão para cada uma:

- Tabelas e partições expiram em 60 dias: o histórico completo fica no SQLite e cada carga reenvia tudo por load job, que é gratuito.
- Não há DML nem streaming: cada modelo é um `CREATE OR REPLACE TABLE`, executado em ordem pelo `pulso/armazem.py` (staging, depois marts, pelo prefixo numérico).

| Camada | Tabela | Conteúdo |
|---|---|---|
| raw | `jogos`, `jogadores`, `loja`, `ptax` | Espelho do SQLite; `jogadores` particionada por dia e agrupada por jogo |
| staging | `stg_jogos`, `stg_jogadores`, `stg_precos` | Limpeza, dia no fuso de São Paulo, preço BR e EUA lado a lado, PTAX de fim de semana herdada do último dia útil |
| marts | `dim_jogo` | Dimensão de jogos com gênero, nota e link da loja |
| marts | `fct_jogadores_dia` | Pico, média e mínimo por jogo e dia |
| marts | `fct_precos_dia` | Preço, desconto e preço brasileiro como % do americano convertido |
| marts | `mart_tendencia_semanal` | Semana contra semana e posição no ranking |
| marts | `mart_efeito_promocao` | Cada promoção com o efeito sobre o pico de jogadores |
| marts | `mart_anomalias` | Dias com \|z\| ≥ 3 contra os 28 dias anteriores |
| marts | `mart_ranking_atual`, `mart_calor_recente` | Retrato do último dia e mapa de calor de 48 horas para o site |

Testes de dados (`modelos/testes/`): cada arquivo devolve as linhas que violam a regra (chave única, mínimo ≤ média ≤ pico, desconto entre 0 e 100, jogo sem dimensão e coleta com mais de 3 horas). Qualquer linha reprova a execução.

### Agente de IA (`agente/`)

Bot do Telegram que responde perguntas em português sobre os dados.

- `catalogo.md`: catálogo semântico com as tabelas, colunas e regras de resposta. Vai no prompt de sistema.
- `analista.py`: loop de tool use na Messages API com o Claude Haiku 5.5 (esforço baixo). O modelo chama a ferramenta `consultar` com SQL, recebe as linhas e responde em linguagem simples.
- `sql_seguro.py`: três barreiras de segurança, todas obrigatórias.
  1. Uma guarda aceita só `SELECT`/`WITH`, só tabelas do dataset `marts`, uma consulta por vez e sempre com `LIMIT`.
  2. A conta de serviço do agente só tem leitura no `marts`.
  3. Cada consulta tem um teto de bytes processados.
- `orcamento.py`: teto de gasto mensal com a API (US$ 5 por padrão) e limite de perguntas por pessoa por dia.
- Comandos `/ranking` e `/anomalias` respondem com SQL fixo, sem custo de IA. O comando `/alertas` liga o aviso diário de anomalias.

### Site (`site/`)

Next.js estático com gráficos em SVG feitos à mão (sem biblioteca de gráficos, para carregar rápido). O workflow `.github/workflows/site.yml` exporta os marts com `pulso/exportar.py`, usando a conta de leitura, gera o site e publica no GitHub Pages todo dia.

### Power BI (`powerbi/`)

Projeto PBIP com o modelo semântico em TMDL, versionado em texto. Inclui:
- as tabelas dos marts, importadas do BigQuery;
- uma tabela calendário;
- as relações entre elas;
- medidas DAX: pico médio diário, variação contra 7 dias antes com `DATEADD`, posição no ranking com `RANKX`, jogos em promoção, preço BR contra EUA pela mediana e efeito médio da promoção.

Para abrir, use o Power BI Desktop com o `PulsoSteam.pbip` e entre com uma conta Google que tenha acesso ao projeto do BigQuery.

## Rodar localmente

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
python -m pytest -q

# .env: GCP_PROJETO, GOOGLE_APPLICATION_CREDENTIALS, PULSO_DADOS
python -m pulso hora        # coleta de jogadores
python -m pulso dia         # catálogo, loja, câmbio, carga, modelos e testes

# agente: + ANTHROPIC_API_KEY, AGENTE_CREDENCIAIS e TELEGRAM_TOKEN
python -m agente perguntar "quais jogos mais cresceram essa semana?"
python -m agente ouvir

cd site && npm ci && npm run dev
```

## Fontes

- [Steam Web API](https://partner.steamgames.com/doc/webapi/ISteamUserStats#GetNumberOfCurrentPlayers) e a loja da Steam
- [SteamSpy API](https://steamspy.com/api.php)
- [Banco Central: SGS série 1, dólar PTAX](https://dadosabertos.bcb.gov.br/)

Projeto independente, sem ligação com a Valve.
