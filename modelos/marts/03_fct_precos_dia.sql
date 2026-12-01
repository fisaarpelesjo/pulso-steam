-- Preço diário com a comparação regional: quanto o preço brasileiro representa do
-- preço americano convertido pela PTAX (abaixo de 100% = mais barato no Brasil).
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
  ROUND(SAFE_DIVIDE(preco_brl, preco_usd * ptax) * 100, 1) AS preco_br_vs_eua_pct
FROM `{{projeto}}.staging.stg_precos`;
