-- Boletins semanais (texto escrito pela IA a partir dos fatos do SQL, ou modelo fixo).
CREATE OR REPLACE TABLE `{{projeto}}.marts.mart_boletins` AS
SELECT semana, texto, por_ia FROM `{{projeto}}.raw.boletins`;
