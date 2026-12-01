-- Leituras horárias de jogadores online, com o dia no fuso de São Paulo.
CREATE OR REPLACE TABLE `{{projeto}}.staging.stg_jogadores`
PARTITION BY DATE(coletado_em)
CLUSTER BY appid AS
SELECT DISTINCT
  appid,
  coletado_em,
  DATE(coletado_em, 'America/Sao_Paulo') AS dia,
  jogadores
FROM `{{projeto}}.raw.jogadores`
WHERE jogadores IS NOT NULL AND jogadores >= 0;
