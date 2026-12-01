-- Efeito das promoções: cada sequência de dias com desconto no Brasil é uma promoção.
-- Compara a média dos picos diários durante a promoção com os 7 dias anteriores.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_efeito_promocao` AS
WITH dias AS (
  SELECT appid, dia, desconto_pct, em_promocao,
         COUNTIF(NOT em_promocao) OVER (PARTITION BY appid ORDER BY dia) AS grupo
  FROM `{{projeto}}.marts.fct_precos_dia`
),
promocoes AS (
  SELECT appid, grupo, MIN(dia) AS inicio, MAX(dia) AS fim, MAX(desconto_pct) AS desconto_pct
  FROM dias WHERE em_promocao
  GROUP BY appid, grupo
)
SELECT
  p.appid,
  p.inicio,
  p.fim,
  DATE_DIFF(p.fim, p.inicio, DAY) + 1 AS dias_de_promocao,
  p.desconto_pct,
  CAST(ROUND(AVG(IF(j.dia < p.inicio, j.pico, NULL))) AS INT64) AS pico_medio_antes,
  CAST(ROUND(AVG(IF(j.dia >= p.inicio, j.pico, NULL))) AS INT64) AS pico_medio_durante,
  ROUND(SAFE_DIVIDE(AVG(IF(j.dia >= p.inicio, j.pico, NULL)),
                    AVG(IF(j.dia < p.inicio, j.pico, NULL))) * 100 - 100, 1) AS efeito_pct
FROM promocoes AS p
LEFT JOIN `{{projeto}}.marts.fct_jogadores_dia` AS j
  ON j.appid = p.appid AND j.dia BETWEEN DATE_SUB(p.inicio, INTERVAL 7 DAY) AND p.fim
GROUP BY p.appid, p.inicio, p.fim, p.desconto_pct;
