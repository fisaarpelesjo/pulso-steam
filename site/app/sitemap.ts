import type { MetadataRoute } from "next";
import { indiceJogos } from "@/lib/jogos";

export const dynamic = "force-static";

const URL_SITE = "https://fisaarpelesjo.github.io/pulso-steam";

export default function sitemap(): MetadataRoute.Sitemap {
  const agora = new Date();
  return [
    { url: `${URL_SITE}/`, lastModified: agora, changeFrequency: "hourly", priority: 1 },
    ...indiceJogos().map((j) => ({
      url: `${URL_SITE}/jogo/${j.appid}/`, lastModified: agora, changeFrequency: "daily" as const, priority: j.posicao && j.posicao <= 25 ? 0.8 : 0.5,
    })),
  ];
}
