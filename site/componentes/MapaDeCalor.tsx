// O "pulso": uma linha por jogo, uma célula por hora, cor pela fração do pico do próprio jogo.
// Normalizar por jogo deixa visível o ritmo do dia de cada um, mesmo com escalas tão diferentes.
import type { Calor } from "@/lib/dados";
import { capa, hora, milhar } from "@/lib/formato";

const ESCALA = ["#1E3A52", "#23506E", "#2B6F96", "#3D93C4", "#66C0F4", "#BDE6FF"];

function cor(fracao: number) {
  const i = Math.min(ESCALA.length - 1, Math.floor(fracao * ESCALA.length));
  return ESCALA[Math.max(0, i)];
}

export function MapaDeCalor({ linhas }: { linhas: Calor[] }) {
  if (!linhas.length) return <p className="vazio">O mapa aparece depois das primeiras horas de coleta.</p>;

  const horas = [...new Set(linhas.map((l) => l.coletado_em))].sort();
  const jogos = [...new Map(linhas.map((l) => [l.appid, l])).values()].sort((a, b) => b.pico_periodo - a.pico_periodo);
  const valor = new Map(linhas.map((l) => [`${l.appid}|${l.coletado_em}`, l.jogadores]));

  // Grade fixa de 48 horas, preenchida da direita (mais recente) para a esquerda,
  // para o desenho não mudar de escala enquanto a coleta ainda tem poucas horas.
  const SLOTS = 48;
  const rotulo = 220, celula = 14, altura = 22, topo = 20;
  const largura = rotulo + SLOTS * celula;
  const inicio = SLOTS - Math.min(horas.length, SLOTS);
  const marcas = horas.filter((h) => new Date(h).getUTCHours() % 6 === 0);

  return (
    <figure className="calor">
      <div className="calor-rolagem">
        <svg viewBox={`0 0 ${largura} ${topo + jogos.length * altura}`} role="img"
             aria-label={`Jogadores online por hora nas últimas ${horas.length} horas, ${jogos.length} jogos com maior pico`}>
          {marcas.map((h) => {
            const x = rotulo + (inicio + horas.indexOf(h)) * celula;
            return <text key={h} x={x} y={12} className="calor-hora">{hora(h)}</text>;
          })}
          {jogos.map((j, i) => {
            const y = topo + i * altura;
            return (
              <g key={j.appid}>
                <image href={capa(j.appid, j.capa_url)} x={0} y={y + 2} width={47} height={18} preserveAspectRatio="xMidYMid slice" />
                <text x={54} y={y + 15} className="calor-jogo">{j.nome.length > 24 ? `${j.nome.slice(0, 23)}…` : j.nome}</text>
                {Array.from({ length: inicio }, (_, k) => (
                  <rect key={`v${k}`} x={rotulo + k * celula} y={y + 2} width={celula - 2} height={altura - 4} rx={2} fill="#16202D" />
                ))}
                {horas.map((h, k) => {
                  const n = valor.get(`${j.appid}|${h}`);
                  return (
                    <rect key={h} x={rotulo + (inicio + k) * celula} y={y + 2} width={celula - 2} height={altura - 4} rx={2}
                          fill={n == null ? "#16202D" : cor(n / j.pico_periodo)}>
                      <title>{`${j.nome}, ${hora(h)}: ${n == null ? "sem leitura" : `${milhar(n)} jogadores`}`}</title>
                    </rect>
                  );
                })}
              </g>
            );
          })}
        </svg>
      </div>
      <figcaption>
        {horas.length < SLOTS && <span className="nota-calor">Coleta iniciada há {horas.length} hora{horas.length === 1 ? "" : "s"}; a grade completa 48 horas em {SLOTS - horas.length} horas. </span>}
        <span className="legenda">
          menos {ESCALA.map((c) => <i key={c} style={{ background: c }} />)} mais jogadores, relativo ao pico de cada jogo
        </span>
      </figcaption>
    </figure>
  );
}
