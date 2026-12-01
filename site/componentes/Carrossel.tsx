"use client";
// Carrossel do topo: os destaques do dia com a arte do jogo de fundo.
// Troca a cada 6 s, pausa com o mouse ou o foco dentro dele e não se move com "reduzir movimento".
import { useEffect, useState } from "react";
import type { Destaque } from "@/lib/dados";
import { brl, milhar, pct } from "@/lib/formato";

const INTERVALO = 6000;

function conteudo(d: Destaque): { rotulo: string; numero: string; texto: string } {
  switch (d.tipo) {
    case "mais_jogado":
      return { rotulo: "Mais jogado agora", numero: milhar(d.valor), texto: "jogadores online no pico do dia" };
    case "maior_alta":
      return { rotulo: "Maior alta da semana", numero: pct(d.valor), texto: `no pico contra 7 dias atrás, com ${milhar(d.extra)} jogadores` };
    case "maior_promocao":
      return { rotulo: "Maior promoção de hoje", numero: `-${d.valor}%`, texto: `sai por ${brl(d.extra)} na loja brasileira` };
    case "mais_barato_no_brasil":
      return { rotulo: "Mais barato no Brasil", numero: brl(d.extra), texto: `no Brasil: ${pct(d.valor, false)} do preço americano convertido pelo dólar do dia` };
    default:
      return { rotulo: "Fora do normal", numero: pct(d.valor), texto: `contra a média dos 28 dias anteriores, com ${milhar(d.extra)} jogadores` };
  }
}

export function Carrossel({ destaques }: { destaques: Destaque[] }) {
  const [atual, setAtual] = useState(0);
  const [pausado, setPausado] = useState(false);

  useEffect(() => {
    const reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (pausado || reduzir || destaques.length < 2) return;
    const id = window.setInterval(() => setAtual((i) => (i + 1) % destaques.length), INTERVALO);
    return () => window.clearInterval(id);
  }, [pausado, destaques.length]);

  if (!destaques.length) return null;

  return (
    <section className="carrossel" aria-roledescription="carrossel" aria-label="Destaques do dia"
             onMouseEnter={() => setPausado(true)} onMouseLeave={() => setPausado(false)}
             onFocus={() => setPausado(true)} onBlur={() => setPausado(false)}>
      {destaques.map((d, i) => {
        const c = conteudo(d);
        return (
          <article key={d.tipo} className={`slide ${i === atual ? "ativo" : ""}`} aria-hidden={i !== atual}
                   aria-roledescription="slide" aria-label={`${i + 1} de ${destaques.length}: ${c.rotulo}`}>
            <img className="slide-fundo" src={d.fundo_url} alt="" loading={i === 0 ? "eager" : "lazy"} decoding="async"
                 onError={(e) => { (e.currentTarget as HTMLImageElement).src = d.capa_url; }} />
            <div className="slide-texto">
              <p className="slide-rotulo">{c.rotulo}</p>
              <h2 className="slide-jogo">
                <a href={`https://store.steampowered.com/app/${d.appid}`} rel="noopener" tabIndex={i === atual ? 0 : -1}>{d.nome}</a>
              </h2>
              <p className="slide-numero">{c.numero}</p>
              <p className="slide-detalhe">{c.texto}</p>
            </div>
          </article>
        );
      })}
      <div className="slide-pontos" role="tablist" aria-label="Escolher destaque">
        {destaques.map((d, i) => (
          <button key={d.tipo} role="tab" aria-selected={i === atual} aria-label={conteudo(d).rotulo}
                  className={i === atual ? "ativo" : ""} onClick={() => setAtual(i)} />
        ))}
      </div>
    </section>
  );
}
