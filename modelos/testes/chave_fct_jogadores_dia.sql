-- Um registro por jogo e dia.
SELECT appid, dia FROM `{{projeto}}.marts.fct_jogadores_dia` GROUP BY appid, dia HAVING COUNT(*) > 1
