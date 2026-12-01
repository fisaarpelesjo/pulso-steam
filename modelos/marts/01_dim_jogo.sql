-- Dimensão de jogos para os painéis e para o agente.
CREATE OR REPLACE TABLE `{{projeto}}.marts.dim_jogo` AS
SELECT
  appid,
  nome,
  desenvolvedora,
  publicadora,
  donos_estimados,
  ROUND(nota_positiva * 100, 1) AS nota_positiva_pct,
  COALESCE(gratuito, FALSE) AS gratuito,
  generos,
  IF(ARRAY_LENGTH(generos) > 0, generos[OFFSET(0)], NULL) AS genero_principal,
  lancamento_texto,
  CONCAT('https://store.steampowered.com/app/', CAST(appid AS STRING)) AS url_loja,
  COALESCE(capa, CONCAT('https://cdn.cloudflare.steamstatic.com/steam/apps/', CAST(appid AS STRING), '/capsule_231x87.jpg')) AS capa_url,
  COALESCE(fundo, CONCAT('https://cdn.cloudflare.steamstatic.com/steam/apps/', CAST(appid AS STRING), '/library_hero.jpg')) AS fundo_url
FROM `{{projeto}}.staging.stg_jogos`;
