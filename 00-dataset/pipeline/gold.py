"""Camada GOLD: tabelas analiticas prontas para consumo.

Regra de ouro dos joins neste dataset: `order_items` e `payments` sao ambos 1:N
com `orders`. Juntar os dois direto produz produto cartesiano e infla a receita.
Aqui cada um e **agregado ao grao de pedido antes** do join.

Tabelas produzidas:
  fct_pedidos    1 linha por pedido  (tabela central, ~60 colunas)
  fct_itens      1 linha por item    (com seller, produto e rota)
  dim_clientes   1 linha por cliente real (customer_unique_id) + RFM
  dim_sellers    1 linha por seller  + scorecard operacional
  dim_produtos   1 linha por produto + desempenho agregado
  agg_mensal     serie temporal mensal
  agg_estado     corte por UF do cliente
  agg_categoria  corte por categoria de produto
  agg_rota       corte por par UF seller -> UF cliente
"""
import numpy as np
import pandas as pd

from config import (
    FAIXAS_ATRASO,
    GOLD,
    MESES_PARCIAIS,
    NOTA_DETRATOR,
    ROTULOS_ATRASO,
    SELLER_MIN_ITENS,
    SILVER,
    STATUS_ENTREGUE,
    STATUS_PERDIDOS,
    STATUS_TRAVADOS,
)


def ler_silver() -> dict[str, pd.DataFrame]:
    nomes = [
        "orders", "order_items", "payments", "reviews",
        "customers", "sellers", "products", "geolocation",
    ]
    return {n: pd.read_parquet(SILVER / f"{n}.parquet") for n in nomes}


def _pct(s: pd.Series) -> float:
    """Percentual de True numa serie booleana, tolerante a vazio e a NA."""
    s = s.dropna()
    return float(s.astype(bool).mean() * 100) if len(s) else np.nan


