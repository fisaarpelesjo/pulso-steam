// O insight principal: em dólar o jogo é mais barato no Brasil; em horas de trabalho, não.
import type { Preco } from "@/lib/dados";
import { brl, capa, pct, usd } from "@/lib/formato";

const mediana = (valores: number[]) => {
  const v = [...valores].sort((a, b) => a - b);
  return v.length ? v[Math.floor(v.length / 2)] : null;
};
const horas = (n: number | null | undefined) => (n == null ? "—" : `${n.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} horas de trabalho`);

export function HorasDeTrabalho({ precos }: { precos: Preco[] }) {
  const validos = precos.filter((p) => p.horas_br_vs_eua != null && p.horas_trabalho_br != null);
  if (!validos.length) return null;
  const dolar = mediana(validos.map((p) => p.preco_br_vs_eua_pct));
  const vezes = mediana(validos.map((p) => p.horas_br_vs_eua!));
  const exemplos = [...validos].sort((a, b) => b.preco_usd - a.preco_usd).slice(0, 6);
  const maior = Math.max(...exemplos.map((p) => p.horas_trabalho_br!));

  return (
    <section id="horas" className="horas">
      <h2>Mais barato no Brasil? Só em dólar</h2>
      <div className="lado-a-lado">
      <div>
      <p className="horas-tese">
        Convertido pelo dólar do dia, o jogo custa aqui <strong>{pct(dolar, false)}</strong> do preço americano.
        Medido em horas de trabalho com salário mínimo, ele custa <strong>{vezes?.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} vezes mais</strong>.
      </p>
      <p className="apoio">
        Mediana de {validos.length} jogos pagos sem promoção. Brasil: preço na loja dividido pelo salário mínimo por hora
        (mínimo mensal do Banco Central ÷ 220 horas). EUA: preço dividido pelo mínimo federal de US$ 7,25 por hora.
      </p>
      </div>
      <div className="numeros numeros-horas">
        <div><span>Em dólar, o jogo aqui custa</span><strong>{pct(dolar, false)}</strong><small>do preço americano</small></div>
        <div className="destaque-forte"><span>Em horas de trabalho, custa</span><strong>{vezes?.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}×</strong><small>mais que nos EUA</small></div>
      </div>
      </div>
      <ul className="horas-lista">
        {exemplos.map((p) => (
          <li key={p.appid}>
            <span className="nome"><img className="capa" src={capa(p.appid, p.capa_url)} alt="" width={64} height={24} loading="lazy" />{p.nome}</span>
            <span className="horas-barras" aria-hidden>
              <span className="br" style={{ width: `${(p.horas_trabalho_br! / maior) * 100}%` }} />
              <span className="eua" style={{ width: `${(p.horas_trabalho_eua! / maior) * 100}%` }} />
            </span>
            <span className="horas-valores">
              <span><b>Brasil</b> {horas(p.horas_trabalho_br)} <small>{brl(p.preco_brl)}</small></span>
              <span><b>EUA</b> {horas(p.horas_trabalho_eua)} <small>{usd(p.preco_usd)}</small></span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
