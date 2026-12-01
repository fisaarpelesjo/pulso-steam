import { EfeitoPromocao, Movimentos, PrecoRegional, TabelaRanking } from "@/componentes/Graficos";
import { Carrossel } from "@/componentes/Carrossel";
import { HorasDeTrabalho } from "@/componentes/HorasDeTrabalho";
import { MapaDeCalor } from "@/componentes/MapaDeCalor";
import { Previsao } from "@/componentes/Previsao";
import { carregar } from "@/lib/dados";
import { dataHora, diaCurto, milhar } from "@/lib/formato";

const BOT = process.env.NEXT_PUBLIC_TELEGRAM_BOT ?? "";
const BASE = process.env.NEXT_PUBLIC_BASE ?? "";
const REPO = "https://github.com/fisaarpelesjo/pulso-steam";

const ETAPAS = [
  { titulo: "Coleta", texto: "Python lê a API oficial da Steam a cada hora: jogadores online dos jogos mais jogados, listados pelo SteamSpy. Uma vez por dia, preço na loja do Brasil e dos EUA e o dólar PTAX do Banco Central." },
  { titulo: "Histórico", texto: "Cada leitura vai para um SQLite na VPS, a fonte da verdade. O BigQuery gratuito apaga tabelas com mais de 60 dias, então a carga reenvia o histórico inteiro (load job, sem custo)." },
  { titulo: "Modelagem no BigQuery", texto: "SQL em três camadas: raw, staging e marts, com tabelas particionadas por dia e agrupadas por jogo. Os marts calculam tendência semanal, efeito de promoção, preço regional e anomalias por desvio padrão." },
  { titulo: "Testes de dados", texto: "Toda carga roda testes: chave única, mínimo ≤ média ≤ pico, desconto válido, jogo sem dimensão e coleta com menos de 3 horas. Qualquer falha marca a execução como erro." },
  { titulo: "Site e agente", texto: "O GitHub Actions exporta os marts e publica este site em Next.js estático. O agente no Telegram usa Claude Haiku com um catálogo semântico: escreve o SQL, roda com uma conta só de leitura e explica a resposta." },
];

