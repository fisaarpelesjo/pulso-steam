-- Saúde do pipeline: as últimas execuções com duração, linhas carregadas e testes de dados.
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_execucoes` AS
SELECT quando, etapa, segundos, linhas, testes, aprovado
FROM `{{projeto}}.raw.execucoes`
WHERE quando >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY);
