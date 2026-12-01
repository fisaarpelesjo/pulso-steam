-- Anomalias: pico do dia contra a média e o desvio padrão dos 28 dias anteriores.
-- |z| >= 3, com pelo menos 7 dias de histórico, marca disparada ou queda fora do normal.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_anomalias` AS
WITH janela AS (
  SELECT appid, dia, pico,
         AVG(pico) OVER w AS media_28d,
         STDDEV_SAMP(pico) OVER w AS desvio_28d,
         COUNT(*) OVER w AS dias_historico
  FROM `{{projeto}}.marts.fct_jogadores_dia`
  WINDOW w AS (PARTITION BY appid ORDER BY UNIX_DATE(dia) RANGE BETWEEN 28 PRECEDING AND 1 PRECEDING)
)
SELECT
  appid, dia, pico,
  CAST(ROUND(media_28d) AS INT64) AS media_28d,
  ROUND(SAFE_DIVIDE(pico - media_28d, desvio_28d), 2) AS z,
  ROUND(SAFE_DIVIDE(pico - media_28d, media_28d) * 100, 1) AS variacao_pct,
  IF(pico > media_28d, 'disparada', 'queda') AS tipo
FROM janela
WHERE dias_historico >= 7 AND ABS(SAFE_DIVIDE(pico - media_28d, desvio_28d)) >= 3;
