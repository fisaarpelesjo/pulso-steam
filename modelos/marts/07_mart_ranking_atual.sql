-- Retrato do último dia completo (ou do dia atual, enquanto só existe ele): ranking por pico e variação contra 7 dias antes.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_ranking_atual` AS
WITH ultimo AS (
  SELECT COALESCE(
    (SELECT MAX(dia) FROM `{{projeto}}.marts.fct_jogadores_dia` WHERE dia < CURRENT_DATE('America/Sao_Paulo')),
    (SELECT MAX(dia) FROM `{{projeto}}.marts.fct_jogadores_dia`)) AS dia
)
SELECT
  hoje.appid,
  d.nome,
  d.capa_url,
  d.genero_principal,
  d.gratuito,
  hoje.dia,
  hoje.pico,
  semana.pico AS pico_7_dias_antes,
  ROUND(SAFE_DIVIDE(hoje.pico - semana.pico, semana.pico) * 100, 1) AS variacao_7d_pct,
  RANK() OVER (ORDER BY hoje.pico DESC) AS posicao,
  p.preco_brl,
  p.desconto_pct
FROM `{{projeto}}.marts.fct_jogadores_dia` AS hoje
JOIN ultimo USING (dia)
JOIN `{{projeto}}.marts.dim_jogo` AS d USING (appid)
LEFT JOIN `{{projeto}}.marts.fct_jogadores_dia` AS semana
  ON semana.appid = hoje.appid AND semana.dia = DATE_SUB(hoje.dia, INTERVAL 7 DAY)
LEFT JOIN `{{projeto}}.marts.fct_precos_dia` AS p
  ON p.appid = hoje.appid AND p.dia = hoje.dia;
