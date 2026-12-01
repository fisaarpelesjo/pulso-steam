-- A última leitura de jogadores tem no máximo 3 horas.
SELECT MAX(coletado_em) AS ultima FROM `{{projeto}}.staging.stg_jogadores`
HAVING MAX(coletado_em) < TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 3 HOUR)
