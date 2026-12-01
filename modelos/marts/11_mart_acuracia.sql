-- Placar da previsão: erro percentual absoluto médio (MAPE) e cobertura do intervalo de 90%,
-- por jogo e no total, só com horas que já aconteceram.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_acuracia` AS
SELECT
  IFNULL(CAST(appid AS STRING), 'todos') AS escopo,
  ANY_VALUE(nome) AS nome,
  COUNT(*) AS horas_avaliadas,
  ROUND(AVG(erro_pct), 1) AS mape_pct,
  ROUND(COUNTIF(dentro_do_intervalo) / COUNT(*) * 100, 1) AS cobertura_pct
FROM `{{projeto}}.marts.mart_previsao`
WHERE real IS NOT NULL
GROUP BY ROLLUP (appid);
