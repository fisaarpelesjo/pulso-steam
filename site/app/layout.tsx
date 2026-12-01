import type { Metadata } from "next";
import { IBM_Plex_Sans } from "next/font/google";
import Script from "next/script";
import "./globals.css";

const texto = IBM_Plex_Sans({ subsets: ["latin"], variable: "--fonte-texto", display: "swap", weight: ["300", "400", "500", "700"] });

const GA = process.env.NEXT_PUBLIC_GA_ID ?? "";

const URL_SITE = "https://fisaarpelesjo.github.io/pulso-steam";
const DESCRICAO =
  "Quantas pessoas estão jogando agora na Steam: jogadores online dos jogos mais jogados, hora a hora, " +
  "preço no Brasil contra os EUA e efeito das promoções. Pipeline no BigQuery e agente de IA no Telegram.";

export const metadata: Metadata = {
  metadataBase: new URL(`${URL_SITE}/`),
  title: "Pulso Steam: quantas pessoas estão jogando agora na Steam",
  description: DESCRICAO,
  keywords: ["jogadores online Steam", "jogos mais jogados Steam", "ranking Steam", "preço Steam Brasil",
    "promoção Steam", "SteamDB", "BigQuery", "engenharia de dados", "portfólio de dados"],
  authors: [{ name: "Filipe Sales", url: "https://linkedin.com/in/fisaarpelesjo" }],
  creator: "Filipe Sales",
  alternates: { canonical: `${URL_SITE}/` },
  robots: { index: true, follow: true },
  // Código de verificação do Google Search Console (variável GOOGLE_VERIFICACAO do repositório).
  verification: process.env.NEXT_PUBLIC_GOOGLE_VERIFICACAO ? { google: process.env.NEXT_PUBLIC_GOOGLE_VERIFICACAO } : undefined,
  icons: { apple: "apple-touch-icon.png" },
  openGraph: {
    type: "website", locale: "pt_BR", url: `${URL_SITE}/`, siteName: "Pulso Steam",
    title: "Quantas pessoas estão jogando agora na Steam", description: DESCRICAO,
    images: [{ url: "og.png", width: 1200, height: 630, alt: "Pulso Steam: quantas pessoas estão jogando agora na Steam" }],
  },
  twitter: { card: "summary_large_image", title: "Quantas pessoas estão jogando agora na Steam", description: DESCRICAO, images: ["og.png"] },
};

// Dados estruturados: o conjunto de dados (aparece no Google Dataset Search) e o autor.
const JSON_LD = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Dataset",
      name: "Pulso: jogadores online dos jogos mais jogados da Steam",
      description: DESCRICAO,
      url: `${URL_SITE}/`,
      inLanguage: "pt-BR",
      isAccessibleForFree: true,
      creator: { "@id": "#filipe" },
      temporalCoverage: "2026-12-01/..",
      measurementTechnique: "Leitura horária da API GetNumberOfCurrentPlayers da Steam",
      variableMeasured: ["jogadores online", "pico diário de jogadores", "preço na loja brasileira", "preço na loja americana", "desconto"],
      isBasedOn: ["https://api.steampowered.com", "https://steamspy.com/api.php", "https://dadosabertos.bcb.gov.br"],
      license: "https://creativecommons.org/licenses/by/4.0/",
    },
    {
      "@type": "Person",
      "@id": "#filipe",
      name: "Filipe Sales",
      jobTitle: "Engenheiro de Dados e Analytics Engineer",
      sameAs: ["https://linkedin.com/in/fisaarpelesjo", "https://github.com/fisaarpelesjo"],
    },
  ],
};

export default function Raiz({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={texto.variable}>
      <body>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(JSON_LD) }} />
        {children}
        {GA && (
          <>
            <Script src={`https://www.googletagmanager.com/gtag/js?id=${GA}`} strategy="lazyOnload" />
            <Script id="ga" strategy="lazyOnload">
              {`window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('js',new Date());gtag('config','${GA}');`}
            </Script>
          </>
        )}
      </body>
    </html>
  );
}
