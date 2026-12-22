"""Relatorio de qualidade reproduzivel.

Mede o estado dos dados crus (bronze) contra as regras declaradas em config.py e
registra o que a silver/gold fizeram com cada problema. Gera dois artefatos:

  reports/relatorio_qualidade.md  -> leitura humana / anexo do trabalho
  reports/insights.json           -> consumido pelo dashboard

Toda contagem aqui e calculada, nunca escrita a mao: rodar de novo apos mexer
no pipeline mostra na hora se alguma regra mudou de comportamento.
"""
import json
from datetime import datetime

import numpy as np
import pandas as pd

import bronze
from config import (
    CHAVES,
    GOLD,
    MESES_PARCIAIS,
    RELATORIOS,
    SELLER_MIN_ITENS,
    SILVER,
)


def _j(x):
    """Converte tipos numpy/pandas para algo serializavel em JSON."""
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return None if pd.isna(x) else round(float(x), 4)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, pd.Timestamp):
        return x.isoformat()
    if pd.isna(x) if np.isscalar(x) else False:
        return None
    return x


# ------------------------------------------------------------------ coleta
def medir_bronze() -> dict:
    """Mede problemas no dado cru, antes de qualquer tratamento."""
    b = bronze.carregar_todas()
    o, it, pa, re_, pr, cu, se, ge, ca = (
        b["orders"], b["order_items"], b["payments"], b["reviews"],
        b["products"], b["customers"], b["sellers"], b["geolocation"], b["categorias"],
    )
    m = {"volumes": {k: len(v) for k, v in b.items()}}

    # --- chaves primarias --------------------------------------------------
    m["pk_duplicadas"] = {
        tab: int(b[tab].duplicated(cols).sum()) for tab, cols in CHAVES.items()
    }
    m["geolocation_linhas_duplicadas"] = int(ge.duplicated().sum())
    m["geolocation_ceps_distintos"] = int(ge.geolocation_zip_code_prefix.nunique())
    m["geolocation_fator_explosao"] = round(len(ge) / ge.geolocation_zip_code_prefix.nunique(), 1)
    m["reviews_pedidos_com_mais_de_um"] = int((re_.order_id.value_counts() > 1).sum())
    m["clientes_reais"] = int(cu.customer_unique_id.nunique())
    m["clientes_linhas"] = len(cu)

    # --- nulos -------------------------------------------------------------
    nulos = {}
    for nome, df in b.items():
        n = df.isna().sum()
        n = n[n > 0]
        if len(n):
            nulos[nome] = {
                c: {"nulos": int(v), "pct": round(v / len(df) * 100, 2)}
                for c, v in n.items()
            }
    m["nulos"] = nulos

    # --- integridade referencial ------------------------------------------
    m["orfaos"] = {
        "order_items.order_id -> orders": int((~it.order_id.isin(o.order_id)).sum()),
        "order_items.product_id -> products": int((~it.product_id.isin(pr.product_id)).sum()),
        "order_items.seller_id -> sellers": int((~it.seller_id.isin(se.seller_id)).sum()),
        "payments.order_id -> orders": int((~pa.order_id.isin(o.order_id)).sum()),
        "reviews.order_id -> orders": int((~re_.order_id.isin(o.order_id)).sum()),
        "orders.customer_id -> customers": int((~o.customer_id.isin(cu.customer_id)).sum()),
    }
    m["completude"] = {
        "pedidos_sem_item": int((~o.order_id.isin(it.order_id)).sum()),
        "pedidos_sem_pagamento": int((~o.order_id.isin(pa.order_id)).sum()),
        "pedidos_sem_review": int((~o.order_id.isin(re_.order_id)).sum()),
        "cep_cliente_sem_geo": int((~cu.customer_zip_code_prefix.isin(ge.geolocation_zip_code_prefix)).sum()),
        "cep_seller_sem_geo": int((~se.seller_zip_code_prefix.isin(ge.geolocation_zip_code_prefix)).sum()),
        "produtos_sem_categoria": int(pr.product_category_name.isna().sum()),
        "categorias_sem_traducao": sorted(
            set(pr.product_category_name.dropna()) - set(ca.product_category_name)
        ),
    }
    return m


