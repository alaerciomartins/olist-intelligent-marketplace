/* ===========================================================================
   Gráficos do painel — SVG puro, sem biblioteca externa.

   Mesmas regras de visualização do relatório (uma série uma cor, nunca dois
   eixos, grade em fio de cabelo, rótulo direto seletivo, tooltip em toda
   marca), com dois acréscimos pensados para público não técnico:

     waffle    — 100 quadradinhos. "92 de cada 100 chegaram no prazo" é
                 entendido sem nenhuma explicação prévia; "91,8%" não é.
     comparar  — duas ou três barras grandes lado a lado, com o número por
                 extenso. Para quando a mensagem é uma comparação só.
   ======================================================================== */

(function () {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";

  const fmt = {
    int: (v) => Math.round(v).toLocaleString("pt-BR"),
    dec: (v, c = 1) => v.toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c }),
    pct: (v, c = 1) => fmt.dec(v, c) + "%",
    rs: (v) => "R$ " + Math.round(v).toLocaleString("pt-BR"),
    rsk: (v) => v >= 1e6 ? "R$ " + fmt.dec(v / 1e6, 1) + " mi"
               : v >= 1e3 ? "R$ " + fmt.dec(v / 1e3, 0) + " mil"
               : "R$ " + fmt.int(v),
    mil: (v) => v >= 1e6 ? fmt.dec(v / 1e6, 2) + " mi"
              : v >= 1e3 ? fmt.dec(v / 1e3, 0) + " mil" : fmt.int(v),
    nota: (v) => fmt.dec(v, 2),
  };
  window.fmt = fmt;

  function el(n, a, p) {
    const e = document.createElementNS(NS, n);
    for (const key in a) if (a[key] !== undefined && a[key] !== null) e.setAttribute(key, a[key]);
    if (p) p.appendChild(e);
    return e;
  }

  function texto(pai, x, y, s, a = {}) {
    const t = el("text", Object.assign({
      x, y, "font-size": 12, fill: "var(--muted)", "font-family": "var(--fonte)",
    }, a), pai);
    t.textContent = s;
    return t;
  }

  const PASSOS = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
  function escala(vmax, ticks) {
    if (!(vmax > 0)) return 1;
    const cru = vmax / ticks;
    const mag = Math.pow(10, Math.floor(Math.log10(cru)));
    const norm = cru / mag;
    return (PASSOS.find((c) => c >= norm - 1e-9) || 10) * mag * ticks;
  }

  // ------------------------------------------------------------- tooltip
  let dica = null;
  function ligar(marca, html) {
    if (!dica) {
      dica = document.createElement("div");
      dica.className = "dica";
      document.body.appendChild(dica);
    }
    marca.addEventListener("mouseenter", () => { dica.innerHTML = html; dica.classList.add("on"); });
    marca.addEventListener("mousemove", (e) => {
      const r = dica.getBoundingClientRect();
      let x = e.clientX + 16, y = e.clientY - r.height - 12;
      if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 16;
      if (y < 8) y = e.clientY + 20;
      dica.style.left = x + "px";
      dica.style.top = y + "px";
    });
    marca.addEventListener("mouseleave", () => dica.classList.remove("on"));
  }

  function base(alvo, w, h) {
    alvo.innerHTML = "";
    return el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "font-family": "var(--fonte)" }, alvo);
  }

  function alvoDe(id) {
    const e = document.getElementById(id);
    if (!e) console.warn("grafico sem destino:", id);
    return e;
  }

  // =====================================================================
  // WAFFLE — 100 quadradinhos, cada um vale 1%.
  // =====================================================================
  function waffle(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const cols = 20, lin = 5, lado = 34, gap = 7;
    const W = cols * (lado + gap) - gap;
    const H = lin * (lado + gap) - gap + 56;
    const svg = base(alvo, W, H);

    // Reparte 100 quadrados entre as fatias, garantindo que a soma dê 100
    // mesmo com arredondamento (senão sobra ou falta quadradinho).
    const total = cfg.fatias.reduce((s, f) => s + f.v, 0);
    let restante = 100;
    const quadros = [];
    cfg.fatias.forEach((f, i) => {
      const n = i === cfg.fatias.length - 1 ? restante : Math.round((f.v / total) * 100);
      restante -= n;
      for (let q = 0; q < n; q++) quadros.push(f);
    });

    quadros.forEach((f, i) => {
      const c = i % cols, l = Math.floor(i / cols);
      const r = el("rect", {
        x: c * (lado + gap), y: l * (lado + gap),
        width: lado, height: lado, rx: 6, fill: f.cor,
      }, svg);
      ligar(r, `<b>${f.r}</b><br>${f.detalhe || fmt.pct(f.v / total * 100, 1)}`);
    });

    // legenda, sempre presente — a cor nunca carrega a identidade sozinha
    let x = 0;
    const yl = lin * (lado + gap) + 24;
    cfg.fatias.forEach((f) => {
      el("rect", { x, y: yl - 11, width: 14, height: 14, rx: 4, fill: f.cor }, svg);
      const t = texto(svg, x + 21, yl + 1, `${f.r} — ${f.rotulo || fmt.pct(f.v / total * 100, 1)}`, {
        "font-size": 14, fill: "var(--ink)", "font-weight": 560,
      });
      x += 21 + t.getComputedTextLength() + 34;
    });

    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // COMPARAR — poucas barras grandes, número por extenso dentro.
  // =====================================================================
  function comparar(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const d = cfg.dados;
    const W = 860, alt = 72, gap = 20;
    const H = d.length * (alt + gap) - gap + 10;
    const svg = base(alvo, W, H);
    const rotW = cfg.margemRotulo || 230;
    const pw = W - rotW - 16;
    const vmax = cfg.max !== undefined ? cfg.max : Math.max(...d.map((x) => x.v)) * 1.08;

    d.forEach((x, i) => {
      const y = i * (alt + gap);
      const larg = Math.max(6, (x.v / vmax) * pw);
      const g = el("g", {}, svg);
      el("rect", { x: rotW, y, width: larg, height: alt, rx: 9, fill: x.cor || "var(--s1)" }, g);

      texto(svg, rotW - 16, y + alt / 2 + 2, x.r, {
        "text-anchor": "end", "font-size": 16, fill: "var(--ink)", "font-weight": 600,
      });
      if (x.sub) {
        texto(svg, rotW - 16, y + alt / 2 + 22, x.sub, {
          "text-anchor": "end", "font-size": 12.5, fill: "var(--muted)",
        });
      }

      // O número vai dentro da barra quando cabe; fora, quando não cabe.
      const txt = x.rotulo || fmt.dec(x.v, 1);
      const dentro = larg > 150;
      texto(svg, dentro ? rotW + 20 : rotW + larg + 14, y + alt / 2 + 9,
        txt, {
          "font-size": 26, "font-weight": 700,
          fill: dentro ? "#fff" : "var(--ink)",
        });

      ligar(g, x.dica || `<b>${x.r}</b><br>${txt}`);
    });

    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // BARRAS VERTICAIS
  // =====================================================================
  function barrasV(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const d = cfg.dados;
    const W = 860, H = cfg.altura || 340;
    const m = { t: 30, r: 14, b: cfg.alturaRotulo || 54, l: 52 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const svg = base(alvo, W, H);

    const ticks = cfg.ticks || 4;
    const vmax = cfg.max !== undefined ? cfg.max : escala(Math.max(...d.map((x) => x.v)) * 1.1, ticks);
    const y = (v) => m.t + ph - (v / vmax) * ph;

    for (let i = 0; i <= ticks; i++) {
      const v = (vmax * i) / ticks;
      el("line", { x1: m.l, x2: m.l + pw, y1: y(v), y2: y(v), stroke: "var(--grid)", "stroke-width": 1 }, svg);
      texto(svg, m.l - 10, y(v) + 4, cfg.fmtEixo ? cfg.fmtEixo(v) : fmt.int(v), { "text-anchor": "end" });
    }

    const passo = pw / d.length;
    const lg = Math.min(cfg.largura || 48, passo * 0.68);

    d.forEach((x, i) => {
      const cx = m.l + passo * (i + 0.5);
      const h = Math.max(2, y(0) - y(x.v));
      const cor = x.cor || cfg.cor || "var(--s1)";
      const g = el("g", {}, svg);
      el("rect", { x: cx - lg / 2, y: y(x.v), width: lg, height: h, rx: 4, fill: cor }, g);
      el("rect", { x: cx - lg / 2, y: y(0) - Math.min(5, h), width: lg, height: Math.min(5, h), fill: cor }, g);
      ligar(g, x.dica || `<b>${x.r}</b><br>${cfg.fmtDica ? cfg.fmtDica(x) : fmt.int(x.v)}`);

      String(x.r).split("\n").forEach((ln, kk) => {
        texto(svg, cx, m.t + ph + 20 + kk * 14, ln, { "text-anchor": "middle", "font-size": 12 });
      });

      if (cfg.rotular ? cfg.rotular(x, i) : false) {
        texto(svg, cx, y(x.v) - 10, cfg.fmtRotulo ? cfg.fmtRotulo(x) : fmt.int(x.v), {
          "text-anchor": "middle", "font-size": 14, "font-weight": 680, fill: "var(--ink)",
        });
      }
    });

    el("line", { x1: m.l, x2: m.l + pw, y1: y(0), y2: y(0), stroke: "var(--axis)", "stroke-width": 1 }, svg);
    if (cfg.anotacao) cfg.anotacao(svg, { m, pw, ph, y, passo });
    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // BARRAS HORIZONTAIS
  // =====================================================================
  function barrasH(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const d = cfg.dados;
    const lh = cfg.alturaLinha || 32;
    const W = 860, m = { t: 8, r: 84, b: 28, l: cfg.margemRotulo || 180 };
    const ph = d.length * lh, H = m.t + ph + m.b, pw = W - m.l - m.r;
    const svg = base(alvo, W, H);

    const ticks = cfg.ticks || 4;
    const vmax = cfg.max !== undefined ? cfg.max : escala(Math.max(...d.map((x) => x.v)) * 1.02, ticks);

    for (let i = 0; i <= ticks; i++) {
      const v = (vmax * i) / ticks;
      const x = m.l + (v / vmax) * pw;
      el("line", { x1: x, x2: x, y1: m.t, y2: m.t + ph, stroke: "var(--grid)", "stroke-width": 1 }, svg);
      texto(svg, x, m.t + ph + 18, cfg.fmtEixo ? cfg.fmtEixo(v) : fmt.int(v), { "text-anchor": "middle" });
    }

    d.forEach((x, i) => {
      const cy = m.t + lh * i + lh / 2;
      const h = Math.min(18, lh - 11);
      const larg = Math.max(3, (x.v / vmax) * pw);
      const cor = x.cor || cfg.cor || "var(--s1)";
      const g = el("g", {}, svg);
      el("rect", { x: m.l, y: cy - h / 2, width: larg, height: h, rx: 4, fill: cor }, g);
      el("rect", { x: m.l, y: cy - h / 2, width: Math.min(5, larg), height: h, fill: cor }, g);

      texto(svg, m.l - 12, cy + 5, x.r, {
        "text-anchor": "end", "font-size": 13.5,
        fill: x.enfase ? "var(--ink)" : "var(--ink-2)",
        "font-weight": x.enfase ? 660 : 420,
      });
      texto(svg, m.l + larg + 11, cy + 5, cfg.fmtValor ? cfg.fmtValor(x) : fmt.int(x.v), {
        "font-size": 13.5, fill: "var(--ink)", "font-weight": x.enfase ? 660 : 520,
      });
      ligar(g, x.dica || `<b>${x.r}</b><br>${cfg.fmtValor ? cfg.fmtValor(x) : fmt.int(x.v)}`);
    });

    el("line", { x1: m.l, x2: m.l, y1: m.t, y2: m.t + ph, stroke: "var(--axis)", "stroke-width": 1 }, svg);
    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // EMPILHADA — composição de um todo, numa barra só
  // =====================================================================
  function empilhada(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const W = 860, H = 160, m = { l: 6, r: 6, t: 26 };
    const pw = W - m.l - m.r, alt = 60;
    const svg = base(alvo, W, H);
    const total = cfg.dados.reduce((s, d) => s + d.v, 0);

    let x = m.l;
    cfg.dados.forEach((d) => {
      const larg = (d.v / total) * pw;
      const g = el("g", {}, svg);
      el("rect", { x, y: m.t, width: Math.max(0, larg - 2), height: alt, rx: 4, fill: d.cor }, g);
      ligar(g, `<b>${d.r}</b><br>${fmt.pct(d.v, 1)} do tempo<br>${d.detalhe || ""}`);

      if (larg > 110) {
        texto(svg, x + larg / 2 - 1, m.t + alt / 2 + 2, fmt.pct(d.v, 0), {
          "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: "#fff",
        });
        texto(svg, x + larg / 2 - 1, m.t + alt / 2 + 23, d.r, {
          "text-anchor": "middle", "font-size": 12.5, fill: "rgba(255,255,255,.9)",
        });
        texto(svg, x + larg / 2 - 1, m.t + alt + 24, d.quem, {
          "text-anchor": "middle", "font-size": 12.5, fill: "var(--muted)",
        });
      } else {
        const cx = x + larg / 2;
        el("line", { x1: cx, x2: cx, y1: m.t - 4, y2: m.t - 14, stroke: "var(--axis)", "stroke-width": 1 }, svg);
        texto(svg, cx - 4, m.t - 20, `${d.r}: ${fmt.pct(d.v, 1)}`, {
          "font-size": 12.5, fill: "var(--ink-2)",
        });
      }
      x += larg;
    });

    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // LINHA — série no tempo
  // =====================================================================
  function linha(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const d = cfg.dados;
    const W = 860, H = cfg.altura || 320;
    const m = { t: 32, r: 20, b: 46, l: 54 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const svg = base(alvo, W, H);

    const ticks = cfg.ticks || 4;
    const vmax = cfg.max !== undefined ? cfg.max : escala(Math.max(...d.map((x) => x.v)) * 1.14, ticks);
    const px = (i) => m.l + (i / (d.length - 1)) * pw;
    const py = (v) => m.t + ph - (v / vmax) * ph;

    for (let i = 0; i <= ticks; i++) {
      const v = (vmax * i) / ticks;
      el("line", { x1: m.l, x2: m.l + pw, y1: py(v), y2: py(v), stroke: "var(--grid)", "stroke-width": 1 }, svg);
      texto(svg, m.l - 10, py(v) + 4, cfg.fmtEixo ? cfg.fmtEixo(v) : fmt.int(v), { "text-anchor": "end" });
    }

    // área de apoio sob a linha, bem leve
    const area = d.map((x, i) => `${px(i)},${py(x.v)}`).join(" ");
    el("polygon", {
      points: `${m.l},${py(0)} ${area} ${m.l + pw},${py(0)}`,
      fill: cfg.cor || "var(--s1)", opacity: 0.1,
    }, svg);
    el("polyline", {
      points: area, fill: "none", stroke: cfg.cor || "var(--s1)",
      "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round",
    }, svg);

    d.forEach((x, i) => {
      if (cfg.marcar && cfg.marcar(x, i)) {
        el("circle", { cx: px(i), cy: py(x.v), r: 6.5, fill: "var(--surface)",
                       stroke: cfg.cor || "var(--s1)", "stroke-width": 2.5 }, svg);
        texto(svg, px(i), py(x.v) - 15, cfg.fmtRotulo ? cfg.fmtRotulo(x) : fmt.int(x.v), {
          "text-anchor": "middle", "font-size": 13.5, "font-weight": 680, fill: "var(--ink)",
        });
      }
      const alvoPt = el("circle", { cx: px(i), cy: py(x.v), r: 14, fill: "transparent" }, svg);
      ligar(alvoPt, x.dica || `<b>${x.r}</b><br>${fmt.int(x.v)}`);

      if (cfg.rotularEixo ? cfg.rotularEixo(x, i) : i % 3 === 0) {
        texto(svg, px(i), m.t + ph + 20, x.r, { "text-anchor": "middle", "font-size": 11.5 });
      }
    });

    el("line", { x1: m.l, x2: m.l + pw, y1: py(0), y2: py(0), stroke: "var(--axis)", "stroke-width": 1 }, svg);
    if (cfg.anotacao) cfg.anotacao(svg, { m, pw, ph, px, py });
    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // MAPA — o contorno do Brasil emerge dos próprios pedidos.
  //
  // Não há arquivo de geometria: cada ponto é uma célula da grade onde houve
  // compra. Isso mantém o painel autossuficiente e é mais honesto — mostra
  // onde a Olist opera, não o país inteiro.
  // =====================================================================
  function projetar(lim, larg, alt) {
    // Equirretangular com a longitude corrigida pelo cosseno da latitude
    // média, senão o Brasil aparece achatado na horizontal.
    const latM = (lim.lat_min + lim.lat_max) / 2;
    const k = Math.cos((latM * Math.PI) / 180);
    const dLng = (lim.lng_max - lim.lng_min) * k;
    const dLat = lim.lat_max - lim.lat_min;
    const esc = Math.min(larg / dLng, alt / dLat);
    const ox = (larg - dLng * esc) / 2;
    const oy = (alt - dLat * esc) / 2;
    return {
      x: (lng) => ox + (lng - lim.lng_min) * k * esc,
      y: (lat) => oy + (lim.lat_max - lat) * esc,   // latitude cresce para cima
      esc,
    };
  }

  function painelMapa(svg, pontos, lim, cfg, dx, dy, larg, alt) {
    const p = projetar(lim, larg, alt);
    const g = el("g", { transform: `translate(${dx},${dy})` }, svg);

    if (cfg.titulo) {
      texto(g, larg / 2, -14, cfg.titulo, {
        "text-anchor": "middle", "font-size": 15, "font-weight": 660, fill: "var(--ink)",
      });
    }

    // Silhueta de referência. Sem ela, um mapa com poucos pontos (os
    // vendedores, concentrados em SP) fica boiando no vazio e o leitor não
    // consegue situar onde aquilo fica no país.
    if (cfg.fundo) {
      cfg.fundo.forEach((d) => {
        el("circle", {
          cx: p.x(d.lng), cy: p.y(d.lat), r: 1.6,
          fill: "var(--grid)",
        }, g);
      });
    }

    const vmax = Math.max(...pontos.map((d) => d.n));
    pontos.forEach((d) => {
      // raio pela raiz: a ÁREA do círculo fica proporcional ao volume, que é
      // como o olho compara. Raio proporcional exageraria os grandes.
      const r = cfg.raioFixo || Math.max(1.6, Math.sqrt(d.n / vmax) * (cfg.raioMax || 15));
      const c = el("circle", {
        cx: p.x(d.lng), cy: p.y(d.lat), r,
        fill: cfg.cor ? cfg.cor(d) : "var(--s1)",
        opacity: cfg.opacidade || 0.75,
      }, g);
      if (cfg.dica) ligar(c, cfg.dica(d));
    });

    if (cfg.ufs) {
      cfg.ufs.forEach((u) => {
        texto(g, p.x(u.lng), p.y(u.lat) + 4, u.customer_state, {
          "text-anchor": "middle", "font-size": 11.5, "font-weight": 700,
          fill: "var(--ink)", stroke: "var(--surface)", "stroke-width": 3,
          "paint-order": "stroke",
        });
      });
    }
    return g;
  }

  /* Dois mapas lado a lado: de onde sai, para onde vai. */
  function mapaDuplo(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const W = 880, H = 500, gap = 24;
    const larg = (W - gap) / 2, alt = H - 46;
    const svg = base(alvo, W, H);

    painelMapa(svg, cfg.esquerda.pontos, cfg.limites, cfg.esquerda, 0, 34, larg, alt);
    painelMapa(svg, cfg.direita.pontos, cfg.limites, cfg.direita, larg + gap, 34, larg, alt);

    el("line", {
      x1: larg + gap / 2, x2: larg + gap / 2, y1: 24, y2: H - 6,
      stroke: "var(--grid)", "stroke-width": 1,
    }, svg);

    tabela(alvo, cfg.tabela);
  }

  /* Um mapa só, pintado por uma escala de intensidade. */
  function mapaCalor(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const W = 700, H = 600;
    const svg = base(alvo, W, H);
    painelMapa(svg, cfg.pontos, cfg.limites, cfg, 0, 10, W, H - 76);

    // Legenda de escala: sem ela, uma cor sequencial não significa nada.
    const lx = 40, ly = H - 44, lw = 300, lh = 14;
    cfg.escala.forEach((passo, i) => {
      const n = cfg.escala.length;
      el("rect", {
        x: lx + (lw / n) * i, y: ly, width: lw / n, height: lh,
        fill: passo.cor,
      }, svg);
    });
    texto(svg, lx, ly - 7, cfg.rotuloEscala || "", { "font-size": 12, fill: "var(--ink-2)" });
    cfg.escala.forEach((passo, i) => {
      const n = cfg.escala.length;
      texto(svg, lx + (lw / n) * (i + 0.5), ly + lh + 15, passo.rotulo, {
        "text-anchor": "middle", "font-size": 11,
      });
    });

    tabela(alvo, cfg.tabela);
  }

  // =====================================================================
  // FUNIL — de 100 pedidos que entram, quantos chegam bem ao fim.
  // Barras alinhadas à esquerda (e não trapézios centralizados) porque o
  // público precisa comparar comprimentos, e comprimento a partir de uma
  // base comum é a comparação mais fácil que existe.
  // =====================================================================
  function funil(id, cfg) {
    const alvo = alvoDe(id); if (!alvo) return;
    const d = cfg.dados;
    const W = 880, lh = 78;
    const H = d.length * lh + 16;
    const m = { l: 268, r: 150 };
    const pw = W - m.l - m.r;
    const svg = base(alvo, W, H);

    d.forEach((x, i) => {
      const y = i * lh + 10;
      const larg = (x.pct / 100) * pw;
      const alt = 46;
      const g = el("g", {}, svg);

      // Trilha no tamanho do 100%. Como as etapas vão de 100% a 72%, as barras
      // sozinhas quase não encolhem e a forma de funil não aparece. Contra a
      // trilha, o pedaço que falta fica visível sem distorcer a escala.
      el("rect", {
        x: m.l, y, width: pw, height: alt, rx: 7,
        fill: "none", stroke: "var(--grid)", "stroke-width": 1.5,
      }, g);

      el("rect", { x: m.l, y, width: larg, height: alt, rx: 7, fill: x.cor }, g);

      texto(svg, m.l - 18, y + 22, x.etapa, {
        "text-anchor": "end", "font-size": 14.5, "font-weight": 620, fill: "var(--ink)",
      });
      texto(svg, m.l - 18, y + 40, x.descricao, {
        "text-anchor": "end", "font-size": 11.5, fill: "var(--muted)",
      });

      const dentro = larg > 190;
      texto(svg, dentro ? m.l + 16 : m.l + larg + 12, y + 30, fmt.int(x.pedidos), {
        "font-size": 20, "font-weight": 700, fill: dentro ? "#fff" : "var(--ink)",
      });
      texto(svg, m.l + pw + 12, y + 30, fmt.pct(x.pct, 1), {
        "font-size": 15, fill: "var(--ink-2)", "font-weight": 600,
      });

      ligar(g, `<b>${x.etapa}</b><br>${fmt.int(x.pedidos)} pedidos`
             + `<br>${fmt.pct(x.pct, 1)} do total`
             + (x.perda ? `<br>perdidos nesta etapa: ${fmt.int(x.perda)}` : ""));

      // A perda entre uma etapa e a seguinte, no vão entre as barras.
      if (i < d.length - 1 && d[i + 1].perda) {
        const prox = d[i + 1];
        const yv = y + alt + 15;
        const grave = prox.perda_pct >= 5;
        texto(svg, m.l + 16, yv, `↓ ${fmt.int(prox.perda)} pedidos ficam pelo caminho aqui`, {
          "font-size": 12.5, "font-weight": grave ? 650 : 440,
          fill: grave ? "var(--critico)" : "var(--muted)",
        });
      }
    });

    tabela(alvo, cfg.tabela);
  }

  // ------------------------------------------------- tabela equivalente
  function tabela(alvo, cfg) {
    if (!cfg) return;
    const d = document.createElement("details");
    d.style.marginTop = "12px";
    const s = document.createElement("summary");
    s.textContent = "Ver os números em tabela";
    s.style.cssText = "font-size:.86rem;color:var(--muted);cursor:pointer;padding:4px 0";
    d.appendChild(s);
    const env = document.createElement("div");
    env.className = "rolagem";
    const t = document.createElement("table");
    t.innerHTML = "<thead><tr>"
      + cfg.colunas.map((c, i) => `<th${i ? ' class="num"' : ""}>${c}</th>`).join("")
      + "</tr></thead><tbody>"
      + cfg.linhas.map((l) => "<tr>" + l.map((v, i) => `<td${i ? ' class="num"' : ""}>${v}</td>`).join("") + "</tr>").join("")
      + "</tbody>";
    env.appendChild(t);
    d.appendChild(env);
    alvo.appendChild(d);
  }

  window.G = { waffle, comparar, barrasV, barrasH, empilhada, linha,
               mapaDuplo, mapaCalor, funil, el, texto };
})();
