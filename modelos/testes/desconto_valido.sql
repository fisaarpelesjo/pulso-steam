-- Desconto entre 0 e 100 e preço com desconto nunca acima do preço cheio.
SELECT * FROM `{{projeto}}.marts.fct_precos_dia`
WHERE desconto_pct NOT BETWEEN 0 AND 100 OR preco_brl > preco_cheio_brl
