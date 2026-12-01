// Dados de cada jogo para as páginas /jogo/[appid] (pulso/exportar.py -> dados/jogos/*.json).
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

export type Jogo = {
  appid: number; nome: string; desenvolvedora: string | null; publicadora: string | null;
  donos_estimados: string | null; nota_positiva_pct: number | null; gratuito: boolean;
  genero_principal: string | null; generos: string[]; lancamento_texto: string | null;
  url_loja: string; capa_url: string; fundo_url: string; posicao: number | null;
  dias: { dia: string; pico: number; media: number; minimo: number }[];
  horas: { coletado_em: string; jogadores: number }[] | null;
  preco: {
    preco_brl: number | null; preco_cheio_brl: number | null; desconto_pct: number; preco_usd: number | null;
    preco_br_vs_eua_pct: number | null; horas_trabalho_br: number | null; horas_trabalho_eua: number | null;
    horas_br_vs_eua: number | null; dia: string;
  } | null;
  promocoes: { inicio: string; fim: string; desconto_pct: number; efeito_pct: number | null }[];
};

const PASTA = path.join(process.cwd(), "public", "dados");

export function indiceJogos(): { appid: number; nome: string; posicao: number | null }[] {
  const arquivo = path.join(PASTA, "jogos.json");
  return existsSync(arquivo) ? JSON.parse(readFileSync(arquivo, "utf-8")) : [];
}

export function carregarJogo(appid: string): Jogo | null {
  const arquivo = path.join(PASTA, "jogos", `${appid}.json`);
  return existsSync(arquivo) ? JSON.parse(readFileSync(arquivo, "utf-8")) : null;
}

// Hora do dia (Brasília) com mais jogadores em média nas leituras recentes: pista da origem do público.
export function horaNobre(horas: Jogo["horas"]): number | null {
  if (!horas?.length) return null;
  const soma = new Map<number, { total: number; n: number }>();
  for (const h of horas) {
    const hora = Number(new Date(h.coletado_em).toLocaleString("en-US", { hour: "numeric", hour12: false, timeZone: "America/Sao_Paulo" })) % 24;
    const atual = soma.get(hora) ?? { total: 0, n: 0 };
    soma.set(hora, { total: atual.total + h.jogadores, n: atual.n + 1 });
  }
  return [...soma.entries()].sort((a, b) => b[1].total / b[1].n - a[1].total / a[1].n)[0][0];
}