def medir_silver_gold() -> dict:
    """Mede o resultado do tratamento e as incoerencias sinalizadas."""
    f = pd.read_parquet(GOLD / "fct_pedidos.parquet")
    i = pd.read_parquet(GOLD / "fct_itens.parquet")
    geo = pd.read_parquet(SILVER / "geolocation.parquet")
    rev = pd.read_parquet(SILVER / "reviews.parquet")
    pro = pd.read_parquet(SILVER / "products.parquet")

    m = {
        "geolocation_apos_dedup": len(geo),
        "reviews_apos_dedup": len(rev),
        "produtos_flag_sem_categoria": int(pro.flag_sem_categoria.sum()),
        "produtos_flag_sem_traducao": int(pro.flag_sem_traducao.sum()),
        "produtos_flag_sem_dimensao": int(pro.flag_sem_dimensao.sum()),
    }

    flags = {
        "flag_handling_negativo": "carrier recebeu antes da aprovacao do pagamento",
        "flag_transito_negativo": "cliente recebeu antes da transportadora",
        "flag_entregue_sem_data": "status=delivered sem data de entrega",
        "flag_data_sem_entregue": "status!=delivered com data de entrega",
        "flag_sem_aprovacao": "status=delivered sem order_approved_at",
        "flag_divergencia_valor": "pagamento difere de itens+frete em mais de R$1",
        "flag_sem_item": "pedido sem nenhum item",
        "flag_sem_pagamento": "pedido sem nenhum pagamento",
        "flag_sem_review": "pedido sem avaliacao",
    }
    m["flags"] = {
        c: {"qtd": int(f[c].fillna(False).sum()), "descricao": d}
        for c, d in flags.items() if c in f.columns
    }
    m["sla_valido"] = int(f.sla_valido.fillna(False).sum())
    m["sla_descartado"] = int(f.entregue.fillna(False).sum() - f.sla_valido.fillna(False).sum())
    m["itens_frete_zero"] = int(i.flag_frete_zero.fillna(False).sum())
    m["itens_frete_maior_que_preco"] = int(i.flag_frete_maior_que_preco.fillna(False).sum())

    # outliers extremos preservados (nao removidos) nas colunas de SLA
    val = f[f.sla_valido.fillna(False)]
    m["outliers"] = {
        "lead_total_max_dias": round(float(val.lead_total.max()), 1),
        "lead_total_p99_dias": round(float(val.lead_total.quantile(0.99)), 1),
        "atraso_max_dias": round(float(val.atraso.max()), 1),
        "handling_min_dias": round(float(f.t_handling.min()), 1),
        "dif_pagamento_min": round(float(f.dif_pagamento.min()), 2),
        "dif_pagamento_max": round(float(f.dif_pagamento.max()), 2),
    }
    m["meses_parciais_excluidos"] = MESES_PARCIAIS
    m["pedidos_em_periodo_parcial"] = int(f.periodo_parcial.fillna(False).sum())
    return m


