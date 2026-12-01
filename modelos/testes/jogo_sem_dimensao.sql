-- Todo jogo com leitura existe na dimensão.
SELECT DISTINCT f.appid FROM `{{projeto}}.marts.fct_jogadores_dia` AS f
LEFT JOIN `{{projeto}}.marts.dim_jogo` AS d USING (appid) WHERE d.appid IS NULL
