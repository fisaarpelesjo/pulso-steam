-- appid único na dimensão de jogos.
SELECT appid FROM `{{projeto}}.marts.dim_jogo` GROUP BY appid HAVING COUNT(*) > 1
