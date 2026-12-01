// Linhagem dos dados lida do próprio SQL no build: cada modelo cria uma tabela e lê outras.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";

export type No = { id: string; camada: "raw" | "staging" | "marts" | "ml"; lê: string[] };

const MODELOS = path.join(process.cwd(), "..", "modelos");

export function linhagem(): No[] {
  if (!existsSync(MODELOS)) return [];
  const nos = new Map<string, No>();
  for (const camada of ["staging", "marts"] as const) {
    for (const arquivo of readdirSync(path.join(MODELOS, camada)).filter((a) => a.endsWith(".sql")).sort()) {
      const sql = readFileSync(path.join(MODELOS, camada, arquivo), "utf-8");
      const alvo = sql.match(/CREATE OR REPLACE TABLE `\{\{projeto\}\}\.(\w+)\.(\w+)`/);
      if (!alvo) continue;
      const id = `${alvo[1]}.${alvo[2]}`;
      const lidas = [...sql.matchAll(/`\{\{projeto\}\}\.(\w+)\.(\w+)`/g)].map((m) => `${m[1]}.${m[2]}`).filter((t) => t !== id);
      nos.set(id, { id, camada, lê: [...new Set(lidas)] });
      for (const t of lidas) {
        if (!nos.has(t) && t.startsWith("raw.")) nos.set(t, { id: t, camada: "raw", lê: [] });
      }
    }
  }
  // O modelo de previsão é criado pelo Python (pulso/armazem.py), não por um arquivo de modelo.
  nos.set("marts.modelo_jogadores", { id: "marts.modelo_jogadores", camada: "ml", lê: ["staging.stg_jogadores", "marts.fct_jogadores_dia"] });
  return [...nos.values()];
}
