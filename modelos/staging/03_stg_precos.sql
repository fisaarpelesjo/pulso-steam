-- Preço diário no Brasil (BRL) e nos EUA (USD), lado a lado, com a PTAX do dia
-- (fim de semana e feriado herdam a última cotação conhecida) e o salário mínimo vigente.
CREATE OR REPLACE TABLE `{{projeto}}.staging.stg_precos` AS
WITH br AS (
  SELECT appid, dia, preco_inicial, preco_final, desconto_pct, gratuito
  FROM `{{projeto}}.raw.loja` WHERE pais = 'br'
),
us AS (
  SELECT appid, dia, preco_final AS preco_final_usd
  FROM `{{projeto}}.raw.loja` WHERE pais = 'us' AND moeda = 'USD'
),
cambio AS (
  SELECT d AS dia,
         LAST_VALUE(p.ptax IGNORE NULLS) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS ptax
  FROM UNNEST(GENERATE_DATE_ARRAY(
         (SELECT MIN(dia) FROM `{{projeto}}.raw.ptax`), CURRENT_DATE('America/Sao_Paulo'))) AS d
  LEFT JOIN `{{projeto}}.raw.ptax` AS p ON p.dia = d
)
SELECT
  br.appid,
  br.dia,
  br.gratuito,
  br.preco_inicial AS preco_cheio_brl,
  br.preco_final AS preco_brl,
  br.desconto_pct,
  us.preco_final_usd AS preco_usd,
  cambio.ptax,
  COALESCE(sm.valor, (SELECT valor FROM `{{projeto}}.raw.salario_minimo` ORDER BY mes DESC LIMIT 1)) AS salario_minimo
FROM br
LEFT JOIN us USING (appid, dia)
LEFT JOIN cambio USING (dia)
LEFT JOIN `{{projeto}}.raw.salario_minimo` AS sm ON sm.mes = DATE_TRUNC(br.dia, MONTH);
