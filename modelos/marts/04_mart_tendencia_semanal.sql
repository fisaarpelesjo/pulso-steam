-- Semana a semana (segunda a domingo): média dos picos diários, variação contra a
-- semana anterior e posição no ranking da semana.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_tendencia_semanal` AS
WITH semanal AS (
  SELECT appid, DATE_TRUNC(dia, WEEK(MONDAY)) AS semana,
         CAST(ROUND(AVG(pico)) AS INT64) AS pico_medio, MAX(pico) AS pico_maximo, COUNT(*) AS dias
  FROM `{{projeto}}.marts.fct_jogadores_dia`
  GROUP BY appid, semana
)
SELECT
  s.*,
  LAG(pico_medio) OVER (PARTITION BY appid ORDER BY semana) AS pico_medio_semana_anterior,
  ROUND(SAFE_DIVIDE(pico_medio - LAG(pico_medio) OVER (PARTITION BY appid ORDER BY semana),
                    LAG(pico_medio) OVER (PARTITION BY appid ORDER BY semana)) * 100, 1) AS variacao_pct,
  RANK() OVER (PARTITION BY semana ORDER BY pico_medio DESC) AS posicao
FROM semanal AS s;
