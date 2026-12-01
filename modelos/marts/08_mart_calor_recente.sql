-- Mapa de calor do site: leituras horárias das últimas 48 horas dos 12 jogos com
-- maior pico no período, com o nome do jogo.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_calor_recente` AS
WITH recente AS (
  SELECT appid, coletado_em, jogadores
  FROM `{{projeto}}.staging.stg_jogadores`
  WHERE coletado_em >= TIMESTAMP_SUB((SELECT MAX(coletado_em) FROM `{{projeto}}.staging.stg_jogadores`), INTERVAL 47 HOUR)
),
top AS (
  SELECT appid, MAX(jogadores) AS pico FROM recente GROUP BY appid ORDER BY pico DESC LIMIT 12
)
SELECT r.appid, d.nome, d.capa_url, t.pico AS pico_periodo, r.coletado_em, r.jogadores
FROM recente AS r
JOIN top AS t USING (appid)
JOIN `{{projeto}}.marts.dim_jogo` AS d USING (appid);