def medir_negocio() -> dict:
    """Indicadores de negocio que alimentam o dashboard."""
    f = pd.read_parquet(GOLD / "fct_pedidos.parquet")
    i = pd.read_parquet(GOLD / "fct_itens.parquet")
    cli = pd.read_parquet(GOLD / "dim_clientes.parquet")
    sel = pd.read_parquet(GOLD / "dim_sellers.parquet")
    mes = pd.read_parquet(GOLD / "agg_mensal.parquet")
    est = pd.read_parquet(GOLD / "agg_estado.parquet")
    cat = pd.read_parquet(GOLD / "agg_categoria.parquet")
    rot = pd.read_parquet(GOLD / "agg_rota.parquet")

    val = f[f.sla_valido.fillna(False)]
    com_rev = val[val.review_score.notna()]

    kpis = {
        "periodo_inicio": f.order_purchase_timestamp.min().strftime("%Y-%m-%d"),
        "periodo_fim": f.order_purchase_timestamp.max().strftime("%Y-%m-%d"),
        "pedidos": len(f),
        "clientes": len(cli),
        "sellers": int(i.seller_id.nunique()),
        "produtos": int(i.product_id.nunique()),
        "receita_total": round(float(f.valor_pago.sum()), 2),
        "ticket_medio": round(float(f.valor_pago.mean()), 2),
        "nota_media": round(float(f.review_score.mean()), 3),
        "pct_detrator": round(float(f.detrator.dropna().mean() * 100), 2),
        "taxa_atraso": round(float(val.atrasado.mean() * 100), 2),
        "pedidos_atrasados": int(val.atrasado.sum()),
        "lead_medio": round(float(val.lead_total.mean()), 1),
        "lead_mediano": round(float(val.lead_total.median()), 1),
        "prazo_prometido_medio": round(float(val.prazo_prometido.mean()), 1),
        "folga_media": round(float(-val.loc[~val.atrasado.astype(bool), "atraso"].mean()), 1),
        "atraso_medio_quando_atrasa": round(float(val.loc[val.atrasado.astype(bool), "atraso"].mean()), 1),
        "taxa_recompra": round(float(cli.recorrente.mean() * 100), 2),
        "clientes_recorrentes": int(cli.recorrente.sum()),
        "pct_furo_sla_postagem": round(float(i.furou_sla_postagem.dropna().mean() * 100), 2),
        "itens_furo_sla_postagem": int(i.furou_sla_postagem.fillna(False).sum()),
        "receita_perdida": round(float(f.loc[f.perdido.fillna(False), "valor_pago"].sum()), 2),
        "pedidos_travados": int(f.travado.fillna(False).sum()),
        "frete_medio": round(float(i.freight_value.mean()), 2),
        "frete_pct_preco_mediano": round(float(i.frete_pct_preco.median()), 1),
        "pct_interestadual": round(float(i.interestadual.dropna().mean() * 100), 1),
        "sellers_sp_pct": round(float((sel.seller_state == "SP").mean() * 100), 1),
        "clientes_sp_pct": round(float((cli.uf == "SP").mean() * 100), 1),
    }

    # decomposicao do lead time: onde o tempo e gasto
    kpis["decomposicao_lead"] = {
        "aprovacao": round(float(val.t_aprovacao.median()), 2),
        "handling": round(float(val.t_handling.median()), 2),
        "transito": round(float(val.t_transito.median()), 2),
    }
    tot = sum(kpis["decomposicao_lead"].values())
    kpis["decomposicao_lead_pct"] = {
        k: round(v / tot * 100, 1) for k, v in kpis["decomposicao_lead"].items()
    }

    # o penhasco atraso -> satisfacao
    ordem = [
        ">10d adiantado", "5-10d adiantado", "0-5d adiantado",
        "0-3d atraso", "3-7d atraso", "7-15d atraso", ">15d atraso",
    ]
    faixa = (
        com_rev.groupby("faixa_atraso")
        .agg(pedidos=("order_id", "size"),
             nota=("review_score", "mean"),
             pct_detrator=("detrator", lambda s: s.dropna().mean() * 100))
        .reindex(ordem)
        .reset_index()
    )
    penhasco = [
        {"faixa": r.faixa_atraso, "pedidos": _j(r.pedidos),
         "nota": _j(r.nota), "pct_detrator": _j(r.pct_detrator)}
        for r in faixa.itertuples() if pd.notna(r.pedidos)
    ]

    # concentracao de sellers (curva de Pareto)
    s_ord = sel.sort_values("receita", ascending=False)
    pareto = {
        f"top_{int(p*100)}pct": round(
            float(s_ord.head(max(1, int(len(s_ord) * p))).receita.sum() / s_ord.receita.sum() * 100), 1
        )
        for p in (0.01, 0.05, 0.10, 0.20, 0.50)
    }
    criticos = sel[sel.classe_operacional == "critico"]

    # fila de atendimento: reviews negativos com texto
    rev = pd.read_parquet(SILVER / "reviews.parquet")
    neg = rev[(rev.review_score <= 2) & rev.tem_comentario]
    atendimento = {
        "reviews_total": len(rev),
        "pct_com_texto": round(float(rev.tem_comentario.mean() * 100), 1),
        "negativos_com_texto": len(neg),
        "t_resposta_mediano": round(float(rev.t_resposta.median()), 2),
        "t_resposta_medio_negativos": round(float(neg.t_resposta.mean()), 2),
        "t_resposta_p95": round(float(rev.t_resposta.quantile(0.95)), 2),
        "t_resposta_max": round(float(rev.t_resposta.max()), 1),
        "len_medio_comentario": round(float(neg.len_comentario.mean()), 0),
    }

    def registros(df, cols, n=None, ordenar=None, asc=True):
        d = df.sort_values(ordenar, ascending=asc) if ordenar else df
        d = d.head(n) if n else d
        return json.loads(d[cols].to_json(orient="records"))

    return {
        "kpis": kpis,
        "penhasco_atraso": penhasco,
        "pareto_sellers": pareto,
        "sellers_criticos": {
            "qtd": len(criticos),
            "receita": round(float(criticos.receita.sum()), 2),
            "pct_receita": round(float(criticos.receita.sum() / sel.receita.sum() * 100), 2),
            "lista": registros(
                criticos, ["seller_id", "seller_state", "qtd_itens", "receita",
                           "pct_atraso", "pct_furo_sla", "handling_mediano", "nota_media"],
                15, "pct_atraso", False,
            ),
        },
        "atendimento": atendimento,
        "serie_mensal": registros(
            mes[~mes.periodo_parcial],
            ["ano_mes", "pedidos", "receita", "ticket_medio", "nota_media",
             "pct_atraso", "pct_detrator", "lead_mediano", "handling_mediano",
             "transito_mediano", "prazo_prometido_medio", "pct_furo_sla"],
        ),
        "estados": registros(
            est, ["uf", "pedidos", "receita", "ticket_medio", "nota_media",
                  "pct_atraso", "lead_mediano", "transito_mediano", "frete_medio",
                  "frete_pct_preco", "pct_interestadual", "pct_detrator"],
            ordenar="pedidos", asc=False,
        ),
        "categorias": registros(
            cat[cat.itens >= 200],
            ["product_category_name", "itens", "receita", "pct_receita", "ticket_medio",
             "nota_media", "pct_detrator", "pct_atraso", "lead_mediano",
             "handling_mediano", "frete_medio", "frete_pct_preco", "qtd_sellers"],
            ordenar="receita", asc=False,
        ),
        "rotas": registros(
            rot, ["seller_state", "customer_state", "itens", "frete_medio",
                  "lead_mediano", "lead_p90", "pct_atraso", "nota_media"],
            40, "itens", False,
        ),
        "pagamentos": {
            "distribuicao": json.loads(
                f.tipo_pagamento.value_counts(normalize=True).mul(100).round(2).to_json()
            ),
            "por_parcela": registros(
                f.assign(
                    fp=pd.cut(f.parcelas, [0, 1, 3, 6, 12, 24],
                              labels=["1x", "2-3x", "4-6x", "7-12x", "13x+"]).astype("string")
                ).groupby("fp").agg(
                    pedidos=("order_id", "size"),
                    nota=("review_score", "mean"),
                    ticket=("valor_pago", "mean"),
                ).reset_index(),
                ["fp", "pedidos", "nota", "ticket"],
            ),
        },
        "status": json.loads(f.order_status.value_counts().to_json()),
        "nota_por_status": registros(
            f.groupby("order_status").agg(
                pedidos=("order_id", "size"), nota=("review_score", "mean")
            ).reset_index(),
            ["order_status", "pedidos", "nota"], ordenar="pedidos", asc=False,
        ),
        "recorrencia": json.loads(
            cli.qtd_pedidos.value_counts().sort_index().head(10).to_json()
        ),
    }


