"""Camada SILVER: dados limpos, deduplicados e com problemas sinalizados.

Principio adotado: **sinalizar, nao apagar**. Registros incoerentes recebem uma
coluna booleana `flag_*` e seguem na tabela; a camada gold decide se os exclui
do calculo. Isso mantem o volume auditavel (ninguem precisa confiar na palavra
do pipeline sobre quantas linhas sumiram).

As tres deduplicacoes que importam:
  1. geolocation  -> 1.000.163 coordenadas viram 19.015 CEPs (join sem isso
                     multiplica qualquer tabela por ~53)
  2. reviews      -> 814 review_id duplicados e 551 pedidos com mais de uma
                     avaliacao; fica a mais recente
  3. customers    -> a tabela tem 1 linha por PEDIDO, nao por cliente;
                     `customer_unique_id` e a chave real de pessoa
"""
import unicodedata

import numpy as np
import pandas as pd

import bronze
from config import SILVER, STATUS_ENTREGUE


# ---------------------------------------------------------------- utilidades
def normalizar_texto(s: pd.Series) -> pd.Series:
    """Minusculas, sem acento, sem espaco duplicado. Para cidade/categoria."""
    out = s.astype("string").str.strip().str.lower()
    # remove acentos via decomposicao unicode
    out = out.map(
        lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()
        if pd.notna(x)
        else x
    )
    return out.str.replace(r"\s+", " ", regex=True).replace("", pd.NA)


def dias(fim: pd.Series, inicio: pd.Series) -> pd.Series:
    """Diferenca em dias fracionarios entre duas colunas datetime."""
    return (fim - inicio).dt.total_seconds() / 86400


# ---------------------------------------------------------------- tabelas
def tratar_geolocation(df: pd.DataFrame) -> pd.DataFrame:
    """Colapsa coordenadas em 1 linha por CEP.

    Usa mediana de lat/lng (robusta a coordenadas erradas) e a cidade mais
    frequente do CEP. Tambem descarta coordenadas fora do bounding box do
    Brasil, que existem no arquivo original.
    """
    df = df.copy()
    df["geolocation_city"] = normalizar_texto(df["geolocation_city"])
    df["geolocation_state"] = df["geolocation_state"].astype("string").str.upper()

    # bounding box aproximado do Brasil
    dentro = (
        df.geolocation_lat.between(-34.0, 5.3)
        & df.geolocation_lng.between(-74.0, -34.8)
    )
    n_fora = int((~dentro).sum())
    df = df[dentro]

    agg = (
        df.groupby("geolocation_zip_code_prefix")
        .agg(
            lat=("geolocation_lat", "median"),
            lng=("geolocation_lng", "median"),
            cidade=("geolocation_city", lambda s: s.mode().iat[0] if len(s.mode()) else pd.NA),
            uf=("geolocation_state", lambda s: s.mode().iat[0] if len(s.mode()) else pd.NA),
            n_coordenadas=("geolocation_lat", "size"),
        )
        .reset_index()
        .rename(columns={"geolocation_zip_code_prefix": "cep_prefixo"})
    )
    agg.attrs["coordenadas_fora_do_brasil"] = n_fora
    return agg


