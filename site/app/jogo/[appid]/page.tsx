import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Linha } from "@/componentes/Linha";
import { brl, capa, diaCurto, hora, milhar, pct, usd } from "@/lib/formato";
import { carregarJogo, horaNobre, indiceJogos } from "@/lib/jogos";

const URL_SITE = "https://fisaarpelesjo.github.io/pulso-steam";
const BASE = process.env.NEXT_PUBLIC_BASE ?? "";

export const dynamicParams = false;

export function generateStaticParams() {
  const jogos = indiceJogos();
  // O export estático exige pelo menos uma rota; sem dados, gera uma página vazia que vira 404.
  return jogos.length ? jogos.map((j) => ({ appid: String(j.appid) })) : [{ appid: "0" }];
}

export async function generateMetadata({ params }: { params: Promise<{ appid: string }> }): Promise<Metadata> {
  const { appid } = await params;
  const j = carregarJogo(appid);
  if (!j) return {};
  const ultimo = j.dias[j.dias.length - 1];
  const titulo = `${j.nome}: quantas pessoas estão jogando agora`;
  const descricao = `${j.nome} teve pico de ${milhar(ultimo?.pico)} jogadores online na Steam em ${diaCurto(ultimo?.dia ?? "")}.` +
    ` Histórico hora a hora, horário de pico, preço no Brasil contra os EUA e efeito das promoções.`;
  const url = `${URL_SITE}/jogo/${j.appid}/`;
  return {
    title: `${titulo} | Pulso Steam`,
    description: descricao,
    alternates: { canonical: url },
    openGraph: { title: titulo, description: descricao, url, type: "website", locale: "pt_BR", siteName: "Pulso Steam", images: [{ url: j.capa_url }] },
    twitter: { card: "summary_large_image", title: titulo, description: descricao, images: [j.capa_url] },
  };
}

export default async function PaginaJogo({ params }: { params: Promise<{ appid: string }> }) {
  const { appid } = await params;
  const j = carregarJogo(appid);
  if (!j) notFound();

  const ultimo = j.dias[j.dias.length - 1];
  const maiorPico = j.dias.reduce((m, d) => (d.pico > m.pico ? d : m), j.dias[0]);
  const nobre = horaNobre(j.horas);
  const p = j.preco;

  return (
    <>
      <header className="topo">
        <div className="topo-dentro">
          <a href={`${BASE}/`} className="marca"><img src={`${BASE}/marca/simbolo.svg`} alt="" width={32} height={32} />Pulso <span>Steam</span></a>
          <nav aria-label="Seções"><a href={`${BASE}/#ranking`}>Ranking</a><a href={`${BASE}/#precos`}>Preços</a><a href={`${BASE}/#previsao`}>Previsão</a></nav>
        </div>
      </header>

      <section className="jogo-topo">
        <img className="jogo-fundo" src={j.fundo_url} alt="" />
        <div className="jogo-topo-dentro">
          <img className="jogo-capa" src={capa(j.appid, j.capa_url)} alt={`Capa de ${j.nome}`} width={231} height={87} />
          <div>
            <p className="slide-rotulo">{j.posicao ? `${j.posicao}º mais jogado entre os jogos acompanhados` : j.genero_principal ?? "Jogo"}</p>
            <h1 className="jogo-nome">{j.nome}</h1>
            <p className="jogo-sub">{[j.desenvolvedora, j.lancamento_texto, j.gratuito ? "gratuito" : null].filter(Boolean).join(" · ")}</p>
          </div>
        </div>
      </section>

      <main>
        <section className="numeros">
          <div><span>Pico em {diaCurto(ultimo.dia)}</span><strong>{milhar(ultimo.pico)}</strong></div>
          <div><span>Maior pico desde o início da coleta</span><strong>{milhar(maiorPico.pico)}</strong><small>{diaCurto(maiorPico.dia)}</small></div>
          <div><span>Horário de pico</span><strong>{nobre == null ? "—" : `${nobre}h`}</strong><small>horário de Brasília</small></div>
          <div><span>Avaliações positivas</span><strong>{j.nota_positiva_pct == null ? "—" : `${j.nota_positiva_pct.toLocaleString("pt-BR")}%`}</strong></div>
        </section>

        <section>
          <h2>Jogadores online nas últimas horas</h2>
          <Linha pontos={(j.horas ?? []).map((h) => ({ x: h.coletado_em, y: h.jogadores }))} rotuloX={hora}
                 descricao={`Jogadores online de ${j.nome} hora a hora`} />
        </section>

        <section>
          <h2>Pico por dia</h2>
          <Linha pontos={j.dias.map((d) => ({ x: d.dia, y: d.pico }))} rotuloX={diaCurto}
                 descricao={`Pico diário de jogadores de ${j.nome}`} />
        </section>

        {p && !j.gratuito && p.preco_brl != null && (
          <section>
            <h2>Preço no Brasil e nos EUA</h2>
            <div className="numeros">
              <div><span>Loja brasileira</span><strong>{brl(p.preco_brl)}</strong>{p.desconto_pct > 0 && <small>{p.desconto_pct}% de desconto</small>}</div>
              <div><span>Loja americana</span><strong>{usd(p.preco_usd)}</strong><small>{pct(p.preco_br_vs_eua_pct, false)} em reais pelo dólar do dia</small></div>
              <div><span>Horas de trabalho no Brasil</span><strong>{p.horas_trabalho_br?.toLocaleString("pt-BR") ?? "—"} h</strong><small>com salário mínimo</small></div>
              <div><span>Horas de trabalho nos EUA</span><strong>{p.horas_trabalho_eua?.toLocaleString("pt-BR") ?? "—"} h</strong><small>com o mínimo federal de US$ 7,25</small></div>
            </div>
          </section>
        )}

        {j.promocoes.length > 0 && (
          <section>
            <h2>Promoções acompanhadas</h2>
            <ul className="movimentos">
              {j.promocoes.map((pr) => (
                <li key={pr.inicio}><strong>-{pr.desconto_pct}%</strong><span>{diaCurto(pr.inicio)} a {diaCurto(pr.fim)}</span>
                  <small>{pr.efeito_pct == null ? "efeito ainda sem 7 dias de comparação" : `${pct(pr.efeito_pct)} no pico de jogadores`}</small></li>
              ))}
            </ul>
          </section>
        )}

        <p><a href={j.url_loja} rel="noopener">Ver {j.nome} na loja da Steam</a> · <a href={`${BASE}/`}>Voltar ao ranking</a></p>
      </main>

      <footer className="rodape-faixa"><div className="rodape">
        <p>Dados: API da Steam, SteamSpy e Banco Central. Projeto independente, sem ligação com a Valve. Steam é marca da Valve Corporation.</p>
      </div></footer>
    </>
  );
}
