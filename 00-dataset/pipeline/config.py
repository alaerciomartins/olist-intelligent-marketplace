"""Configuracao central do pipeline Olist.

Caminhos, constantes de negocio e regras de corte usadas pelas camadas
bronze -> silver -> gold.
"""
from pathlib import Path

# ---------------------------------------------------------------- caminhos
RAIZ = Path(__file__).resolve().parent.parent
BRONZE = RAIZ                      # CSVs crus ficam na raiz do dataset
SILVER = RAIZ / "data" / "silver"
GOLD = RAIZ / "data" / "gold"
RELATORIOS = RAIZ / "reports"

for _p in (SILVER, GOLD, RELATORIOS):
    _p.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- arquivos
ARQUIVOS = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "categorias": "product_category_name_translation.csv",
}

# ---------------------------------------------------------------- schema
# Colunas de data por tabela (convertidas para datetime na bronze)
DATAS = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": ["shipping_limit_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}

# CEP precisa ser string: "01037" nao pode virar 1037
DTYPES = {
    "customers": {"customer_zip_code_prefix": "string"},
    "sellers": {"seller_zip_code_prefix": "string"},
    "geolocation": {"geolocation_zip_code_prefix": "string"},
}

# Chaves primarias declaradas (validadas no relatorio de qualidade)
CHAVES = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "categorias": ["product_category_name"],
    # geolocation nao tem PK: 1 linha = 1 coordenada, nao 1 CEP
}

# ---------------------------------------------------------------- negocio
STATUS_ENTREGUE = "delivered"
STATUS_PERDIDOS = ["canceled", "unavailable"]
STATUS_TRAVADOS = ["created", "approved", "invoiced", "processing"]

# Meses com volume residual (dataset truncado nas pontas). Excluidos das
# series temporais, mantidos nas tabelas fato com flag `periodo_parcial`.
MESES_PARCIAIS = ["2016-09", "2016-10", "2016-12", "2018-09", "2018-10"]

# Faixas de atraso usadas no corte de satisfacao. O "penhasco" fica entre
# 3 e 7 dias de atraso: abaixo o cliente tolera, acima vira detrator.
FAIXAS_ATRASO = [-1e9, -10, -5, 0, 3, 7, 15, 1e9]
ROTULOS_ATRASO = [
    ">10d adiantado",
    "5-10d adiantado",
    "0-5d adiantado",
    "0-3d atraso",
    "3-7d atraso",
    "7-15d atraso",
    ">15d atraso",
]

# Percentil para winsorizacao de medias (a cauda e preservada nas colunas cruas)
P_WINSOR = 0.99

# Limiares de alerta no scorecard de seller
SELLER_MIN_ITENS = 50        # volume minimo para avaliar um seller
SELLER_ATRASO_CRITICO = 20.0  # % de atraso que caracteriza seller critico

NOTA_DETRATOR = 2            # review_score <= 2 => detrator
NOTA_PROMOTOR = 5
