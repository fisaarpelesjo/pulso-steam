// Capa pequena do jogo no CDN público da Steam (231x87).
export const capa = (appid: number, url?: string | null) =>
  url || `https://cdn.cloudflare.steamstatic.com/steam/apps/${appid}/capsule_231x87.jpg`;

const inteiro = new Intl.NumberFormat("pt-BR");
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const dolares = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "USD" });

export const milhar = (n: number | null | undefined) => (n == null ? "—" : inteiro.format(Math.round(n)));
export const brl = (n: number | null | undefined) => (n == null ? "—" : reais.format(n));
export const usd = (n: number | null | undefined) => (n == null ? "—" : dolares.format(n));
export const pct = (n: number | null | undefined, sinal = true) =>
  n == null ? "—" : `${sinal && n > 0 ? "+" : ""}${n.toLocaleString("pt-BR", { maximumFractionDigits: 0 })}%`;

const fusoSP = { timeZone: "America/Sao_Paulo" } as const;
export const diaCurto = (iso: string) =>
  new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit", ...fusoSP });
export const hora = (iso: string) => new Date(iso).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", ...fusoSP });
export const dataHora = (iso: string) =>
  new Date(iso).toLocaleString("pt-BR", { day: "2-digit", month: "long", hour: "2-digit", minute: "2-digit", ...fusoSP });
