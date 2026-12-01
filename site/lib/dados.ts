// Dados exportados dos marts do BigQuery (pulso/exportar.py), lidos no build.
import { readFileSync, existsSync } from "node:fs";
import path from "node:path";

export type Resumo = { jogos: number; leituras: number; dias: number; desde: string; atualizado_em: string };
export type Calor = { appid: number; nome: string; capa_url?: string; pico_periodo: number; coletado_em: string; jogadores: number };
export type Ranking = {
  posicao: number; appid: number; nome: string; capa_url?: string; genero_principal: string | null; gratuito: boolean;
  pico: number; variacao_7d_pct: number | null; preco_brl: number | null; desconto_pct: number | null; dia: string;
};
export type Movimento = { appid: number; nome: string; capa_url?: string; pico: number; pico_7_dias_antes: number; variacao_7d_pct: number };
export type Promocao = {
  appid: number; nome: string; capa_url?: string; inicio: string; fim: string; dias_de_promocao: number; desconto_pct: number;
  pico_medio_antes: number | null; pico_medio_durante: number | null; efeito_pct: number;
};
export type Preco = {
  appid: number; nome: string; capa_url?: string; preco_brl: number; preco_usd: number; ptax: number; preco_usd_em_brl: number; preco_br_vs_eua_pct: number;
};
export type Anomalia = { appid: number; nome: string; dia: string; pico: number; media_28d: number; variacao_pct: number; tipo: string };

function ler<T>(nome: string): T[] {
  const arquivo = path.join(process.cwd(), "public", "dados", `${nome}.json`);
  return existsSync(arquivo) ? (JSON.parse(readFileSync(arquivo, "utf-8")) as T[]) : [];
}

export function carregar() {
  return {
    resumo: ler<Resumo>("resumo")[0] ?? null,
    calor: ler<Calor>("calor"),
    ranking: ler<Ranking>("ranking"),
    movimentos: ler<Movimento>("movimentos"),
    promocoes: ler<Promocao>("promocoes"),
    precos: ler<Preco>("precos"),
    anomalias: ler<Anomalia>("anomalias"),
  };
}