# ------------------------------------------------------------------ saida
def escrever_markdown(b: dict, sg: dict, neg: dict) -> str:
    k = neg["kpis"]
    L = []
    A = L.append
    A("# Relatorio de Qualidade e Diagnostico — Dataset Olist")
    A("")
    A(f"Gerado em {datetime.now():%d/%m/%Y %H:%M} por `pipeline/quality.py`. "
      "Todos os numeros sao calculados na execucao; nenhum valor foi escrito a mao.")
    A("")
    A(f"Periodo coberto: **{k['periodo_inicio']} a {k['periodo_fim']}** | "
      f"{k['pedidos']:,} pedidos | {k['clientes']:,} clientes | {k['sellers']:,} sellers")
    A("")

    A("## 1. Volumes e granularidade")
    A("")
    A("| Tabela | Linhas (bronze) | PK declarada | PK duplicada |")
    A("|---|---:|---|---:|")
    for tab, n in b["volumes"].items():
        pk = ", ".join(CHAVES.get(tab, [])) or "— (sem PK)"
        dup = b["pk_duplicadas"].get(tab)
        A(f"| {tab} | {n:,} | `{pk}` | {dup if dup is not None else '—'} |")
    A("")
    A(f"**Armadilha 1 — geolocation sem chave.** {b['volumes']['geolocation']:,} coordenadas "
      f"para apenas {b['geolocation_ceps_distintos']:,} CEPs "
      f"({b['geolocation_fator_explosao']} pontos por CEP). Join direto multiplica qualquer "
      f"tabela por esse fator. A silver agrega para **{sg['geolocation_apos_dedup']:,} linhas** "
      "usando lat/lng medianos.")
    A("")
    A(f"**Armadilha 2 — customers nao e a dimensao cliente.** {b['clientes_linhas']:,} linhas "
      f"(1 por pedido) para {b['clientes_reais']:,} clientes reais. A chave de pessoa e "
      "`customer_unique_id`; usar `customer_id` superestima a base em "
      f"{b['clientes_linhas'] - b['clientes_reais']:,} clientes e zera a analise de retencao.")
    A("")
    A(f"**Armadilha 3 — reviews com duplicidade.** {b['pk_duplicadas']['reviews']} `review_id` "
      f"repetidos e {b['reviews_pedidos_com_mais_de_um']} pedidos com mais de uma avaliacao. "
      f"A silver mantem a mais recente: **{sg['reviews_apos_dedup']:,} linhas**.")
    A("")
    A("**Armadilha 4 — `order_items` e `payments` sao ambos 1:N com `orders`.** "
      "Juntar os dois no mesmo join gera produto cartesiano. A gold agrega cada um ao grao "
      "de pedido antes do merge.")
    A("")

    A("## 2. Valores nulos")
    A("")
    A("| Tabela | Coluna | Nulos | % |")
    A("|---|---|---:|---:|")
    for tab, cols in b["nulos"].items():
        for c, v in cols.items():
            A(f"| {tab} | `{c}` | {v['nulos']:,} | {v['pct']}% |")
    A("")

    A("## 3. Integridade referencial")
    A("")
    A("| Relacao | Orfaos |")
    A("|---|---:|")
    for rel, n in b["orfaos"].items():
        A(f"| {rel} | {n} |")
    A("")
    A("Nenhum orfao: as chaves estrangeiras estao consistentes. O problema do dataset "
      "nao e integridade, e **completude e coerencia temporal**.")
    A("")
    A("| Completude | Qtd |")
    A("|---|---:|")
    c = b["completude"]
    for key in ["pedidos_sem_item", "pedidos_sem_pagamento", "pedidos_sem_review",
                "cep_cliente_sem_geo", "cep_seller_sem_geo", "produtos_sem_categoria"]:
        A(f"| {key.replace('_', ' ')} | {c[key]:,} |")
    A(f"| categorias sem traducao | {len(c['categorias_sem_traducao'])}: "
      f"{', '.join('`'+x+'`' for x in c['categorias_sem_traducao'])} |")
    A("")

    A("## 4. Incoerencias sinalizadas (nao removidas)")
    A("")
    A("Principio do pipeline: **sinalizar, nao apagar**. Cada registro problematico recebe "
      "uma coluna `flag_*` e segue na tabela; a gold decide se o exclui do calculo.")
    A("")
    A("| Flag | Qtd | O que significa |")
    A("|---|---:|---|")
    for fl, v in sg["flags"].items():
        A(f"| `{fl}` | {v['qtd']:,} | {v['descricao']} |")
    A("")
    A(f"Pedidos elegiveis para analise de SLA (`sla_valido`): **{sg['sla_valido']:,}** "
      f"— {sg['sla_descartado']} pedidos entregues foram descartados por incoerencia temporal.")
    A("")

    A("## 5. Outliers preservados")
    A("")
    A("| Metrica | Valor |")
    A("|---|---:|")
    o = sg["outliers"]
    A(f"| lead time maximo | {o['lead_total_max_dias']} dias |")
    A(f"| lead time p99 | {o['lead_total_p99_dias']} dias |")
    A(f"| atraso maximo | {o['atraso_max_dias']} dias |")
    A(f"| handling minimo (negativo = erro de timestamp) | {o['handling_min_dias']} dias |")
    A(f"| divergencia pagamento x itens | R$ {o['dif_pagamento_min']} a R$ {o['dif_pagamento_max']} |")
    A("")
    A("A cauda nao foi removida: ela **e** a historia da insatisfacao. Para medias, use "
      "winsorizacao no p99; para analise de detratores, mantenha os extremos.")
    A("")
    A(f"Meses parciais marcados com `periodo_parcial` e excluidos das series temporais: "
      f"{', '.join(sg['meses_parciais_excluidos'])} "
      f"({sg['pedidos_em_periodo_parcial']} pedidos).")
    A("")

    A("## 6. Diagnostico de negocio")
    A("")
    A("### 6.1 Indicadores")
    A("")
    A("| Indicador | Valor |")
    A("|---|---:|")
    linhas_kpi = [
        ("Receita total", f"R$ {k['receita_total']:,.2f}"),
        ("Ticket medio", f"R$ {k['ticket_medio']:,.2f}"),
        ("Nota media", f"{k['nota_media']}"),
        ("% detratores (nota <= 2)", f"{k['pct_detrator']}%"),
        ("Taxa de atraso", f"{k['taxa_atraso']}% ({k['pedidos_atrasados']:,} pedidos)"),
        ("Lead time medio / mediano", f"{k['lead_medio']} / {k['lead_mediano']} dias"),
        ("Prazo prometido medio", f"{k['prazo_prometido_medio']} dias"),
        ("Folga media (entrega antes do prometido)", f"{k['folga_media']} dias"),
        ("Atraso medio quando atrasa", f"{k['atraso_medio_quando_atrasa']} dias"),
        ("Taxa de recompra", f"{k['taxa_recompra']}% ({k['clientes_recorrentes']:,} clientes)"),
        ("Furo de SLA de postagem", f"{k['pct_furo_sla_postagem']}% ({k['itens_furo_sla_postagem']:,} itens)"),
        ("Receita perdida (cancelado + indisponivel)", f"R$ {k['receita_perdida']:,.2f}"),
        ("Pedidos travados em status intermediario", f"{k['pedidos_travados']:,}"),
        ("Frete medio", f"R$ {k['frete_medio']:,.2f} ({k['frete_pct_preco_mediano']}% do preco)"),
        ("Envios interestaduais", f"{k['pct_interestadual']}%"),
        ("Sellers em SP / clientes em SP", f"{k['sellers_sp_pct']}% / {k['clientes_sp_pct']}%"),
    ]
    for nome, v in linhas_kpi:
        A(f"| {nome} | {v} |")
    A("")

    A("### 6.2 Onde o tempo e gasto")
    A("")
    dl, dp = k["decomposicao_lead"], k["decomposicao_lead_pct"]
    A("| Etapa | Dias (mediana) | % do lead |")
    A("|---|---:|---:|")
    A(f"| Aprovacao do pagamento | {dl['aprovacao']} | {dp['aprovacao']}% |")
    A(f"| Handling do seller | {dl['handling']} | {dp['handling']}% |")
    A(f"| Transito da transportadora | {dl['transito']} | {dp['transito']}% |")
    A("")
    A("Essa decomposicao e o que permite atribuir responsabilidade. O transito domina, "
      "mas o handling e o unico componente **contratualmente acionavel** com o seller.")
    A("")

    A("### 6.3 O penhasco do atraso")
    A("")
    A("| Faixa | Pedidos | Nota media | % detratores |")
    A("|---|---:|---:|---:|")
    for r in neg["penhasco_atraso"]:
        A(f"| {r['faixa']} | {r['pedidos']:,} | {r['nota']:.2f} | {r['pct_detrator']:.1f}% |")
    A("")
    A("Ate 3 dias de atraso o cliente tolera. **Entre 3 e 7 dias a satisfacao desaba** e a "
      "maioria vira detrator. Esse e o ponto onde uma intervencao preditiva tem o maior retorno.")
    A("")

    A("### 6.4 Concentracao de sellers")
    A("")
    A("| Fatia | % da receita |")
    A("|---|---:|")
    for fatia, v in neg["pareto_sellers"].items():
        A(f"| {fatia.replace('top_', 'top ').replace('pct', '% dos sellers')} | {v}% |")
    A("")
    sc = neg["sellers_criticos"]
    A(f"Sellers classificados como **criticos** (>= {SELLER_MIN_ITENS} itens e atraso >= 20%): "
      f"{sc['qtd']}, movimentando R$ {sc['receita']:,.2f} ({sc['pct_receita']}% da receita).")
    A("")

    A("### 6.5 Fila de atendimento")
    A("")
    at = neg["atendimento"]
    A(f"- {at['reviews_total']:,} avaliacoes, **{at['pct_com_texto']}% com texto livre**")
    A(f"- **{at['negativos_com_texto']:,} avaliacoes nota <= 2 com comentario** "
      f"(media de {at['len_medio_comentario']:.0f} caracteres)")
    A(f"- tempo de resposta: mediana {at['t_resposta_mediano']} dias, "
      f"p95 {at['t_resposta_p95']} dias, maximo {at['t_resposta_max']} dias")
    A(f"- tempo medio de resposta a avaliacoes negativas: **{at['t_resposta_medio_negativos']} dias**")
    A("")
    A("Esse e o melhor ponto de partida para um agente de IA: o volume de texto serve de "
      "base de treino e avaliacao, o resultado e mensuravel e nao depende de integracao externa.")
    A("")

    A("## 7. Camada gold disponivel")
    A("")
    A("| Tabela | Grao |")
    A("|---|---|")
    graos = [
        ("fct_pedidos", "1 pedido (tabela central, metricas de SLA + valores + review)"),
        ("fct_itens", "1 item de pedido, com seller, produto e rota"),
        ("dim_clientes", "1 cliente real (`customer_unique_id`), com RFM"),
        ("dim_sellers", "1 seller, com scorecard operacional e classe de risco"),
        ("dim_produtos", "1 produto, com desempenho agregado"),
        ("agg_mensal", "1 mes"),
        ("agg_estado", "1 UF do cliente"),
        ("agg_categoria", "1 categoria de produto"),
        ("agg_rota", "1 par UF seller -> UF cliente (minimo 30 itens)"),
    ]
    for t, g in graos:
        A(f"| `{t}.parquet` | {g} |")
    A("")
    return "\n".join(L)


def executar() -> dict:
    b = medir_bronze()
    sg = medir_silver_gold()
    neg = medir_negocio()

    md = escrever_markdown(b, sg, neg)
    (RELATORIOS / "relatorio_qualidade.md").write_text(md, encoding="utf-8")

    payload = {
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "qualidade": {"bronze": b, "silver_gold": sg},
        **neg,
    }
    (RELATORIOS / "insights.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_j), encoding="utf-8"
    )
    return payload


if __name__ == "__main__":
    p = executar()
    print(f"relatorio_qualidade.md e insights.json gerados em {RELATORIOS}")
    print(f"receita R$ {p['kpis']['receita_total']:,.2f} | "
          f"atraso {p['kpis']['taxa_atraso']}% | recompra {p['kpis']['taxa_recompra']}%")
