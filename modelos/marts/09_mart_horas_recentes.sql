-- Leituras horárias das últimas 72 horas de todos os jogos, para as páginas por jogo.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_horas_recentes`
CLUSTER BY appid AS
SELECT appid, coletado_em, jogadores
FROM `{{projeto}}.staging.stg_jogadores`
WHERE coletado_em >= TIMESTAMP_SUB((SELECT MAX(coletado_em) FROM `{{projeto}}.staging.stg_jogadores`), INTERVAL 71 HOUR);
