-- Um jogo por linha: catálogo do SteamSpy enriquecido com a página mais recente da loja brasileira.
CREATE OR REPLACE TABLE `{{projeto}}.staging.stg_jogos` AS
WITH loja_recente AS (
  SELECT * EXCEPT (ordem) FROM (
    SELECT appid, nome, capa, fundo, gratuito, generos, lancamento, em_breve,
           ROW_NUMBER() OVER (PARTITION BY appid ORDER BY dia DESC) AS ordem
    FROM `{{projeto}}.raw.loja`
    WHERE pais = 'br'
  ) WHERE ordem = 1
)
SELECT
  j.appid,
  COALESCE(NULLIF(l.nome, ''), j.nome) AS nome,  -- a loja tem o nome atual (ex.: Counter-Strike 2)
  NULLIF(j.desenvolvedora, '') AS desenvolvedora,
  NULLIF(j.publicadora, '') AS publicadora,
  NULLIF(j.donos_estimados, '') AS donos_estimados,
  j.avaliacoes_positivas,
  j.avaliacoes_negativas,
  SAFE_DIVIDE(j.avaliacoes_positivas, j.avaliacoes_positivas + j.avaliacoes_negativas) AS nota_positiva,
  l.gratuito,
  ARRAY(SELECT JSON_VALUE(g) FROM UNNEST(JSON_QUERY_ARRAY(l.generos)) AS g) AS generos,
  l.lancamento AS lancamento_texto,
  l.em_breve,
  NULLIF(l.capa, '') AS capa,
  NULLIF(l.fundo, '') AS fundo
FROM `{{projeto}}.raw.jogos` AS j
LEFT JOIN loja_recente AS l USING (appid);
