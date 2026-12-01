-- Jogadores por jogo e dia (fuso de São Paulo): pico, média e mínimo das leituras horárias.
CREATE OR REPLACE TABLE `{{projeto}}.marts.fct_jogadores_dia`
PARTITION BY dia
CLUSTER BY appid AS
SELECT
  appid,
  dia,
  MAX(jogadores) AS pico,
  CAST(ROUND(AVG(jogadores)) AS INT64) AS media,
  MIN(jogadores) AS minimo,
  COUNT(*) AS leituras
FROM `{{projeto}}.staging.stg_jogadores`
GROUP BY appid, dia;
