// Previsão do BigQuery ML contra o que aconteceu: faixa de 90%, linha prevista e pontos reais.
import { hora, milhar } from "@/lib/formato";

export type LinhaPrevisao = { appid: number; nome: string; hora: string; previsto: number; minimo: number; maximo: number; real: number | null };
export type Acuracia = { escopo: string; nome: string | null; horas_avaliadas: number; mape_pct: number; cobertura_pct: number };

function Grafico({ linhas }: { linhas: LinhaPrevisao[] }) {
  const L = 560, A = 200, m = { e: 56, d: 8, t: 10, b: 24 };
  const max = Math.max(...linhas.map((l) => Math.max(l.maximo, l.real ?? 0))) * 1.05 || 1;
  const x = (i: number) => m.e + (i / Math.max(1, linhas.length - 1)) * (L - m.e - m.d);
  const y = (v: number) => m.t + (1 - v / max) * (A - m.t - m.b);
  const faixa = linhas.map((l, i) => `${i ? "L" : "M"}${x(i)},${y(l.maximo)}`).join("") +
    [...linhas].reverse().map((l, k) => `L${x(linhas.length - 1 - k)},${y(l.minimo)}`).join("") + "Z";
  const prevista = linhas.map((l, i) => `${i ? "L" : "M"}${x(i)},${y(l.previsto)}`).join("");
  return (
    <svg viewBox={`0 0 ${L} ${A}`} className="linha" role="img" aria-label={`Previsão de jogadores de ${linhas[0].nome}`}>
      <text x={m.e - 6} y={y(max / 1.05) + 4} textAnchor="end" className="linha-eixo">{milhar(max / 1.05)}</text>
      <path d={faixa} className="previsao-faixa" />
      <path d={prevista} className="previsao-linha" />
      {linhas.map((l, i) => l.real != null && <circle key={l.hora} cx={x(i)} cy={y(l.real)} r={2.6} className="previsao-real" />)}
      {linhas.map((l, i) => i % 6 === 0 && <text key={`h${l.hora}`} x={x(i)} y={A - 6} textAnchor="middle" className="linha-eixo">{hora(l.hora)}</text>)}
    </svg>
  );
}

export function Previsao({ linhas, acuracia }: { linhas: LinhaPrevisao[]; acuracia: Acuracia[] }) {
  const total = acuracia.find((a) => a.escopo === "todos");
  const porJogo = new Map<number, LinhaPrevisao[]>();
  for (const l of linhas) porJogo.set(l.appid, [...(porJogo.get(l.appid) ?? []), l]);
  const jogos = [...porJogo.values()].slice(0, 2);

  return (
    <section id="previsao">
      <h2>Previsão das próximas 24 horas</h2>
      {!linhas.length ? (
        <p className="vazio">
          Um modelo ARIMA no BigQuery ML passa a prever os jogadores de cada jogo assim que houver 72 horas de coleta.
          A previsão de ontem aparece aqui ao lado do que de fato aconteceu, com o erro medido.
        </p>
      ) : (
        <>
          <p className="apoio">
            Modelo ARIMA_PLUS no BigQuery ML, um por jogo, treinado todo dia com até 28 dias de leituras horárias.
            Faixa: intervalo de 90%. Pontos: jogadores medidos de verdade.
          </p>
          {total && (
            <div className="numeros">
              <div><span>Erro médio (MAPE)</span><strong>{total.mape_pct.toLocaleString("pt-BR")}%</strong><small>{milhar(total.horas_avaliadas)} horas avaliadas</small></div>
              <div><span>Dentro da faixa de 90%</span><strong>{total.cobertura_pct.toLocaleString("pt-BR")}%</strong><small>das horas medidas</small></div>
            </div>
          )}
          <div className="duas-colunas previsoes">
            {jogos.map((serie) => (
              <figure key={serie[0].appid} className="previsao-jogo"><figcaption>{serie[0].nome}</figcaption><Grafico linhas={serie} /></figure>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
