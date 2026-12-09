/* ===========================================================================
   Mapa de como os 9 arquivos se conectam.

   Duas decisões de desenho:

   1. "Pedidos" fica no centro e tudo se organiza ao redor, porque é assim que
      a pessoa usa o dataset na prática — toda pergunta começa num pedido e
      caminha para fora. Um diagrama de banco de dados convencional (caixas em
      grade, cardinalidade em pé de galinha) estaria correto e seria ilegível
      para este público.

   2. Sobre a linha vai apenas o nome do código que liga os dois arquivos. A
      explicação em palavras ("1 pedido tem vários itens") sai do SVG e vira
      uma lista em HTML abaixo do desenho. Tentar encaixar as duas coisas na
      linha produzia rótulos sobrepostos às caixas e texto cortado — e o texto
      em HTML ainda é selecionável, pesquisável e maior.
   ======================================================================== */

(function () {
  "use strict";
  const NS = "http://www.w3.org/2000/svg";

  function el(n, a, p) {
    const e = document.createElementNS(NS, n);
    for (const k in a) if (a[k] !== undefined && a[k] !== null) e.setAttribute(k, a[k]);
    if (p) p.appendChild(e);
    return e;
  }
  function txt(p, x, y, s, a = {}) {
    const t = el("text", Object.assign({
      x, y, "font-family": "var(--fonte)", "font-size": 12, fill: "var(--ink-2)",
    }, a), p);
    t.textContent = s;
    return t;
  }

  /* "1,00 mi linhas" lê mal. Um público não técnico quer "1 milhão de linhas".
     "milhão" e "milhões" pedem a preposição; "mil" não — daí o parâmetro. */
  function quantidade(v, unidade) {
    let n, precisaDe = false;
    if (v >= 1e6) {
      const mi = v / 1e6;
      n = Math.abs(mi - 1) < 0.05 ? "1 milhão" : window.fmt.dec(mi, 1) + " milhões";
      precisaDe = true;
    } else if (v >= 1000) {
      n = window.fmt.dec(v / 1000, 0) + " mil";
    } else {
      n = window.fmt.int(v);
    }
    return unidade ? `${n}${precisaDe ? " de" : ""} ${unidade}` : n;
  }

  function caixa(svg, c) {
    const g = el("g", {}, svg);
    el("rect", {
      x: c.x, y: c.y, width: c.w, height: c.h, rx: 12,
      fill: c.destaque ? c.cor : "var(--surface)",
      stroke: c.destaque ? "none" : "var(--fio-forte)",
      "stroke-width": 1.5,
    }, g);
    if (!c.destaque) el("rect", { x: c.x, y: c.y, width: 5, height: c.h, rx: 2.5, fill: c.cor }, g);

    const tint = c.destaque ? "#fff" : "var(--ink)";
    const tsub = c.destaque ? "rgba(255,255,255,.88)" : "var(--muted)";
    const cx = c.x + c.w / 2;

    txt(g, cx, c.y + (c.destaque ? 36 : 28), c.nome, {
      "text-anchor": "middle", "font-size": c.destaque ? 19 : 14.5,
      "font-weight": 700, fill: tint,
    });
    txt(g, cx, c.y + (c.destaque ? 58 : 47), c.qtd, {
      "text-anchor": "middle", "font-size": c.destaque ? 13.5 : 12, fill: tsub,
    });
    if (c.destaque && c.extra) {
      txt(g, cx, c.y + 80, c.extra, {
        "text-anchor": "middle", "font-size": 12, fill: "rgba(255,255,255,.72)",
      });
    }
  }

  /* Liga duas caixas. Sobre a linha vai só o nome do código. */
  function liga(svg, de, para, chave, alerta) {
    const x1 = de.x + de.w / 2, y1 = de.y + de.h / 2;
    const x2 = para.x + para.w / 2, y2 = para.y + para.h / 2;
    const cor = alerta ? "var(--atencao)" : "var(--axis)";

    el("line", {
      x1, y1, x2, y2, stroke: cor, "stroke-width": alerta ? 2 : 1.5,
      "stroke-dasharray": alerta ? "6 4" : null,
    }, svg);

    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
    const larg = chave.length * 6.6 + 16;
    el("rect", {
      x: mx - larg / 2, y: my - 11, width: larg, height: 22, rx: 6,
      fill: "var(--surface)", stroke: "var(--fio)",
    }, svg);
    txt(svg, mx, my + 4, chave, {
      "text-anchor": "middle", "font-size": 11, "font-family": "var(--mono)",
      fill: alerta ? "#8a6400" : "var(--s1)", "font-weight": 620,
    });
  }

  function mapa(id, P) {
    const alvo = document.getElementById(id);
    if (!alvo) return;
    const W = 1060, H = 660;
    alvo.innerHTML = "";
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" }, alvo);

    const reg = {};
    P.fichas.forEach((fi) => { reg[fi.apelido] = fi.registros; });

    const C = {
      pedidos:  { x: 420, y: 286, w: 220, h: 108, nome: "PEDIDOS", cor: "var(--s1)",
                  qtd: quantidade(reg["Pedidos"], "pedidos"),
                  extra: "o arquivo central", destaque: true },

      clientes: { x: 34,  y: 308, w: 180, h: 64, nome: "Clientes", cor: "var(--s3)",
                  qtd: quantidade(reg["Clientes"], "linhas") },
      geo:      { x: 34,  y: 512, w: 180, h: 64, nome: "Geolocalização", cor: "var(--atencao)",
                  qtd: quantidade(reg["Geolocalização"], "linhas") },

      itens:    { x: 846, y: 184, w: 180, h: 64, nome: "Itens dos pedidos", cor: "var(--s2)",
                  qtd: quantidade(reg["Itens dos pedidos"], "itens") },
      pagtos:   { x: 846, y: 420, w: 180, h: 64, nome: "Pagamentos", cor: "var(--s4)",
                  qtd: quantidade(reg["Pagamentos"], "transações") },
      reviews:  { x: 440, y: 544, w: 180, h: 64, nome: "Avaliações", cor: "var(--s5)",
                  qtd: quantidade(reg["Avaliações"], "notas") },

      produtos: { x: 846, y: 32,  w: 180, h: 60, nome: "Produtos", cor: "var(--s7)",
                  qtd: quantidade(reg["Produtos"], "produtos") },
      vendedor: { x: 560, y: 110, w: 180, h: 60, nome: "Vendedores", cor: "var(--s7)",
                  qtd: quantidade(reg["Vendedores"], "vendedores") },
      traducao: { x: 560, y: 32,  w: 180, h: 60, nome: "Categorias (tradução)", cor: "var(--muted)",
                  qtd: reg["Tradução de categorias"] + " categorias" },
    };

    // Linhas antes das caixas, para as caixas ficarem por cima.
    liga(svg, C.pedidos, C.clientes, "customer_id");
    liga(svg, C.pedidos, C.itens, "order_id");
    liga(svg, C.pedidos, C.pagtos, "order_id");
    liga(svg, C.pedidos, C.reviews, "order_id");
    liga(svg, C.itens, C.produtos, "product_id");
    liga(svg, C.itens, C.vendedor, "seller_id");
    liga(svg, C.produtos, C.traducao, "categoria");
    liga(svg, C.clientes, C.geo, "CEP", true);

    Object.values(C).forEach((c) => caixa(svg, c));

    txt(svg, 34, 628, "A linha tracejada em amarelo é a ligação problemática — ver \"Como chegamos a esses números\".", {
      "font-size": 12, fill: "var(--muted)",
    });

    /* --------- a explicação em palavras, fora do SVG ---------- */
    const legenda = document.createElement("div");
    legenda.className = "ligacoes";
    legenda.innerHTML = P.ligacoes.map((l) => {
      const aviso = l.tipo === "problemático";
      return `
        <div class="ligacao${aviso ? " alerta" : ""}">
          <div class="par"><b>${l.de}</b> <i>→</i> <b>${l.para}</b></div>
          <code>${l.chave}</code>
          <div class="texto">${l.leitura}</div>
          <div class="tipo">${l.tipo}</div>
        </div>`;
    }).join("");
    alvo.appendChild(legenda);
  }

  window.DIAGRAMA = { mapa };
})();