def tratar_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza cidade/UF. Mantem o grao original (1 linha por pedido)."""
    df = df.copy()
    df["customer_city"] = normalizar_texto(df["customer_city"])
    df["customer_state"] = df["customer_state"].astype("string").str.upper()
    return df.rename(columns={"customer_zip_code_prefix": "cep_prefixo"})


def tratar_sellers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["seller_city"] = normalizar_texto(df["seller_city"])
    df["seller_state"] = df["seller_state"].astype("string").str.upper()
    return df.rename(columns={"seller_zip_code_prefix": "cep_prefixo"})


def tratar_products(df: pd.DataFrame, categorias: pd.DataFrame) -> pd.DataFrame:
    """Traduz categorias, preenche as 610 sem categoria e deriva volume/densidade."""
    df = df.copy()
    # o arquivo original tem dois typos no header: 'lenght' em vez de 'length'
    df = df.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )
    df["product_category_name"] = normalizar_texto(df["product_category_name"])

    cat = categorias.copy()
    cat["product_category_name"] = normalizar_texto(cat["product_category_name"])
    df = df.merge(cat, on="product_category_name", how="left")

    df["flag_sem_categoria"] = df["product_category_name"].isna()
    df["product_category_name"] = df["product_category_name"].fillna("desconhecida")
    # pc_gamer e portateis_cozinha... existem em products mas nao no de-para
    df["flag_sem_traducao"] = (
        df["product_category_name_english"].isna() & ~df["flag_sem_categoria"]
    )
    df["product_category_name_english"] = df["product_category_name_english"].fillna(
        df["product_category_name"]
    )

    dims = ["product_length_cm", "product_height_cm", "product_width_cm"]
    df["flag_sem_dimensao"] = df[dims + ["product_weight_g"]].isna().any(axis=1)
    df["volume_cm3"] = df[dims].prod(axis=1)
    # peso cubado (padrao de frete aereo no Brasil: /6000)
    df["peso_cubado_g"] = df["volume_cm3"] / 6000 * 1000
    df["densidade_g_cm3"] = df["product_weight_g"] / df["volume_cm3"].replace(0, np.nan)
    return df


def tratar_orders(df: pd.DataFrame) -> pd.DataFrame:
    """Deriva as metricas de SLA e sinaliza as incoerencias temporais.

    A decomposicao do lead time em aprovacao / handling / transito e o que
    permite atribuir responsabilidade: ~74% do tempo total e transito
    (transportadora) e ~22% e handling (seller).
    """
    df = df.copy()
    df["order_status"] = df["order_status"].astype("string").str.lower()

    p = df["order_purchase_timestamp"]
    a = df["order_approved_at"]
    c = df["order_delivered_carrier_date"]
    e = df["order_delivered_customer_date"]
    prev = df["order_estimated_delivery_date"]

    df["lead_total"] = dias(e, p)          # compra -> porta do cliente
    df["t_aprovacao"] = dias(a, p)         # compra -> pagamento aprovado
    df["t_handling"] = dias(c, a)          # aprovado -> postado (seller)
    df["t_transito"] = dias(e, c)          # postado -> entregue (transportadora)
    df["atraso"] = dias(e, prev)           # positivo = atrasou
    df["prazo_prometido"] = dias(prev, p)  # colchao oferecido ao cliente
    df["atrasado"] = df["atraso"] > 0

    # --- incoerencias temporais (sinalizadas, nao corrigidas) ---------------
    entregue = df["order_status"] == STATUS_ENTREGUE
    df["flag_entregue_sem_data"] = entregue & e.isna()
    df["flag_data_sem_entregue"] = ~entregue & e.notna()
    df["flag_handling_negativo"] = df["t_handling"] < 0   # carrier antes de aprovar
    df["flag_transito_negativo"] = df["t_transito"] < 0   # cliente antes do carrier
    df["flag_sem_aprovacao"] = entregue & a.isna()
    df["flag_temporal"] = df[
        [
            "flag_entregue_sem_data",
            "flag_data_sem_entregue",
            "flag_handling_negativo",
            "flag_transito_negativo",
        ]
    ].any(axis=1)

    # elegivel para analise de SLA: entregue, com data, sem incoerencia
    df["sla_valido"] = entregue & e.notna() & ~df["flag_temporal"]

    df["ano_mes"] = p.dt.to_period("M").astype("string")
    df["ano"] = p.dt.year
    df["dia_semana"] = p.dt.dayofweek          # 0 = segunda
    df["hora_compra"] = p.dt.hour
    return df


def tratar_order_items(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["valor_item"] = df["price"] + df["freight_value"]
    df["frete_pct_preco"] = df["freight_value"] / df["price"].replace(0, np.nan) * 100
    df["flag_frete_zero"] = df["freight_value"] == 0
    df["flag_frete_maior_que_preco"] = df["freight_value"] > df["price"]
    return df


def tratar_payments(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["payment_type"] = df["payment_type"].astype("string").str.lower()
    df["flag_valor_invalido"] = df["payment_value"] <= 0
    df["flag_tipo_invalido"] = df["payment_type"] == "not_defined"
    df["flag_parcela_invalida"] = df["payment_installments"] == 0
    df["flag_invalido"] = df[
        ["flag_valor_invalido", "flag_tipo_invalido", "flag_parcela_invalida"]
    ].any(axis=1)
    return df


def tratar_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Deduplica para 1 avaliacao por pedido (a mais recente) e mede o SLA de resposta."""
    df = df.copy()
    df["t_resposta"] = dias(df["review_answer_timestamp"], df["review_creation_date"])
    df["tem_comentario"] = df["review_comment_message"].notna()
    df["tem_titulo"] = df["review_comment_title"].notna()
    df["len_comentario"] = (
        df["review_comment_message"].astype("string").str.len().fillna(0).astype(int)
    )
    df["detrator"] = df["review_score"] <= 2
    df["promotor"] = df["review_score"] == 5

    # mantem a avaliacao mais recente de cada pedido
    df = df.sort_values("review_answer_timestamp")
    df["flag_review_duplicado"] = df.duplicated("order_id", keep="last")
    dedup = df[~df["flag_review_duplicado"]].copy()
    dedup.attrs["reviews_descartados"] = int(df["flag_review_duplicado"].sum())
    return dedup


# ---------------------------------------------------------------- orquestracao
def construir() -> dict[str, pd.DataFrame]:
    b = bronze.carregar_todas()
    s = {
        "geolocation": tratar_geolocation(b["geolocation"]),
        "customers": tratar_customers(b["customers"]),
        "sellers": tratar_sellers(b["sellers"]),
        "products": tratar_products(b["products"], b["categorias"]),
        "orders": tratar_orders(b["orders"]),
        "order_items": tratar_order_items(b["order_items"]),
        "payments": tratar_payments(b["payments"]),
        "reviews": tratar_reviews(b["reviews"]),
    }

    # enriquece cliente e seller com coordenadas (left join: 278 CEPs de cliente
    # e 7 de seller nao existem na geolocation)
    geo = s["geolocation"][["cep_prefixo", "lat", "lng"]]
    s["customers"] = s["customers"].merge(geo, on="cep_prefixo", how="left")
    s["sellers"] = s["sellers"].merge(
        geo.rename(columns={"lat": "lat_seller", "lng": "lng_seller"}),
        on="cep_prefixo",
        how="left",
    )
    return s


def salvar(tabelas: dict[str, pd.DataFrame]) -> None:
    for nome, df in tabelas.items():
        df.to_parquet(SILVER / f"{nome}.parquet", index=False)


if __name__ == "__main__":
    t = construir()
    salvar(t)
    for nome, df in t.items():
        print(f"{nome:14s} {len(df):>9,} linhas  {len(df.columns):>2} colunas")
