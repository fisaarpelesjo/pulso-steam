-- Preço diário com a comparação regional: quanto o preço brasileiro representa do
-- preço americano convertido pela PTAX (abaixo de 100% = mais barato no Brasil), e o
-- mesmo preço em horas de trabalho com salário mínimo: no Brasil, o mínimo mensal dividido
-- por 220 horas (jornada da CLT); nos EUA, o mínimo federal de US$ 7,25 por hora.
CREATE OR REPLACE TABLE `{{projeto}}.marts.fct_precos_dia`
PARTITION BY dia
CLUSTER BY appid AS
SELECT
  appid,
  dia,
  gratuito,
  preco_cheio_brl,
  preco_brl,
  desconto_pct,
  desconto_pct > 0 AS em_promocao,
  preco_usd,
  ptax,
  ROUND(preco_usd * ptax, 2) AS preco_usd_em_brl,
  ROUND(SAFE_DIVIDE(preco_brl, preco_usd * ptax) * 100, 1) AS preco_br_vs_eua_pct,
  salario_minimo,
  ROUND(SAFE_DIVIDE(preco_brl, salario_minimo / 220), 1) AS horas_trabalho_br,
  ROUND(SAFE_DIVIDE(preco_usd, 7.25), 1) AS horas_trabalho_eua,
  ROUND(SAFE_DIVIDE(SAFE_DIVIDE(preco_brl, salario_minimo / 220), SAFE_DIVIDE(preco_usd, 7.25)), 2) AS horas_br_vs_eua
FROM `{{projeto}}.staging.stg_precos`;
