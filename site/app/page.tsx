import { EfeitoPromocao, Movimentos, PrecoRegional, TabelaRanking } from "@/componentes/Graficos";
import { Carrossel } from "@/componentes/Carrossel";
import { HorasDeTrabalho } from "@/componentes/HorasDeTrabalho";
import { MapaDeCalor } from "@/componentes/MapaDeCalor";
import { Previsao } from "@/componentes/Previsao";
import { carregar } from "@/lib/dados";
import { dataHora, diaCurto, milhar } from "@/lib/formato";

const BASE = process.env.NEXT_PUBLIC_BASE ?? "";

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
            <a href="#autor">Autor</a>
          </nav>
        </div>
      </header>

      <Carrossel destaques={d.destaques} />

      <main id="inicio">
        <section className="abertura">
          <div className="lado-a-lado">
            <div>
              <h1>Quantas pessoas estão jogando agora na Steam</h1>
              <p className="lide">
                {r ? <>{milhar(r.jogos)} jogos acompanhados de hora em hora desde {diaCurto(r.desde)}, {milhar(r.leituras)} leituras até agora.</>
                   : <>Jogos mais jogados da Steam, acompanhados de hora em hora.</>}{" "}
                Cada linha abaixo é um jogo; cada quadrado, uma hora das últimas 48.
              </p>
            </div>
            {r && (
              <div className="numeros numeros-abertura">
                <div><span>Jogos acompanhados</span><strong>{milhar(r.jogos)}</strong></div>
                <div><span>Leituras até agora</span><strong>{milhar(r.leituras)}</strong></div>
                <div><span>Última leitura</span><strong>{dataHora(r.atualizado_em).split(" às ")[1] ?? ""}</strong><small>{diaCurto(r.atualizado_em)}, horário de Brasília</small></div>
              </div>
            )}
          </div>
          <MapaDeCalor linhas={d.calor} />
          {r?.atualizado_em && <p className="atualizado">Última leitura: {dataHora(r.atualizado_em)} (horário de Brasília).</p>}
        </section>

        <HorasDeTrabalho precos={d.precos} />

        {d.movimentos.length ? (
          <section id="ranking" className="duas-colunas">
            <div>
              <h2>Mais jogados</h2>
              <TabelaRanking linhas={d.ranking} />
            </div>
            <div className="coluna-fixa">
              <h2>Quem mais mudou em 7 dias</h2>
              <p className="apoio">Pico de ontem contra o mesmo dia da semana passada, entre jogos com pelo menos 2 mil jogadores.</p>
              <Movimentos linhas={d.movimentos} />
            </div>
          </section>
        ) : (
          <section id="ranking">
            <h2>Mais jogados</h2>
            <TabelaRanking linhas={d.ranking} />
          </section>
        )}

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
                ? "Escrito pela IA a partir dos números deste site; cada número do texto foi conferido antes de publicar."
                : "Gerado a partir dos números deste site."}
            </p>
          </section>
        )}

        <section id="autor" className="autor">
          <h2>Quem fez</h2>
          <div className="lado-a-lado">
            <div>
              <p className="autor-nome">Filipe Sales</p>
              <p>Engenheiro de dados e analytics engineer, com 7 anos de desenvolvimento de software.</p>
              <p>Aberto a vagas remotas (CLT ou PJ) e a projetos freelance de dados, BI e desenvolvimento web.</p>
            </div>
            <div className="cartao-contato">
              <span>Fale comigo</span>
              <a className="botao" href="mailto:filipesalesaraujo@gmail.com">filipesalesaraujo@gmail.com</a>
              <div className="cartao-links">
                <a href="https://linkedin.com/in/fisaarpelesjo" rel="noopener">LinkedIn</a>
                <a href="https://github.com/fisaarpelesjo" rel="noopener">GitHub</a>
              </div>
            </div>
          </div>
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
