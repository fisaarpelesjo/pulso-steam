import type { Metadata } from "next";
import { Bricolage_Grotesque, IBM_Plex_Sans } from "next/font/google";
import Script from "next/script";
import "./globals.css";

const titulo = Bricolage_Grotesque({ subsets: ["latin"], variable: "--fonte-titulo", display: "swap", weight: ["500", "700", "800"] });
const texto = IBM_Plex_Sans({ subsets: ["latin"], variable: "--fonte-texto", display: "swap", weight: ["400", "500", "600"] });

const GA = process.env.NEXT_PUBLIC_GA_ID ?? "";

export const metadata: Metadata = {
  title: "Pulso Steam: quem está jogando agora",
  description: "Jogadores online dos jogos mais jogados da Steam, hora a hora: pipeline no BigQuery, agente de IA no Telegram. Projeto de Filipe Sales.",
  authors: [{ name: "Filipe Sales" }],
  openGraph: { title: "Pulso Steam", description: "Quem está jogando agora na Steam, hora a hora.", type: "website", locale: "pt_BR" },
};

export default function Raiz({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={`${titulo.variable} ${texto.variable}`}>
      <body>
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
