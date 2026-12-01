import type { Metadata } from "next";
import { readFileSync, existsSync } from "node:fs";
import path from "node:path";
import { linhagem, type No } from "@/lib/linhagem";
import { dataHora, milhar } from "@/lib/formato";

const BASE = process.env.NEXT_PUBLIC_BASE ?? "";

export const metadata: Metadata = {
  title: "Saúde do pipeline | Pulso Steam",
  description: "Execuções, testes de dados, tabelas e linhagem do pipeline do Pulso no BigQuery, atualizados a cada hora.",
};

type Execucao = { quando: string; etapa: string; segundos: number; linhas: string; testes: string; aprovado: boolean };
type Tabela = { tabela: string; linhas: number; bytes: number; atualizada_em: string };

function ler<T>(nome: string): T[] {
  const arquivo = path.join(process.cwd(), "public", "dados", `${nome}.json`);
  return existsSync(arquivo) ? JSON.parse(readFileSync(arquivo, "utf-8")) : [];
}

const CAMADAS: { id: No["camada"]; titulo: string }[] = [
  { id: "raw", titulo: "raw" }, { id: "staging", titulo: "staging" }, { id: "marts", titulo: "marts" }, { id: "ml", titulo: "BigQuery ML" },
];

// Linhagem em colunas por camada, com as ligações desenhadas em SVG.
function Linhagem({ nos }: { nos: No[] }) {
  const L = 1160, largura = 250, alturaNo = 26, gap = 8, topo = 30;
  const colunaX = (i: number) => 10 + i * ((L - largura - 20) / 3);
  const pos = new Map<string, { x: number; y: number }>();
  CAMADAS.forEach((c, i) => {
    nos.filter((n) => n.camada === c.id).forEach((n, k) => pos.set(n.id, { x: colunaX(i), y: topo + k * (alturaNo + gap) }));
  });
  const altura = Math.max(...[...pos.values()].map((p) => p.y)) + alturaNo + 10;
  return (
    <div className="calor-rolagem">
      <svg viewBox={`0 0 ${L} ${altura}`} className="linhagem" role="img" aria-label="Linhagem das tabelas do raw até os marts">
        {CAMADAS.map((c, i) => <text key={c.id} x={colunaX(i)} y={16} className="linhagem-camada">{c.titulo}</text>)}
        {nos.flatMap((n) => n.lê.map((origem) => {
          const a = pos.get(origem), b = pos.get(n.id);
          if (!a || !b) return null;
          const x1 = a.x + largura, y1 = a.y + alturaNo / 2, x2 = b.x, y2 = b.y + alturaNo / 2, m = (x1 + x2) / 2;
          return <path key={`${origem}>${n.id}`} d={`M${x1},${y1}C${m},${y1} ${m},${y2} ${x2},${y2}`} className="linhagem-liga" />;
        }))}
        {nos.map((n) => {
          const p = pos.get(n.id)!;
          return (
            <g key={n.id}>
              <rect x={p.x} y={p.y} width={largura} height={alturaNo} rx={3} className={`linhagem-no ${n.camada}`} />
              <text x={p.x + 10} y={p.y + 17} className="linhagem-nome">{n.id.split(".")[1]}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function Saude() {
  const execucoes = ler<Execucao>("execucoes");
  const tabelas = ler<Tabela>("tabelas");
  const nos = linhagem();
  const ultima = execucoes[0];

  return (
    <>
      <header className="topo">
        <div className="topo-dentro">
          <a href={`${BASE}/`} className="marca"><img src={`${BASE}/marca/simbolo.svg`} alt="" width={32} height={32} />Pulso <span>Steam</span></a>
          <nav aria-label="Seções"><a href={`${BASE}/`}>Início</a><a href={`${BASE}/#como-funciona`}>Como funciona</a></nav>
        </div>
      </header>
      <main>
        <section className="abertura">
          <h1>Saúde do pipeline</h1>
          <p className="lide">
            Cada hora o pipeline coleta, carrega o BigQuery, roda {nos.filter((n) => n.camada !== "raw").length} modelos
            e testa os dados. Esta página mostra se deu certo.
          </p>
          {ultima && (
            <div className="numeros">
              <div><span>Última execução</span><strong>{ultima.aprovado ? "Aprovada" : "Com falha"}</strong><small>{dataHora(ultima.quando)}</small></div>
              <div><span>Duração</span><strong>{ultima.segundos.toLocaleString("pt-BR")} s</strong><small>carga, modelos e testes</small></div>
              <div><span>Execuções em 7 dias</span><strong>{execucoes.length}</strong><small>{execucoes.filter((e) => e.aprovado).length} aprovadas</small></div>
            </div>
          )}
        </section>

        <section>
          <h2>Linhagem dos dados</h2>
          <p className="apoio">Lida do próprio SQL no build do site: cada caixa é uma tabela, cada linha mostra de onde ela vem.</p>
          <Linhagem nos={nos} />
        </section>

        <section className="duas-colunas">
          <div>
            <h2>Últimas execuções</h2>
            <table>
              <thead><tr><th scope="col">Quando</th><th scope="col">Etapa</th><th scope="col" className="num">Duração</th><th scope="col">Testes</th></tr></thead>
              <tbody>
                {execucoes.slice(0, 15).map((e) => {
                  const testes = Object.entries(JSON.parse(e.testes || "{}") as Record<string, number>);
                  return (
                    <tr key={e.quando}>
                      <td>{dataHora(e.quando)}</td><td>{e.etapa}</td><td className="num">{e.segundos.toLocaleString("pt-BR")} s</td>
                      <td className={e.aprovado ? "sobe" : "desce"}>{testes.filter(([, v]) => v === 0).length}/{testes.length} passaram</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div>
            <h2>Tabelas dos marts</h2>
            <table>
              <thead><tr><th scope="col">Tabela</th><th scope="col" className="num">Linhas</th></tr></thead>
              <tbody>
                {tabelas.map((t) => <tr key={t.tabela}><td>{t.tabela}</td><td className="num">{milhar(t.linhas)}</td></tr>)}
              </tbody>
            </table>
          </div>
        </section>
      </main>
      <footer className="rodape-faixa"><div className="rodape"><p>Projeto independente, sem ligação com a Valve.</p></div></footer>
    </>
  );
}