export default function Pagina() {
  const d = carregar();
  const r = d.resumo;

  return (
    <>
      <header className="topo">
        <div className="topo-dentro">
          <a href="#inicio" className="marca"><img src={`${BASE}/marca/simbolo.svg`} alt="" width={32} height={32} />Pulso <span>Steam</span></a>
          <nav aria-label="Seções">
            <a href="#ranking">Ranking</a>
            <a href="#precos">Preços</a>
            <a href="#previsao">Previsão</a>
            <a href="#pergunte">Pergunte</a>
            <a href="#como-funciona">Como funciona</a>
            <a href="#autor">Autor</a>
          </nav>
        </div>
      </header>

      <Carrossel destaques={d.destaques} />

      <main id="inicio">
        <section className="abertura">
          <h1>Quantas pessoas estão jogando agora na Steam</h1>
          <p className="lide">
            {r ? <>{milhar(r.jogos)} jogos acompanhados de hora em hora desde {diaCurto(r.desde)}, {milhar(r.leituras)} leituras até agora.</>
               : <>Jogos mais jogados da Steam, acompanhados de hora em hora.</>}{" "}
            Cada linha abaixo é um jogo; cada quadrado, uma hora das últimas 48.
          </p>
          <MapaDeCalor linhas={d.calor} />
          {r?.atualizado_em && <p className="atualizado">Última leitura: {dataHora(r.atualizado_em)} (horário de Brasília).</p>}
        </section>

        <HorasDeTrabalho precos={d.precos} />

        <section id="ranking" className="duas-colunas">
          <div>
            <h2>Mais jogados</h2>
            <TabelaRanking linhas={d.ranking} />
          </div>
          <div>
            <h2>Quem mais mudou em 7 dias</h2>
            <p className="apoio">Pico de ontem contra o mesmo dia da semana passada, entre jogos com pelo menos 2 mil jogadores.</p>
            <Movimentos linhas={d.movimentos} />
          </div>
        </section>

        <Previsao linhas={d.previsao} acuracia={d.acuracia} />

        <section id="precos">
          <h2>O jogo é mais barato no Brasil?</h2>
          <p className="apoio">Preço na loja brasileira comparado ao americano convertido pelo dólar do dia.</p>
          <PrecoRegional linhas={d.precos} />
        </section>

        <section id="promocoes">
          <h2>Promoção traz jogador?</h2>
          <p className="apoio">Média do pico diário durante a promoção contra os 7 dias anteriores.</p>
          <EfeitoPromocao linhas={d.promocoes} />
        </section>

        {d.boletins[0] && (
          <section id="boletim" className="boletim">
            <h2>Boletim da semana de {diaCurto(d.boletins[0].semana)}</h2>
            {d.boletins[0].texto.split(/\n+/).map((p) => <p key={p.slice(0, 40)}>{p}</p>)}
            <p className="nota">
              {d.boletins[0].por_ia
                ? "Escrito pela IA a partir dos números do pipeline; cada número do texto foi conferido contra os dados antes de publicar."
                : "Gerado a partir dos números do pipeline."}
            </p>
          </section>
        )}

        <section id="pergunte" className="pergunte">
          <h2>Pergunte ao Pulso</h2>
          <p>
            Um agente de IA no Telegram responde perguntas sobre esses dados em português: &ldquo;qual jogo mais cresceu essa
            semana?&rdquo;, &ldquo;o Counter-Strike 2 perdeu jogadores?&rdquo;. Ele escreve a consulta no BigQuery, confere o
            resultado e explica em linguagem simples. Também avisa quando algum jogo dispara ou despenca.
          </p>
          {BOT ? <a className="botao" href={`https://t.me/${BOT}`} rel="noopener">Conversar com o Pulso no Telegram</a>
               : <p className="nota">O link do bot entra aqui assim que ele for publicado.</p>}
        </section>

        <section id="como-funciona">
          <h2>Como funciona</h2>
          <ol className="etapas">
            {ETAPAS.map((e) => (
              <li key={e.titulo}><h3>{e.titulo}</h3><p>{e.texto}</p></li>
            ))}
          </ol>
          <p className="stack">Python · Google BigQuery · SQL · SQLite · Claude API · Next.js · React · TypeScript · GitHub Actions · systemd</p>
          <p><a href={`${BASE}/saude/`}>Ver a saúde do pipeline</a> · <a href={REPO} rel="noopener">Ver o código no GitHub</a></p>
        </section>

        <section id="autor" className="autor">
          <h2>Quem fez</h2>
          <p>
            Filipe Sales, engenheiro de dados e analytics engineer, com 7 anos de desenvolvimento de software. No trabalho
            cuido de pipelines no BigQuery, modelos no Power BI, atribuição de mídia paga e um agente de IA de analytics.
            Este projeto refaz essa mesma cadeia com dados públicos, do zero.
          </p>
          <p>Aberto a vagas remotas (CLT ou PJ) e a projetos freelance de dados, BI e desenvolvimento web.</p>
          <ul className="contatos">
            <li><a href="https://linkedin.com/in/fisaarpelesjo" rel="noopener">LinkedIn</a></li>
            <li><a href="https://github.com/fisaarpelesjo" rel="noopener">GitHub</a></li>
            <li><a href="mailto:filipesalesaraujo@gmail.com">filipesalesaraujo@gmail.com</a></li>
          </ul>
        </section>
      </main>

      <footer className="rodape-faixa">
        <div className="rodape">
          <p>Dados: API da Steam, SteamSpy e Banco Central. Projeto independente, sem ligação com a Valve. Steam é marca da Valve Corporation.</p>
        </div>
      </footer>
    </>
  );
}
