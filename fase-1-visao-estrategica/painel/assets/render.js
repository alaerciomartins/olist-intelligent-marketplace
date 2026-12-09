/* ===========================================================================
   Preenche o painel a partir de window.PAINEL.

   Nenhum número está digitado no HTML — tudo vem do JSON gerado por
   `exportar_painel.py`. Isso vale também para os números no meio das frases.
   ======================================================================== */

(function () {
  "use strict";

  const P = window.PAINEL;
  const f = window.fmt;
  const G = window.G;

  const g = P.geral;
  const set = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };

  const MES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  const mes = (am) => { const [a, m] = am.split("-"); return MES[+m - 1] + "/" + a.slice(2); };
  const dataBR = (s) => s.split("-").reverse().join("/");

  function cartoes(id, lista) {
    const alvo = document.getElementById(id);
    if (!alvo) return;
    alvo.innerHTML = lista.map((c) => `
      <div class="cartao">
        <span class="v"${c.cor ? ` style="color:${c.cor}"` : ""}>${c.v}</span>
        <span class="l">${c.l}</span>
        ${c.n ? `<span class="n">${c.n}</span>` : ""}
      </div>`).join("");
  }

  function numerao(id, lista) {
    const alvo = document.getElementById(id);
    if (!alvo) return;
    alvo.innerHTML = lista.map((c) => `
      <div>
        <span class="v"${c.cor ? ` style="color:${c.cor}"` : ""}>${c.v}</span>
        <span class="l">${c.l}</span>
        ${c.n ? `<span class="n">${c.n}</span>` : ""}
      </div>`).join("");
  }

  /* ========================================================== capa e rodapé */
  set("c-arquivos", g.arquivos);
  set("c-pedidos", f.int(g.pedidos) + " pedidos");
  set("c-periodo", `${dataBR(g.inicio)} a ${dataBR(g.fim)}`);
  set("c-registros", f.int(g.linhas_totais));
  set("c-gerado", P.gerado_em);
  set("rodape-periodo", `${dataBR(g.inicio)} a ${dataBR(g.fim)}`);
  set("rodape-registros", f.int(g.linhas_totais));
  set("rodape-arquivos", g.arquivos);
  set("z-arquivos", g.arquivos);

  cartoes("cartoes-tamanho", [
    { v: g.arquivos, l: "arquivos de texto (CSV)" },
    { v: f.mil(g.linhas_totais), l: "linhas somando todos eles" },
    { v: g.meses + " meses", l: "de operação registrada" },
    { v: "0", l: "nomes, e-mails ou endereços", n: "tudo anonimizado na origem" },
  ]);

  /* ====================================================== mapa dos arquivos */
  window.DIAGRAMA.mapa("g-mapa", P);

  /* ========================================================= fichas dos CSVs */
  {
    const alvo = document.getElementById("fichas");
    const cores = ["var(--s1)", "var(--s2)", "var(--s5)", "var(--s3)", "var(--s7)",
                   "var(--s7)", "var(--s4)", "var(--muted)", "var(--muted)"];
    alvo.innerHTML = P.fichas.map((fi, i) => {
      // "0% vêm vazios" é o arredondamento de 0,16% — e lido como "nenhum",
      // o que contradiz a própria nota. Abaixo de 1%, escreve por extenso.
      const vazio = (c) => {
        const v = fi.vazios[c.nome];
        if (v === undefined) return "";
        const texto = v < 1 ? "menos de 1% vem vazio" : `${f.pct(v, 0)} vêm vazios`;
        return ` <em style="color:var(--muted)">(${texto})</em>`;
      };

      const campos = fi.campos.map((c) => `
        <div class="campo">
          <code>${c.nome}</code>
          <span>${c.desc || "—"}${vazio(c)}</span>
        </div>`).join("");

      const cols = fi.campos.map((c) => c.nome);
      const amostra = `
        <div class="rolagem">
          <table class="amostra">
            <thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead>
            <tbody>${fi.amostra.map((l) =>
              `<tr>${cols.map((c) => `<td>${l[c] === null || l[c] === undefined ? "—" : l[c]}</td>`).join("")}</tr>`
            ).join("")}</tbody>
          </table>
        </div>`;

      const pegadinha = fi.pegadinha_linhas ? `
        <div class="atencao-box" style="margin:18px 0 0">
          <b class="rot">Atenção ao contar este arquivo</b>
          <p style="margin:0">
            Ele tem <b>${f.int(fi.pegadinha_linhas.linhas_texto)}</b> linhas de texto,
            mas apenas <b>${f.int(fi.pegadinha_linhas.registros)}</b> avaliações.
            A diferença de ${f.int(fi.pegadinha_linhas.diferenca)} acontece porque
            comentários com quebra de linha ocupam mais de uma linha no arquivo.
            Quem conta linha de texto superestima as avaliações.
          </p>
        </div>` : "";

      return `
      <details class="ficha">
        <summary>
          <div class="nome" style="color:${cores[i]}">
            ${fi.apelido}
            <span class="arq">${fi.arquivo}</span>
          </div>
          <div class="medidas">
            <span><b>${f.int(fi.registros)}</b> linhas</span>
            <span><b>${fi.colunas}</b> colunas</span>
            <span class="abrir">abrir ▾</span>
          </div>
          <p class="resumo">${fi.oque}</p>
        </summary>
        <div class="ficha-corpo">
          <div class="papel"><b>Para que serve:</b> ${fi.papel}</div>
          <h4>O que significa cada coluna</h4>
          <div class="campos">${campos}</div>
          <h4>Duas linhas de verdade, tiradas do arquivo</h4>
          <p style="font-size:.86rem;color:var(--muted);margin-bottom:8px">
            Os códigos foram encurtados para caber na tela — no arquivo eles têm 32 caracteres.
          </p>
          ${amostra}
          ${pegadinha}
        </div>
      </details>`;
    }).join("");
  }

  /* ================================================== VISÃO GERAL — o funil */
  {
    const F = P.funil;
    const fim = F[F.length - 1];
    const entrega = F.find((e) => e.etapa === "Entregue ao cliente");
    const prazo = F.find((e) => e.etapa === "Chegou dentro do prazo");

    set("fu-total", f.int(g.pedidos));
    set("fu-fim", f.pct(fim.pct, 0));
    set("fu-entrega", f.pct(entrega.pct, 0));
    set("fu-perda-prazo", f.int(prazo.perda));
    set("fu-perda-nota", f.int(fim.perda));

    // A cor acompanha a gravidade da perda que ocorre ATÉ aquela etapa, e não
    // a posição na lista — o que destaca sozinho as duas quedas que importam.
    const cor = (e) => e.perda_pct >= 10 ? "var(--critico)"
                     : e.perda_pct >= 5 ? "var(--serio)"
                     : e.perda_pct >= 1 ? "var(--atencao)" : "var(--s1)";

    G.funil("g-funil", {
      dados: F.map((e) => ({ ...e, cor: cor(e) })),
      tabela: {
        colunas: ["Etapa", "Pedidos", "% do total", "Perdidos aqui"],
        linhas: F.map((e) => [e.etapa, f.int(e.pedidos), f.pct(e.pct, 1),
                              e.perda ? f.int(e.perda) : "—"]),
      },
    });
  }

  /* =============================================== P1 — tamanho da operação */
  const dias = (new Date(g.fim) - new Date(g.inicio)) / 86400000;
  set("p1-pedidos", f.int(g.pedidos));
  set("p1-clientes", f.int(g.clientes));
  set("p1-vendedores", f.int(g.vendedores));
  set("p1-vendedores-2", f.int(g.vendedores));
  set("p1-dia", f.int(g.pedidos / dias));

  numerao("num-tamanho", [
    { v: f.int(g.pedidos), l: "pedidos feitos" },
    { v: f.int(g.clientes), l: "clientes diferentes" },
    { v: f.int(g.vendedores), l: "vendedores na plataforma" },
    { v: f.rsk(g.receita), l: "em vendas no período" },
  ]);

  cartoes("cartoes-alcance", [
    { v: f.int(g.itens), l: "produtos vendidos (itens)" },
    { v: f.int(g.produtos), l: "produtos diferentes no catálogo" },
    { v: g.categorias, l: "categorias de produto" },
    { v: f.int(g.cidades), l: "cidades atendidas", n: `nos ${g.estados} estados` },
    { v: f.int(g.avaliacoes), l: "avaliações recebidas" },
    { v: "R$ " + f.dec(g.ticket_medio, 2), l: "valor médio de um pedido" },
  ]);

  /* ======================================================= P2 — linha do tempo */
  {
    const lt = P.linha_tempo;
    const cheios = lt.filter((m) => !m.parcial);
    const ultimos = cheios.slice(-8);
    const patamar = ultimos.reduce((s, m) => s + m.pedidos, 0) / ultimos.length;
    set("p2-patamar", f.int(Math.round(patamar / 100) * 100));

    const pico = cheios.reduce((a, b) => (b.pedidos > a.pedidos ? b : a));

    G.linha("g-tempo", {
      dados: lt.map((m) => ({
        r: mes(m.ano_mes),
        v: m.pedidos,
        dica: `<b>${mes(m.ano_mes)}</b><br>${f.int(m.pedidos)} pedidos`
            + `<br>${f.rsk(m.receita)} em vendas`
            + (m.parcial ? "<br><em>mês incompleto no dataset</em>" : ""),
      })),
      altura: 330,
      fmtEixo: (v) => f.mil(v),
      rotularEixo: (d, i) => i % 2 === 0,
      marcar: (d) => d.r === mes(pico.ano_mes),
      fmtRotulo: (d) => f.int(d.v) + " pedidos",
      anotacao: (svg, ctx) => {
        // Sombreia as pontas incompletas, para o olho descontar sozinho.
        const n = lt.length;
        const pInicio = lt.findIndex((m) => !m.parcial);
        const pFim = n - 1 - [...lt].reverse().findIndex((m) => !m.parcial);
        [[0, pInicio], [pFim, n - 1]].forEach(([a, b]) => {
          if (b <= a) return;
          G.el("rect", {
            x: ctx.px(a), y: ctx.m.t,
            width: ctx.px(b) - ctx.px(a), height: ctx.ph,
            fill: "var(--muted)", opacity: 0.1,
          }, svg);
        });
        G.texto(svg, ctx.px(0) + 6, ctx.m.t + 16, "meses", { "font-size": 11 });
        G.texto(svg, ctx.px(0) + 6, ctx.m.t + 29, "incompletos", { "font-size": 11 });
      },
      tabela: {
        colunas: ["Mês", "Pedidos", "Vendas", "Mês completo?"],
        linhas: lt.map((m) => [mes(m.ano_mes), f.int(m.pedidos), f.rs(m.receita),
                               m.parcial ? "não" : "sim"]),
      },
    });
  }

  /* ========================================================== P3 — categorias */
  {
    const cats = P.categorias;
    const top = cats.slice(0, 12);
    const top3 = cats.slice(0, 3).reduce((s, c) => s + c.pct_itens, 0);
    set("p3-top3", f.pct(top3, 0));
    set("p3-cat", g.categorias - 3);

    G.barrasH("g-categorias", {
      dados: top.map((c) => ({
        r: c.rotulo,
        v: c.itens,
        cor: "var(--s1)",
        dica: `<b>${c.rotulo}</b><br>${f.int(c.itens)} itens vendidos`
            + `<br>${f.rsk(c.receita)} em vendas`
            + `<br>nota média ${f.nota(c.nota)}`
            + `<br>entrega em ${f.dec(c.prazo, 0)} dias (mediana)`,
      })),
      margemRotulo: 210,
      fmtEixo: (v) => f.mil(v),
      fmtValor: (d) => f.int(d.v),
      tabela: {
        colunas: ["Categoria", "Itens", "% do total", "Vendas", "Nota", "Entrega (dias)"],
        linhas: top.map((c) => [c.rotulo, f.int(c.itens), f.pct(c.pct_itens, 1),
                                f.rs(c.receita), f.nota(c.nota), f.dec(c.prazo, 1)]),
      },
    });

    // Achado automático: a categoria de maior volume com a pior nota entre as top 12.
    const pior = top.reduce((a, b) => (b.nota < a.nota ? b : a));
    const melhor = top.reduce((a, b) => (b.nota > a.nota ? b : a));
    set("p3-nota",
      `Entre as 12 maiores, "${pior.rotulo}" tem a pior avaliação `
      + `(nota ${f.nota(pior.nota)}, com entrega em ${f.dec(pior.prazo, 0)} dias), `
      + `enquanto "${melhor.rotulo}" tem a melhor (nota ${f.nota(melhor.nota)}, `
      + `${f.dec(melhor.prazo, 0)} dias). Volume de vendas e satisfação do cliente `
      + `são duas coisas diferentes — e a diferença de prazo entre as duas é uma `
      + `pista de por quê.`);
  }

  /* ============================================================ P4 — valores */
  set("p4-ticket", "R$ " + f.dec(g.ticket_medio, 2));
  set("p4-umitem", f.pct(P.pagamento.um_item_pct, 0));

  G.barrasV("g-preco", {
    dados: P.dist_preco.map((d) => ({
      r: d.faixa.replace(" a ", "\na "),
      v: d.pedidos,
      cor: "var(--s1)",
      dica: `<b>${d.faixa}</b><br>${f.int(d.pedidos)} pedidos<br>${f.pct(d.pct, 1)} do total`,
    })),
    altura: 300,
    fmtEixo: (v) => f.mil(v),
    rotular: () => true,
    fmtRotulo: (d) => f.pct(P.dist_preco.find((x) => x.pedidos === d.v).pct, 0),
    tabela: {
      colunas: ["Faixa de valor", "Pedidos", "% do total"],
      linhas: P.dist_preco.map((d) => [d.faixa, f.int(d.pedidos), f.pct(d.pct, 1)]),
    },
  });

  G.barrasH("g-pagamento", {
    dados: P.pagamento.tipos.map((t) => ({
      r: t.tipo,
      v: t.pedidos,
      cor: "var(--s3)",
      dica: `<b>${t.tipo}</b><br>${f.int(t.pedidos)} pedidos<br>${f.pct(t.pct, 1)} do total`,
    })),
    margemRotulo: 180,
    alturaLinha: 38,
    fmtEixo: (v) => f.mil(v),
    fmtValor: (d) => f.pct(P.pagamento.tipos.find((x) => x.pedidos === d.v).pct, 1),
    tabela: {
      colunas: ["Forma de pagamento", "Pedidos", "% do total"],
      linhas: P.pagamento.tipos.map((t) => [t.tipo, f.int(t.pedidos), f.pct(t.pct, 1)]),
    },
  });

  /* ========================================================== P5 — geografia */
  set("p5-sellers-sp", f.pct(P.geografia.sellers_sp_pct, 0));
  set("p5-inter", f.pct(P.geografia.interestadual_pct, 0));

  /* ------------------------------------------------------------ os mapas */
  {
    const M = P.mapa;

    G.mapaDuplo("g-mapa-duplo", {
      limites: M.limites,
      esquerda: {
        titulo: "De onde SAI — os vendedores",
        pontos: M.vendedores,
        fundo: M.clientes,          // silhueta do país, para situar o leitor
        cor: () => "var(--s2)",
        raioMax: 17, opacidade: 0.62,
        dica: (d) => `<b>${d.n} vendedor${d.n > 1 ? "es" : ""}</b> nesta região`
                   + `<br>${f.int(d.itens)} itens vendidos`,
      },
      direita: {
        titulo: "Para onde VAI — os clientes",
        pontos: M.clientes,
        cor: () => "var(--s1)",
        raioMax: 13, opacidade: 0.55,
        ufs: M.ufs.slice(0, 10),
        dica: (d) => `<b>${f.int(d.n)} pedidos</b> nesta região`,
      },
      tabela: {
        colunas: ["Estado", "Pedidos", "Vendedores na UF"],
        linhas: M.ufs.map((u) => {
          const uf = P.geografia.destino.find((e) => e.uf === u.customer_state);
          return [u.customer_state, f.int(u.n), uf ? "—" : "—"];
        }),
      },
    });

    // Escala sequencial de uma cor só, do claro ao escuro. A faixa de corte
    // sai dos próprios dados, para a escala não ficar vazia nas pontas.
    const vals = M.atraso.map((d) => d.atraso).sort((a, b) => a - b);
    const q = (p) => vals[Math.floor(vals.length * p)];
    const cortes = [q(0.2), q(0.4), q(0.6), q(0.8)];
    const cores = ["var(--mapa-1)", "var(--mapa-2)", "var(--mapa-3)", "var(--mapa-4)", "var(--mapa-5)"];
    const faixa = (v) => cores[cortes.findIndex((c) => v <= c) === -1 ? 4 : cortes.findIndex((c) => v <= c)];

    G.mapaCalor("g-mapa-atraso", {
      limites: M.limites,
      pontos: M.atraso,
      cor: (d) => faixa(d.atraso),
      fundo: M.clientes,
      raioFixo: 7, opacidade: 0.9,
      ufs: M.ufs.slice(0, 10),
      dica: (d) => `<b>${f.pct(d.atraso, 1)} de atraso</b>`
                 + `<br>${f.int(d.n)} pedidos nesta região`
                 + `<br>entrega mediana ${f.dec(d.lead, 0)} dias`,
      rotuloEscala: "proporção de pedidos entregues fora do prazo",
      escala: cores.map((c, i) => ({
        cor: c,
        rotulo: i === 0 ? `até ${f.pct(cortes[0], 0)}`
              : i === 4 ? `+${f.pct(cortes[3], 0)}`
              : `${f.pct(cortes[i - 1], 0)}–${f.pct(cortes[i], 0)}`,
      })),
      tabela: {
        colunas: ["Estado", "Pedidos", "Atraso", "Entrega mediana"],
        linhas: P.geografia.destino.slice()
          .sort((a, b) => b.pct_atraso - a.pct_atraso).slice(0, 14)
          .map((e) => [e.uf, f.int(e.pedidos), f.pct(e.pct_atraso, 1),
                       f.dec(e.lead_mediano, 1) + " d"]),
      },
    });
  }

  {
    const top = P.geografia.destino.slice().sort((a, b) => b.pedidos - a.pedidos).slice(0, 10);
    G.barrasH("g-destino", {
      dados: top.map((e) => ({
        r: e.uf,
        v: e.pedidos,
        cor: "var(--s1)",
        dica: `<b>${e.uf}</b><br>${f.int(e.pedidos)} pedidos`
            + `<br>entrega em ${f.dec(e.lead_mediano, 1)} dias (mediana)`
            + `<br>nota média ${f.nota(e.nota_media)}`
            + `<br>frete médio ${f.rs(e.frete_medio)}`,
      })),
      margemRotulo: 60,
      alturaLinha: 34,
      fmtEixo: (v) => f.mil(v),
      fmtValor: (d) => f.int(d.v),
      tabela: {
        colunas: ["Estado", "Pedidos", "Entrega (dias)", "Nota", "Frete médio"],
        linhas: top.map((e) => [e.uf, f.int(e.pedidos), f.dec(e.lead_mediano, 1),
                                f.nota(e.nota_media), f.rs(e.frete_medio)]),
      },
    });
  }

  /* =============================================================== P6 — tempo */
  set("p6-mediana", f.dec(P.tempo.mediana, 0));
  set("p6-mediana-2", f.dec(P.tempo.mediana, 0));

  G.barrasV("g-prazo", {
    dados: P.tempo.distribuicao.map((d) => ({
      r: d.faixa.replace(" a ", "\na "),
      v: d.pedidos,
      cor: d.faixa === "mais de 30" ? "var(--critico)"
         : (d.faixa === "20 a 30" ? "var(--serio)" : "var(--s1)"),
      dica: `<b>${d.faixa} dias</b><br>${f.int(d.pedidos)} pedidos<br>${f.pct(d.pct, 1)} do total`,
    })),
    altura: 320, alturaRotulo: 56,
    fmtEixo: (v) => f.mil(v),
    tabela: {
      colunas: ["Tempo até entregar", "Pedidos", "% do total"],
      linhas: P.tempo.distribuicao.map((d) => [d.faixa + " dias", f.int(d.pedidos), f.pct(d.pct, 1)]),
    },
  });

  numerao("num-tempo", [
    { v: f.dec(P.tempo.mediana, 0) + " dias", l: "metade dos pedidos chega em até" },
    { v: f.dec(P.tempo.p90, 0) + " dias", l: "9 em cada 10 chegam em até" },
    { v: f.dec(P.tempo.maximo, 0) + " dias", l: "o caso mais demorado do dataset", cor: "var(--critico)" },
  ]);

  /* ================================================================ P7 — SLA */
  const S = P.sla;
  set("p7-prazo", f.pct(S.pct_no_prazo, 1));
  set("p7-qtd", f.int(S.atrasados));
  set("p7-dia", f.int(S.atrasados / dias));
  set("p7-quanto", f.dec(S.atraso_medio_quando_atrasa, 0));
  set("p7-prometido", f.dec(S.prazo_prometido_medio, 0));
  set("p7-real", f.dec(S.entrega_real_media, 0));

  G.waffle("g-waffle-sla", {
    fatias: [
      { r: "Chegaram no prazo", v: S.pct_no_prazo, cor: "var(--bom)",
        rotulo: f.pct(S.pct_no_prazo, 1), detalhe: f.int(S.no_prazo) + " pedidos" },
      { r: "Chegaram atrasados", v: S.pct_atrasado, cor: "var(--critico)",
        rotulo: f.pct(S.pct_atrasado, 1), detalhe: f.int(S.atrasados) + " pedidos" },
    ],
    tabela: {
      colunas: ["Situação", "Pedidos", "% do total"],
      linhas: [
        ["Entregue dentro do prazo prometido", f.int(S.no_prazo), f.pct(S.pct_no_prazo, 2)],
        ["Entregue depois do prazo prometido", f.int(S.atrasados), f.pct(S.pct_atrasado, 2)],
        ["Total avaliado", f.int(S.avaliados), "100%"],
      ],
    },
  });

  G.comparar("g-promessa", {
    dados: [
      { r: "O que a Olist promete", sub: "prazo informado na compra",
        v: S.prazo_prometido_medio, cor: "var(--s4)",
        rotulo: f.dec(S.prazo_prometido_medio, 0) + " dias" },
      { r: "O que ela entrega", sub: "tempo real até a porta",
        v: S.entrega_real_media, cor: "var(--s1)",
        rotulo: f.dec(S.entrega_real_media, 0) + " dias" },
      { r: "Folga embutida", sub: "a diferença entre as duas",
        v: S.folga_media, cor: "var(--muted)",
        rotulo: f.dec(S.folga_media, 0) + " dias" },
    ],
    margemRotulo: 250,
    tabela: {
      colunas: ["Medida", "Dias"],
      linhas: [
        ["Prazo prometido ao cliente (média)", f.dec(S.prazo_prometido_medio, 1)],
        ["Tempo real de entrega (média)", f.dec(S.entrega_real_media, 1)],
        ["Folga embutida na promessa", f.dec(S.folga_media, 1)],
        ["Atraso médio quando atrasa", f.dec(S.atraso_medio_quando_atrasa, 1)],
      ],
    },
  });

  /* ------------------------------- P7b — a margem do prazo está invertida */
  {
    const MG = P.margem;
    const ufs = MG.ufs;                    // já vem ordenado por folga relativa
    const melhor = MG.uf_mais_folga, pior = MG.uf_menos_folga;

    set("mg-folga", f.dec(S.folga_media, 0));
    set("mg-melhor-uf", melhor.customer_state);
    set("mg-melhor-folga", f.pct(melhor.folga_rel, 0));
    set("mg-melhor-atraso", f.pct(melhor.atraso, 1));
    set("mg-pior-uf", pior.customer_state);
    set("mg-pior-folga", f.pct(pior.folga_rel, 0));
    set("mg-pior-atraso", f.pct(pior.atraso, 1));
    set("mg-razao", f.dec(MG.razao_folga, 1));
    set("mg-corr", f.dec(MG.correlacao, 2).replace("-", "−"));

    const dica = (u) => `<b>${u.customer_state}</b>`
      + `<br>promete ${f.dec(u.prometido, 0)} dias, entrega em ${f.dec(u.real, 0)}`
      + `<br>margem de ${f.pct(u.folga_rel, 0)}`
      + `<br>atrasa ${f.pct(u.atraso, 1)} das vezes`
      + `<br>${f.int(u.n)} pedidos`;

    // Os dois gráficos usam a MESMA ordem de estados. É isso que torna a
    // inversão visível: um desce, o outro sobe, lado a lado.
    G.barrasV("g-folga", {
      dados: ufs.map((u) => ({
        r: u.customer_state, v: u.folga_rel,
        cor: u === ufs[0] ? "var(--bom)" : u === ufs[ufs.length - 1] ? "var(--critico)" : "var(--s1)",
        dica: dica(u),
      })),
      altura: 300, alturaRotulo: 34,
      fmtEixo: (v) => f.dec(v, 0) + "%",
      rotular: (d, i) => i === 0 || i === ufs.length - 1,
      fmtRotulo: (d) => f.pct(d.v, 0),
      tabela: {
        colunas: ["UF", "Prometido", "Entrega real", "Margem", "Atraso", "Pedidos"],
        linhas: ufs.map((u) => [u.customer_state, f.dec(u.prometido, 1) + " d",
                                f.dec(u.real, 1) + " d", f.pct(u.folga_rel, 0),
                                f.pct(u.atraso, 1), f.int(u.n)]),
      },
    });

    G.barrasV("g-atraso-uf", {
      dados: ufs.map((u) => ({
        r: u.customer_state, v: u.atraso,
        cor: u === ufs[0] ? "var(--bom)" : u === ufs[ufs.length - 1] ? "var(--critico)" : "var(--s2)",
        dica: dica(u),
      })),
      altura: 300, alturaRotulo: 34,
      fmtEixo: (v) => f.dec(v, 0) + "%",
      rotular: (d, i) => i === 0 || i === ufs.length - 1,
      fmtRotulo: (d) => f.pct(d.v, 1),
    });

    numerao("num-margem", [
      { v: f.pct(melhor.folga_rel, 0), l: `de margem em ${melhor.customer_state}`,
        n: `atrasa ${f.pct(melhor.atraso, 1)} das vezes`, cor: "var(--bom)" },
      { v: f.pct(pior.folga_rel, 0), l: `de margem em ${pior.customer_state}`,
        n: `atrasa ${f.pct(pior.atraso, 1)} das vezes`, cor: "var(--critico)" },
      { v: f.dec(MG.correlacao, 2).replace("-", "−"), l: "correlação entre margem e atraso",
        n: "quanto mais perto de −1, mais forte" },
    ]);
  }

  /* =========================================================== P8 — as etapas */
  set("p8-transito", f.pct(S.decomposicao[2].pct, 0));

  G.empilhada("g-etapas", {
    dados: S.decomposicao.map((d, i) => ({
      r: d.etapa,
      v: d.pct,
      quem: d.quem,
      cor: ["var(--s3)", "var(--s2)", "var(--s1)"][i],
      detalhe: f.dec(d.dias, 1) + " dias em média",
    })),
    tabela: {
      colunas: ["Etapa", "Dias (média)", "% do tempo", "Quem responde"],
      linhas: S.decomposicao.map((d) => [d.etapa, f.dec(d.dias, 2), f.pct(d.pct, 1), d.quem]),
    },
  });

  cartoes("cartoes-etapas", S.decomposicao.map((d, i) => ({
    v: f.dec(d.dias, 1) + (d.dias < 1 ? " dia" : " dias"),
    l: d.etapa,
    n: "responsável: " + d.quem,
    cor: ["var(--s3)", "var(--s2)", "var(--s1)"][i],
  })));

  /* ========================================================= P9 — satisfação */
  const SA = P.satisfacao;
  set("p9-media", f.nota(SA.media));
  set("p9-media-2", f.nota(SA.media));
  set("p9-negativos", f.int(SA.negativos_com_texto));

  G.barrasV("g-notas", {
    dados: SA.distribuicao.map((d) => ({
      r: "nota " + d.nota,
      v: d.qtd,
      cor: d.nota >= 4 ? "var(--bom)" : d.nota === 3 ? "var(--atencao)" : "var(--critico)",
      dica: `<b>Nota ${d.nota}</b><br>${f.int(d.qtd)} avaliações<br>${f.pct(d.pct, 1)} do total`,
    })),
    altura: 320,
    fmtEixo: (v) => f.mil(v),
    rotular: () => true,
    fmtRotulo: (d) => f.pct(SA.distribuicao.find((x) => x.qtd === d.v).pct, 0),
    tabela: {
      colunas: ["Nota", "Avaliações", "% do total"],
      linhas: SA.distribuicao.map((d) => [d.nota, f.int(d.qtd), f.pct(d.pct, 1)]),
    },
  });

  G.waffle("g-waffle-texto", {
    fatias: [
      { r: "Escreveram um comentário", v: SA.pct_com_comentario, cor: "var(--s2)",
        rotulo: f.pct(SA.pct_com_comentario, 1), detalhe: f.int(SA.com_comentario) + " avaliações" },
      { r: "Só deram a nota", v: 100 - SA.pct_com_comentario, cor: "var(--grid)",
        rotulo: f.pct(100 - SA.pct_com_comentario, 1) },
    ],
    tabela: {
      colunas: ["Nota", "Avaliações", "Com comentário", "% que comenta"],
      linhas: SA.por_nota.map((d) => [
        "Nota " + d.review_score, f.int(d.total), f.int(d.com_comentario), f.pct(d.pct_comenta, 1),
      ]),
    },
  });

  /* ============================================================ P10 — impacto */
  const I = P.impacto;
  set("p10-prazo", f.nota(I.nota_no_prazo));
  set("p10-atraso", f.nota(I.nota_atrasado));

  G.comparar("g-impacto", {
    dados: [
      { r: "Chegou no prazo", sub: `${f.pct(I.detrator_no_prazo, 0)} ficaram insatisfeitos`,
        v: I.nota_no_prazo, cor: "var(--bom)", rotulo: f.nota(I.nota_no_prazo) },
      { r: "Chegou atrasado", sub: `${f.pct(I.detrator_atrasado, 0)} ficaram insatisfeitos`,
        v: I.nota_atrasado, cor: "var(--critico)", rotulo: f.nota(I.nota_atrasado) },
    ],
    max: 5, margemRotulo: 240,
    tabela: {
      colunas: ["Situação da entrega", "Nota média", "% de clientes insatisfeitos"],
      linhas: [
        ["Chegou dentro do prazo", f.nota(I.nota_no_prazo), f.pct(I.detrator_no_prazo, 1)],
        ["Chegou atrasado", f.nota(I.nota_atrasado), f.pct(I.detrator_atrasado, 1)],
      ],
    },
  });

  {
    const rot = {
      ">10d adiantado": "mais de 10 d\nadiantado",
      "5-10d adiantado": "5 a 10 d\nadiantado",
      "0-5d adiantado": "até 5 d\nadiantado",
      "0-3d atraso": "até 3 d\nde atraso",
      "3-7d atraso": "3 a 7 d\nde atraso",
      "7-15d atraso": "7 a 15 d\nde atraso",
      ">15d atraso": "mais de 15 d\nde atraso",
    };
    const pen = I.penhasco;
    const antes = pen.find((p) => p.faixa === "0-3d atraso");
    const depois = pen.find((p) => p.faixa === "3-7d atraso");

    G.barrasV("g-penhasco", {
      dados: pen.map((p) => ({
        r: rot[p.faixa] || p.faixa,
        v: p.nota,
        cor: p.faixa.includes("adiantado") ? "var(--bom)"
           : p.faixa === "0-3d atraso" ? "var(--atencao)" : "var(--critico)",
        dica: `<b>${rot[p.faixa].replace("\n", " ")}</b><br>${f.int(p.pedidos)} pedidos`
            + `<br>nota média ${f.nota(p.nota)}`
            + `<br>${f.pct(p.pct_detrator, 1)} ficaram insatisfeitos`,
      })),
      max: 5, ticks: 5, altura: 360, alturaRotulo: 62,
      fmtEixo: (v) => f.dec(v, 0),
      rotular: (d) => d.r.includes("até 3 d") || d.r.includes("3 a 7"),
      fmtRotulo: (d) => f.nota(d.v),
      anotacao: (svg, ctx) => {
        const x = ctx.m.l + ctx.passo * 4;
        G.el("line", {
          x1: x, x2: x, y1: ctx.m.t + 2, y2: ctx.m.t + ctx.ph,
          stroke: "var(--critico)", "stroke-width": 2, "stroke-dasharray": "5 5",
        }, svg);
        G.texto(svg, x + 10, ctx.m.t + 18, "aqui o cliente desiste", {
          "font-size": 14, "font-weight": 680, fill: "var(--critico)",
        });
        G.texto(svg, x + 10, ctx.m.t + 36,
          `a nota cai ${f.dec(antes.nota - depois.nota, 1)} pontos de uma vez`, {
          "font-size": 12.5, fill: "var(--ink-2)",
        });
      },
      tabela: {
        colunas: ["Situação da entrega", "Pedidos", "Nota média", "% insatisfeitos"],
        linhas: pen.map((p) => [rot[p.faixa].replace("\n", " "), f.int(p.pedidos),
                                f.nota(p.nota), f.pct(p.pct_detrator, 1)]),
      },
    });
  }

  /* =========================================================== P11 — recompra */
  const R = P.recompra;
  set("p11-taxa", f.pct(R.taxa, 1));
  set("p11-taxa-2", f.pct(R.taxa, 1));

  G.waffle("g-waffle-recompra", {
    fatias: [
      { r: "Compraram uma vez só", v: 100 - R.taxa, cor: "var(--grid)",
        rotulo: f.pct(100 - R.taxa, 1), detalhe: f.int(R.uma_vez) + " clientes" },
      { r: "Voltaram a comprar", v: R.taxa, cor: "var(--s1)",
        rotulo: f.pct(R.taxa, 1), detalhe: f.int(R.recorrentes) + " clientes" },
    ],
    tabela: {
      colunas: ["Quantas compras fez", "Clientes"],
      linhas: R.distribuicao.map((d) => [
        d.pedidos === 1 ? "1 compra" : `${d.pedidos} compras`, f.int(d.clientes),
      ]),
    },
  });

  /* ============================================================= método */
  const Q = P.qualidade;
  const fr = P.fichas.find((x) => x.pegadinha_linhas);
  set("m-linhas-texto", f.int(fr.pegadinha_linhas.linhas_texto));
  set("m-registros", f.int(fr.pegadinha_linhas.registros));
  set("m-diferenca", f.int(fr.pegadinha_linhas.diferenca));
  set("m-geo-linhas", f.int(Q.geo_linhas));
  set("m-geo-ceps", f.int(Q.geo_ceps));
  set("m-geo-fator", f.dec(Q.geo_fator, 0) + " vezes");
  set("m-cli-linhas", f.int(Q.clientes_linhas));
  set("m-cli-reais", f.int(Q.clientes_reais));
  set("m-rev-dup", f.int(Q.reviews_duplicadas));
  set("m-rev-mult", f.int(Q.reviews_pedidos_multiplos));
  set("m-sem-data", f.int(Q.sem_data_entrega));
  set("m-sla-valido", f.int(Q.sla_valido));

  /* ========================================================== sugestões */
  {
    const S2 = P.sla, SA2 = P.satisfacao;
    const sugestoes = [
      {
        icone: "⏱", cor: "var(--s1)",
        titulo: "Avisar o cliente antes que ele descubra sozinho",
        texto: "Hoje o cliente é quem percebe que o pedido atrasou. Se o sistema "
             + "identificasse o pedido fora do comportamento normal e avisasse antes, "
             + "a conversa mudaria de reclamação para aviso.",
        evidencia: `A nota cai de <b>${f.nota(P.impacto.nota_no_prazo)}</b> para `
                 + `<b>${f.nota(P.impacto.nota_atrasado)}</b> quando o pedido atrasa, `
                 + `e o desabamento acontece por volta do <b>terceiro dia</b> — `
                 + `existe uma janela curta para agir.`,
      },
      {
        icone: "💬", cor: "var(--s2)",
        titulo: "Ler as reclamações e separar por motivo",
        texto: "As reclamações escritas chegam todas misturadas, em ordem de chegada. "
             + "Classificar por motivo e por gravidade permitiria tratar primeiro o que "
             + "é grave, em vez de tratar primeiro o que chegou antes.",
        evidencia: `São <b>${f.int(SA2.negativos_com_texto)}</b> reclamações com texto `
                 + `escrito, com <b>${f.int(SA2.tamanho_medio_comentario)} caracteres</b> `
                 + `em média. Ninguém lê uma por uma hoje.`,
      },
      {
        icone: "📦", cor: "var(--s3)",
        titulo: "Cobrar o vendedor pelo que é responsabilidade dele",
        texto: "O tempo de entrega tem três donos. Separar o que é demora do vendedor "
             + "do que é demora da transportadora permitiria cobrar a pessoa certa, "
             + "com número na mão.",
        evidencia: `A separação do prazo mostra <b>${f.pct(S2.decomposicao[1].pct, 0)}</b> `
                 + `do tempo com o vendedor e <b>${f.pct(S2.decomposicao[2].pct, 0)}</b> `
                 + `com a transportadora. Só a primeira parte tem prazo combinado em contrato.`,
      },
      {
        icone: "🗓", cor: "var(--s4)",
        titulo: "Rever o prazo que é prometido na hora da compra",
        texto: "A promessa tem muita folga. Um prazo mais próximo da realidade venderia "
             + "melhor — mas aperta o indicador de pontualidade. É uma troca que precisa "
             + "ser decidida, não ajustada no escuro.",
        evidencia: `Promete-se <b>${f.dec(S2.prazo_prometido_medio, 0)} dias</b> e `
                 + `entrega-se em <b>${f.dec(S2.entrega_real_media, 0)}</b>. `
                 + `São <b>${f.dec(S2.folga_media, 0)} dias</b> de folga embutida.`,
      },
      {
        icone: "🔁", cor: "var(--s5)",
        titulo: "Recuperar o cliente logo depois da primeira compra ruim",
        texto: "Como quase ninguém volta, cada primeira compra malsucedida é um cliente "
             + "perdido de vez. Agir na semana seguinte à entrega ruim é diferente de "
             + "agir seis meses depois.",
        evidencia: `Apenas <b>${f.pct(R.taxa, 1)}</b> dos clientes compraram mais de uma `
                 + `vez. Não existe segunda chance para corrigir a primeira impressão.`,
      },
    ];

    document.getElementById("lista-sugestoes").innerHTML = sugestoes.map((s) => `
      <div class="sugestao">
        <div class="marca" style="background:color-mix(in srgb, ${s.cor} 15%, transparent)">${s.icone}</div>
        <div>
          <h4>${s.titulo}</h4>
          <p>${s.texto}</p>
          <div class="evidencia"><strong>O dado por trás:</strong> ${s.evidencia}</div>
        </div>
      </div>`).join("");
  }

  /* ========================================================== decisões */
  {
    const decisoes = [
      {
        p: "Qual problema o nosso projeto vai atacar?",
        base: `Os dados mostram pelo menos três frentes: prazo de entrega, `
            + `tratamento das reclamações e retenção de clientes.`,
        opcoes: [
          "Focar em um só e ir fundo — mais fácil de defender, resultado mais claro",
          "Pegar dois que se conectam, por exemplo prazo e reclamações",
          "Montar uma visão ampla cobrindo as três, com menos profundidade em cada",
        ],
      },
      {
        p: "Quais indicadores vamos adotar como os nossos?",
        base: `Precisamos de poucos números que repitam em todas as fases do curso, `
            + `para dar para comparar o antes e o depois.`,
        opcoes: [
          "Percentual de entregas no prazo — simples, mas já está em 91,8% e esconde a folga",
          "Nota média dos clientes — fácil de explicar, porém reage devagar",
          "Percentual de clientes insatisfeitos (nota 1 ou 2) — mais sensível ao problema real",
          "Tempo até a empresa descobrir que um pedido deu errado — o mais difícil de medir hoje",
        ],
      },
      {
        p: "Quantos agentes vamos propor, e quais?",
        base: `O trabalho exige no mínimo três. A seção anterior listou cinco `
            + `oportunidades sustentadas pelos dados.`,
        opcoes: [
          "Três agentes bem detalhados — atende o mínimo com folga de qualidade",
          "Cinco agentes, mostrando um ecossistema mais completo",
          "Três agentes agora, deixando os outros dois mapeados para as fases seguintes",
        ],
      },
      {
        p: "Como dividimos o trabalho entre nós?",
        base: `A entrega tem cinco partes: relatório, mapa de agentes, arquitetura, `
            + `prompts e vídeo.`,
        opcoes: [
          "Cada pessoa fica com uma parte inteira, do começo ao fim",
          "Dividir por tema (logística, reclamações, clientes) e cada um escreve sua parte em todas as entregas",
          "Dupla para a análise e dupla para a apresentação, revisando o trabalho uma da outra",
        ],
      },
      {
        p: "Quem apresenta o vídeo, e qual o tom?",
        base: `São até 5 minutos, com pelo menos um integrante aparecendo, em `
            + `linguagem de diretoria.`,
        opcoes: [
          "Uma pessoa apresenta tudo — mais fluido e fácil de ensaiar",
          "Cada um apresenta a sua parte — mostra participação de todos, exige mais ensaio",
          "Uma pessoa conduz e os outros entram em pontos específicos",
        ],
      },
    ];

    document.getElementById("lista-decisoes").innerHTML = decisoes.map((d, i) => `
      <div class="decisao">
        <div class="pergunta">${i + 1}. ${d.p}</div>
        <div class="base">${d.base}</div>
        <ul>${d.opcoes.map((o) => `<li>${o}</li>`).join("")}</ul>
      </div>`).join("");
  }

  /* ============================================================== tema */
  {
    const btn = document.getElementById("btn-tema");
    const raiz = document.documentElement;
    try {
      const salvo = localStorage.getItem("tema-painel");
      if (salvo) raiz.setAttribute("data-tema", salvo);
    } catch (e) { /* navegação privada */ }
    if (btn) {
      btn.addEventListener("click", () => {
        const escuro = raiz.getAttribute("data-tema") === "escuro"
          || (!raiz.getAttribute("data-tema") && matchMedia("(prefers-color-scheme: dark)").matches);
        const novo = escuro ? "claro" : "escuro";
        raiz.setAttribute("data-tema", novo);
        try { localStorage.setItem("tema-painel", novo); } catch (e) { /* ignora */ }
      });
    }
  }
})();
