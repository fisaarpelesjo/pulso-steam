import type { Movimento, Preco, Promocao, Ranking } from "@/lib/dados";
import { brl, capa, diaCurto, milhar, pct, usd } from "@/lib/formato";

function Capa({ appid, url }: { appid: number; url?: string }) {
  return <img className="capa" src={capa(appid, url)} alt="" width={92} height={35} loading="lazy" decoding="async" />;
}

export function TabelaRanking({ linhas }: { linhas: Ranking[] }) {
  if (!linhas.length) return <p className="vazio">O ranking sai depois do primeiro dia completo de coleta.</p>;
  const maior = linhas[0].pico;
  return (
    <table className="ranking">
      <caption>Pico de jogadores online em {diaCurto(linhas[0].dia)}, com a variação contra o mesmo dia da semana anterior.</caption>
      <thead><tr><th scope="col">#</th><th scope="col"><span className="sr-only">Capa</span></th><th scope="col">Jogo</th><th scope="col" className="num">Pico</th><th scope="col" className="num">7 dias</th></tr></thead>
      <tbody>
        {linhas.map((l) => (
          <tr key={l.appid}>
            <td className="num">{l.posicao}</td>
            <td className="celula-capa"><Capa appid={l.appid} url={l.capa_url} /></td>
            <td>
              <div className="celula-jogo">
                <a href={`${process.env.NEXT_PUBLIC_BASE ?? ""}/jogo/${l.appid}/`}>{l.nome}</a>
                <span className="barra" style={{ width: `${(l.pico / maior) * 100}%` }} aria-hidden />
              </div>
            </td>
            <td className="num">{milhar(l.pico)}</td>
            <td className={`num ${l.variacao_7d_pct == null ? "" : l.variacao_7d_pct >= 0 ? "sobe" : "desce"}`}>{pct(l.variacao_7d_pct)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Movimentos({ linhas }: { linhas: Movimento[] }) {
  if (!linhas.length) return <p className="vazio">Com 8 dias de coleta dá para comparar semana contra semana.</p>;
  return (
    <ul className="movimentos">
      {linhas.map((m) => (
        <li key={m.nome}>
          <Capa appid={m.appid} url={m.capa_url} />
          <strong className={m.variacao_7d_pct >= 0 ? "sobe" : "desce"}>{pct(m.variacao_7d_pct)}</strong>
          <span>{m.nome}</span>
          <small>{milhar(m.pico_7_dias_antes)} → {milhar(m.pico)}</small>
        </li>
      ))}
    </ul>
  );
}

// Preço brasileiro como % do americano convertido: barras divergentes em torno de 100%.
export function PrecoRegional({ linhas }: { linhas: Preco[] }) {
  if (!linhas.length) return <p className="vazio">Os preços aparecem depois da primeira coleta da loja.</p>;
  const amostra = [...linhas.slice(0, 6), ...linhas.slice(-4)].filter((l, i, a) => a.findIndex((x) => x.nome === l.nome) === i);
  const mediana = linhas[Math.floor(linhas.length / 2)].preco_br_vs_eua_pct;
  const meio = 50;
  return (
    <div className="precos">
      <p className="destaque-texto">
        Na mediana dos {linhas.length} jogos pagos sem promoção, o preço no Brasil equivale a <strong>{pct(mediana, false)}</strong> do
        preço americano convertido pelo dólar PTAX.
      </p>
      <ul>
        {amostra.map((l) => {
          const diferenca = Math.max(-meio, Math.min(meio, l.preco_br_vs_eua_pct - 100));
          return (
            <li key={l.nome}>
              <span className="nome"><Capa appid={l.appid} url={l.capa_url} />{l.nome}</span>
              <span className="trilho" aria-hidden>
                <span className={diferenca < 0 ? "abaixo" : "acima"}
                      style={{ width: `${(Math.abs(diferenca) / meio) * 50}%`, [diferenca < 0 ? "right" : "left"]: "50%" }} />
              </span>
              <span className="preco-loja">
                <span className={l.preco_br_vs_eua_pct < 100 ? "selo selo-verde" : "selo"}>{pct(l.preco_br_vs_eua_pct, false)}</span>
                <span className="valor">{brl(l.preco_brl)}<small>EUA {usd(l.preco_usd)}</small></span>
              </span>
            </li>
          );
        })}
      </ul>
      <p className="nota">Barra à esquerda do centro: mais barato no Brasil. Escala limitada a ±{meio} pontos.</p>
    </div>
  );
}

export function EfeitoPromocao({ linhas }: { linhas: Promocao[] }) {
  if (!linhas.length) {
    return <p className="vazio">Quando um jogo entrar em promoção com 7 dias de histórico antes, o efeito aparece aqui.</p>;
  }
  return (
    <table className="promocoes">
      <thead><tr><th scope="col">Jogo</th><th scope="col" className="num">Desconto</th><th scope="col" className="num">Antes</th><th scope="col" className="num">Durante</th><th scope="col" className="num">Efeito</th></tr></thead>
      <tbody>
        {linhas.map((p) => (
          <tr key={`${p.nome}${p.inicio}`}>
            <td><span className="com-capa"><Capa appid={p.appid} url={p.capa_url} /><span>{p.nome} <small>{diaCurto(p.inicio)}–{diaCurto(p.fim)}</small></span></span></td>
            <td className="num">{p.desconto_pct}%</td>
            <td className="num">{milhar(p.pico_medio_antes)}</td>
            <td className="num">{milhar(p.pico_medio_durante)}</td>
            <td className={`num ${p.efeito_pct >= 0 ? "sobe" : "desce"}`}>{pct(p.efeito_pct)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
