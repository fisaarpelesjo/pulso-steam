// Gráfico de linha em SVG, sem biblioteca: série com área preenchida e eixo de valores.
import { milhar } from "@/lib/formato";

type Ponto = { x: string; y: number };

export function Linha({ pontos, rotuloX, descricao }: { pontos: Ponto[]; rotuloX: (x: string) => string; descricao: string }) {
  if (pontos.length < 2) return <p className="vazio">A curva aparece quando houver mais leituras.</p>;
  const L = 900, A = 240, margem = { e: 64, d: 8, t: 12, b: 26 };
  const max = Math.max(...pontos.map((p) => p.y)) * 1.08 || 1;
  const x = (i: number) => margem.e + (i / (pontos.length - 1)) * (L - margem.e - margem.d);
  const y = (v: number) => margem.t + (1 - v / max) * (A - margem.t - margem.b);
  const caminho = pontos.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.y).toFixed(1)}`).join("");
  const area = `${caminho}L${x(pontos.length - 1)},${A - margem.b}L${x(0)},${A - margem.b}Z`;
  const marcasY = [0, 0.5, 1].map((f) => f * max);
  const passo = Math.max(1, Math.ceil(pontos.length / 6));

  return (
    <svg viewBox={`0 0 ${L} ${A}`} className="linha" role="img" aria-label={descricao}>
      {marcasY.map((v) => (
        <g key={v}>
          <line x1={margem.e} x2={L - margem.d} y1={y(v)} y2={y(v)} className="linha-grade" />
          <text x={margem.e - 8} y={y(v) + 4} textAnchor="end" className="linha-eixo">{milhar(v)}</text>
        </g>
      ))}
      <path d={area} className="linha-area" />
      <path d={caminho} className="linha-traco" />
      {pontos.map((p, i) => i % passo === 0 && (
        <text key={p.x} x={x(i)} y={A - 6} textAnchor={i === 0 ? "start" : i >= pontos.length - passo ? "end" : "middle"} className="linha-eixo">{rotuloX(p.x)}</text>
      ))}
    </svg>
  );
}
