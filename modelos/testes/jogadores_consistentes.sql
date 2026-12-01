-- Mínimo <= média <= pico, e nada negativo.
SELECT * FROM `{{projeto}}.marts.fct_jogadores_dia` WHERE minimo < 0 OR minimo > media OR media > pico