def _bool(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Forca dtype 'boolean' (nulavel) nas colunas indicadas.

    Necessario porque um left join com linhas sem correspondencia transforma
    coluna bool em object (True/False/NaN), o que o Parquet rejeita. O dtype
    nulavel preserva a distincao entre False e "nao existe" — importante para
    `detrator`, onde NA significa "pedido sem avaliacao", nao "nao reclamou".
    """
    for c in cols:
        if c in df.columns:
            df[c] = df[c].astype("boolean")
    return df


# ------------------------------------------------------------ fato de pedidos
def construir_fct_pedidos(s: dict[str, pd.DataFrame]) -> pd.DataFrame:
    itens, pagto = s["order_items"], s["payments"]

    # --- agrega itens ao grao de pedido -----------------------------------
    ag_itens = itens.groupby("order_id").agg(
        qtd_itens=("order_item_id", "size"),
        qtd_produtos_distintos=("product_id", "nunique"),
        qtd_sellers=("seller_id", "nunique"),
        valor_produtos=("price", "sum"),
        valor_frete=("freight_value", "sum"),
        valor_itens=("valor_item", "sum"),
        preco_medio_item=("price", "mean"),
        preco_max_item=("price", "max"),
        shipping_limit=("shipping_limit_date", "max"),
    )

    # --- agrega pagamentos ao grao de pedido ------------------------------
    ag_pagto = pagto.groupby("order_id").agg(
        valor_pago=("payment_value", "sum"),
        qtd_transacoes=("payment_sequential", "size"),
        parcelas=("payment_installments", "max"),
        pagto_invalido=("flag_invalido", "any"),
    )
    # tipo de pagamento principal = o de maior valor no pedido
    principal = (
        pagto.sort_values("payment_value", ascending=False)
        .drop_duplicates("order_id")
        .set_index("order_id")["payment_type"]
        .rename("tipo_pagamento")
    )
    usou_voucher = (
        pagto.assign(v=pagto.payment_type.eq("voucher"))
        .groupby("order_id")["v"].any().rename("usou_voucher")
    )

    cols_rev = [
        "order_id", "review_id", "review_score", "t_resposta", "tem_comentario",
        "len_comentario", "detrator", "promotor", "review_creation_date",
    ]

    f = (
        s["orders"]
        .merge(
            s["customers"][
                ["customer_id", "customer_unique_id", "cep_prefixo",
                 "customer_city", "customer_state", "lat", "lng"]
            ].rename(columns={"cep_prefixo": "cep_cliente"}),
            on="customer_id", how="left",
        )
        .merge(ag_itens, on="order_id", how="left")
        .merge(ag_pagto, on="order_id", how="left")
        .merge(principal, on="order_id", how="left")
        .merge(usou_voucher, on="order_id", how="left")
        .merge(s["reviews"][cols_rev], on="order_id", how="left")
    )

    # --- seller principal e rota ------------------------------------------
    seller_princ = (
        itens.sort_values("price", ascending=False)
        .drop_duplicates("order_id")[["order_id", "seller_id"]]
        .merge(s["sellers"][["seller_id", "seller_state", "seller_city"]],
               on="seller_id", how="left")
    )
    f = f.merge(seller_princ, on="order_id", how="left")
    f["interestadual"] = f["seller_state"].notna() & (f["seller_state"] != f["customer_state"])
    f["rota"] = f["seller_state"].astype("string") + "->" + f["customer_state"].astype("string")

    # --- categoria principal do pedido ------------------------------------
    cat_princ = (
        itens.merge(s["products"][["product_id", "product_category_name"]],
                    on="product_id", how="left")
        .sort_values("price", ascending=False)
        .drop_duplicates("order_id")[["order_id", "product_category_name"]]
        .rename(columns={"product_category_name": "categoria_principal"})
    )
    f = f.merge(cat_princ, on="order_id", how="left")

    # --- flags de consistencia entre pagamento e itens --------------------
    f["dif_pagamento"] = (f["valor_pago"] - f["valor_itens"]).round(2)
    f["flag_divergencia_valor"] = f["dif_pagamento"].abs() > 1
    f["flag_sem_item"] = f["qtd_itens"].isna()
    f["flag_sem_pagamento"] = f["valor_pago"].isna()
    f["flag_sem_review"] = f["review_score"].isna()

    # --- flags de status ---------------------------------------------------
    f["entregue"] = f["order_status"] == STATUS_ENTREGUE
    f["perdido"] = f["order_status"].isin(STATUS_PERDIDOS)
    f["travado"] = f["order_status"].isin(STATUS_TRAVADOS)

    # --- SLA de postagem (metrica contratual com o seller) ----------------
    f["furou_sla_postagem"] = (
        f["order_delivered_carrier_date"].notna()
        & f["shipping_limit"].notna()
        & (f["order_delivered_carrier_date"] > f["shipping_limit"])
    )

    # --- faixa de atraso (o corte que revela o penhasco 3-7 dias) ---------
    f["faixa_atraso"] = pd.cut(
        f["atraso"], bins=FAIXAS_ATRASO, labels=ROTULOS_ATRASO
    ).astype("string")

    # --- periodo parcial (pontas truncadas do dataset) --------------------
    f["periodo_parcial"] = f["ano_mes"].isin(MESES_PARCIAIS)

    # --- peso e volume totais do pedido (para analise de frete) -----------
    pesos = (
        itens.merge(
            s["products"][["product_id", "product_weight_g", "volume_cm3"]],
            on="product_id", how="left",
        )
        .groupby("order_id")
        .agg(peso_total_g=("product_weight_g", "sum"),
             volume_total_cm3=("volume_cm3", "sum"))
    )
    f = f.merge(pesos, on="order_id", how="left")
    f["frete_por_kg"] = f["valor_frete"] / (f["peso_total_g"] / 1000).replace(0, np.nan)

    f = _bool(f, [
        "detrator", "promotor", "tem_comentario", "usou_voucher", "pagto_invalido",
        "atrasado", "entregue", "perdido", "travado", "interestadual",
        "furou_sla_postagem", "periodo_parcial", "sla_valido",
        "flag_divergencia_valor", "flag_sem_item", "flag_sem_pagamento",
        "flag_sem_review", "flag_temporal",
    ])
    return f


# ------------------------------------------------------------ fato de itens
def construir_fct_itens(s: dict[str, pd.DataFrame], f: pd.DataFrame) -> pd.DataFrame:
    cols_ped = [
        "order_id", "order_status", "entregue", "sla_valido", "atrasado", "atraso",
        "lead_total", "t_handling", "t_transito", "review_score", "detrator",
        "customer_state", "customer_city", "ano_mes", "periodo_parcial",
    ]
    i = (
        s["order_items"]
        .merge(f[cols_ped], on="order_id", how="left")
        .merge(
            s["products"][
                ["product_id", "product_category_name", "product_category_name_english",
                 "product_weight_g", "volume_cm3", "product_photos_qty",
                 "flag_sem_categoria"]
            ], on="product_id", how="left",
        )
        .merge(
            s["sellers"][["seller_id", "seller_state", "seller_city"]],
            on="seller_id", how="left",
        )
    )
    i["interestadual"] = i["seller_state"] != i["customer_state"]
    i["rota"] = i["seller_state"].astype("string") + "->" + i["customer_state"].astype("string")
    i["furou_sla_postagem"] = i["order_id"].map(
        f.set_index("order_id")["furou_sla_postagem"]
    )
    return _bool(i, [
        "entregue", "sla_valido", "atrasado", "detrator", "interestadual",
        "periodo_parcial", "furou_sla_postagem", "flag_sem_categoria",
        "flag_frete_zero", "flag_frete_maior_que_preco",
    ])


# ------------------------------------------------------------ dimensoes
def construir_dim_clientes(f: pd.DataFrame) -> pd.DataFrame:
    """1 linha por cliente REAL (customer_unique_id) com RFM.

    customers tem 99.441 linhas (1 por pedido) para 96.096 clientes. Confundir
    os dois e o erro classico deste dataset — e inviabiliza qualquer analise
    de retencao.
    """
    ref = f["order_purchase_timestamp"].max()
    d = f.groupby("customer_unique_id").agg(
        qtd_pedidos=("order_id", "nunique"),
        receita=("valor_pago", "sum"),
        ticket_medio=("valor_pago", "mean"),
        primeira_compra=("order_purchase_timestamp", "min"),
        ultima_compra=("order_purchase_timestamp", "max"),
        nota_media=("review_score", "mean"),
        qtd_detrator=("detrator", "sum"),
        qtd_atrasado=("atrasado", "sum"),
        uf=("customer_state", "first"),
        cidade=("customer_city", "first"),
        categoria_favorita=("categoria_principal",
                            lambda s_: s_.mode().iat[0] if len(s_.mode()) else pd.NA),
    )
    d["recencia_dias"] = (ref - d["ultima_compra"]).dt.days
    d["recorrente"] = (d["qtd_pedidos"] > 1).astype("boolean")
    d["vida_dias"] = (d["ultima_compra"] - d["primeira_compra"]).dt.days
    d["sofreu_atraso"] = (d["qtd_atrasado"].fillna(0) > 0).astype("boolean")

    # RFM em quintis (R invertido: menor recencia = melhor)
    d["R"] = pd.qcut(d["recencia_dias"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    d["F"] = np.where(d["qtd_pedidos"] > 1, 5, 1)  # 96,9% compra 1x so
    d["M"] = pd.qcut(d["receita"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    d["rfm"] = d["R"].astype(str) + d["F"].astype(str) + d["M"].astype(str)
    return d.reset_index()


def construir_dim_sellers(s: dict, i: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    """Scorecard operacional por seller: volume, receita, atraso, SLA, nota."""
    val = i[i["sla_valido"].fillna(False)]
    sc = i.groupby("seller_id").agg(
        qtd_itens=("order_item_id", "size"),
        qtd_pedidos=("order_id", "nunique"),
        receita=("price", "sum"),
        receita_frete=("freight_value", "sum"),
        ticket_medio=("price", "mean"),
        qtd_categorias=("product_category_name", "nunique"),
        pct_furo_sla=("furou_sla_postagem", _pct),
        nota_media=("review_score", "mean"),
        pct_detrator=("detrator", _pct),
    )
    sc = sc.join(
        val.groupby("seller_id").agg(
            pct_atraso=("atrasado", _pct),
            handling_mediano=("t_handling", "median"),
            lead_mediano=("lead_total", "median"),
            itens_avaliados=("order_item_id", "size"),
        )
    )
    sc = sc.join(s["sellers"].set_index("seller_id")[["seller_state", "seller_city"]])

    sc["pct_receita"] = sc["receita"] / sc["receita"].sum() * 100
    sc = sc.sort_values("receita", ascending=False)
    sc["receita_acum_pct"] = sc["pct_receita"].cumsum()
    sc["decil_receita"] = pd.qcut(sc["receita"].rank(method="first"), 10,
                                  labels=range(10, 0, -1)).astype(int)

    # classificacao operacional usada pelo agente de monitoramento de seller
    sc["avaliavel"] = sc["qtd_itens"] >= SELLER_MIN_ITENS
    cond = [
        sc["avaliavel"] & (sc["pct_atraso"] >= 20),
        sc["avaliavel"] & (sc["pct_atraso"] >= 12),
        sc["avaliavel"] & (sc["pct_atraso"] >= 6),
        sc["avaliavel"],
    ]
    sc["classe_operacional"] = np.select(
        cond, ["critico", "atencao", "regular", "bom"], default="sem_volume"
    )
    return sc.reset_index()


def construir_dim_produtos(s: dict, i: pd.DataFrame) -> pd.DataFrame:
    desemp = i.groupby("product_id").agg(
        qtd_vendida=("order_item_id", "size"),
        receita=("price", "sum"),
        preco_medio=("price", "mean"),
        frete_medio=("freight_value", "mean"),
        nota_media=("review_score", "mean"),
        pct_detrator=("detrator", _pct),
        pct_atraso=("atrasado", _pct),
        qtd_sellers=("seller_id", "nunique"),
    )
    return s["products"].merge(desemp, on="product_id", how="left")


# ------------------------------------------------------------ agregados
def construir_agg_mensal(f: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby("ano_mes").agg(
        pedidos=("order_id", "size"),
        receita=("valor_pago", "sum"),
        ticket_medio=("valor_pago", "mean"),
        clientes=("customer_unique_id", "nunique"),
        itens=("qtd_itens", "sum"),
        frete=("valor_frete", "sum"),
        nota_media=("review_score", "mean"),
        pct_detrator=("detrator", _pct),
        pct_cancelado=("perdido", _pct),
        pct_furo_sla=("furou_sla_postagem", _pct),
    )
    val = f[f["sla_valido"].fillna(False)]
    g = g.join(
        val.groupby("ano_mes").agg(
            pct_atraso=("atrasado", _pct),
            lead_mediano=("lead_total", "median"),
            handling_mediano=("t_handling", "median"),
            transito_mediano=("t_transito", "median"),
            prazo_prometido_medio=("prazo_prometido", "mean"),
        )
    )
    g["periodo_parcial"] = g.index.isin(MESES_PARCIAIS)
    return g.reset_index()


def construir_agg_estado(f: pd.DataFrame, i: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby("customer_state").agg(
        pedidos=("order_id", "size"),
        receita=("valor_pago", "sum"),
        ticket_medio=("valor_pago", "mean"),
        clientes=("customer_unique_id", "nunique"),
        nota_media=("review_score", "mean"),
        pct_detrator=("detrator", _pct),
        pct_interestadual=("interestadual", _pct),
    )
    val = f[f["sla_valido"].fillna(False)]
    g = g.join(
        val.groupby("customer_state").agg(
            pct_atraso=("atrasado", _pct),
            lead_mediano=("lead_total", "median"),
            transito_mediano=("t_transito", "median"),
            atraso_medio_quando_atrasa=("atraso", lambda x: x[x > 0].mean()),
        )
    )
    g = g.join(
        i.groupby("customer_state").agg(
            frete_medio=("freight_value", "mean"),
            frete_pct_preco=("frete_pct_preco", "median"),
        )
    )
    g["sellers_locais"] = g.index.map(
        i.groupby("customer_state")["seller_id"].nunique()
    )
    return g.reset_index().rename(columns={"customer_state": "uf"})


def construir_agg_categoria(i: pd.DataFrame) -> pd.DataFrame:
    g = i.groupby("product_category_name").agg(
        itens=("order_item_id", "size"),
        pedidos=("order_id", "nunique"),
        receita=("price", "sum"),
        ticket_medio=("price", "mean"),
        frete_medio=("freight_value", "mean"),
        frete_pct_preco=("frete_pct_preco", "median"),
        nota_media=("review_score", "mean"),
        pct_detrator=("detrator", _pct),
        qtd_sellers=("seller_id", "nunique"),
        qtd_produtos=("product_id", "nunique"),
        peso_medio_g=("product_weight_g", "mean"),
        fotos_medio=("product_photos_qty", "mean"),
    )
    val = i[i["sla_valido"].fillna(False)]
    g = g.join(
        val.groupby("product_category_name").agg(
            pct_atraso=("atrasado", _pct),
            lead_mediano=("lead_total", "median"),
            handling_mediano=("t_handling", "median"),
        )
    )
    g["pct_receita"] = g["receita"] / g["receita"].sum() * 100
    g = g.join(
        i.drop_duplicates("product_category_name")
        .set_index("product_category_name")["product_category_name_english"]
    )
    return g.reset_index().sort_values("receita", ascending=False)


def construir_agg_rota(i: pd.DataFrame) -> pd.DataFrame:
    """Par UF_seller -> UF_cliente. Base para o agente de previsao de prazo."""
    val = i[i["sla_valido"].fillna(False)]
    g = val.groupby(["seller_state", "customer_state"]).agg(
        itens=("order_item_id", "size"),
        frete_medio=("freight_value", "mean"),
        lead_mediano=("lead_total", "median"),
        lead_p90=("lead_total", lambda x: x.quantile(0.9)),
        transito_mediano=("t_transito", "median"),
        pct_atraso=("atrasado", _pct),
        nota_media=("review_score", "mean"),
    ).reset_index()
    return g[g["itens"] >= 30].sort_values("itens", ascending=False)


# ------------------------------------------------------------ orquestracao
def construir() -> dict[str, pd.DataFrame]:
    s = ler_silver()
    f = construir_fct_pedidos(s)
    i = construir_fct_itens(s, f)
    return {
        "fct_pedidos": f,
        "fct_itens": i,
        "dim_clientes": construir_dim_clientes(f),
        "dim_sellers": construir_dim_sellers(s, i, f),
        "dim_produtos": construir_dim_produtos(s, i),
        "agg_mensal": construir_agg_mensal(f),
        "agg_estado": construir_agg_estado(f, i),
        "agg_categoria": construir_agg_categoria(i),
        "agg_rota": construir_agg_rota(i),
    }


def salvar(tabelas: dict[str, pd.DataFrame]) -> None:
    for nome, df in tabelas.items():
        df.to_parquet(GOLD / f"{nome}.parquet", index=False)


if __name__ == "__main__":
    t = construir()
    salvar(t)
    for nome, df in t.items():
        print(f"{nome:14s} {len(df):>9,} linhas  {len(df.columns):>3} colunas")
