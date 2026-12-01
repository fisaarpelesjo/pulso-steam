-- Previsão das próximas 24 horas (a mais recente feita para cada hora) e acurácia das
-- previsões passadas: erro percentual absoluto de cada hora já acontecida.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_previsao` AS
WITH ultima AS (
  SELECT * EXCEPT (ordem) FROM (
    SELECT p.*, ROW_NUMBER() OVER (PARTITION BY appid, hora ORDER BY feita_em DESC) AS ordem
    FROM `{{projeto}}.raw.previsoes` AS p
  ) WHERE ordem = 1
)
SELECT
  u.appid, d.nome, u.feita_em, u.hora,
  CAST(ROUND(u.previsto) AS INT64) AS previsto,
  CAST(ROUND(u.minimo) AS INT64) AS minimo,
  CAST(ROUND(u.maximo) AS INT64) AS maximo,
  s.jogadores AS real,
  ROUND(SAFE_DIVIDE(ABS(u.previsto - s.jogadores), s.jogadores) * 100, 1) AS erro_pct,
  s.jogadores BETWEEN u.minimo AND u.maximo AS dentro_do_intervalo
FROM ultima AS u
JOIN `{{projeto}}.marts.dim_jogo` AS d USING (appid)
LEFT JOIN `{{projeto}}.staging.stg_jogadores` AS s ON s.appid = u.appid AND s.coletado_em = u.hora;
