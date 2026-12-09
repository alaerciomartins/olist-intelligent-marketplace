"""Gera os dados do painel "O que o dataset esta nos dizendo?".

Publico-alvo do painel: pessoas que nunca abriram um dataset. Por isso este
script produz duas coisas que o export do relatorio executivo nao produzia:

  1. FICHAS DOS ARQUIVOS — o que cada um dos 9 CSVs contem, quantos registros
     tem de verdade, o que significa cada coluna em portugues do dia a dia e
     2 linhas reais de exemplo.
  2. DISTRIBUICOES, nao so medias — um publico nao tecnico entende melhor
     "a maioria chega entre 5 e 10 dias" do que "a media e 12,6 dias".

    python exportar_painel.py

Saida: ../painel/assets/painel.js  (e painel.json, para leitura humana)
"""
import json
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
DATASET = AQUI.parent.parent / "00-dataset"
GOLD = DATASET / "data" / "gold"
SILVER = DATASET / "data" / "silver"
RELATORIOS = DATASET / "reports"
SAIDA = AQUI.parent / "painel" / "assets" / "painel.json"


def j(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return None if pd.isna(o) else round(float(o), 4)
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m-%d")
    if o is None or (isinstance(o, float) and pd.isna(o)):
        return None
    return o


def registros(df):
    return [{k: j(v) for k, v in linha.items()} for linha in df.to_dict("records")]


def encurtar(v, n=10):
    """IDs do dataset tem 32 caracteres. Numa tabela de exemplo isso vira ruido."""
    s = str(v)
    return s[:n] + "…" if len(s) > n + 1 else s


def titulo_categoria(nome):
    """beleza_saude -> Beleza e saude."""
    if not isinstance(nome, str):
        return "Sem categoria"
    t = nome.replace("_e_", "_&_").replace("_", " ").strip()
    t = t.replace(" & ", " e ")
    return t[:1].upper() + t[1:]


# ===================================================================== CARGA
print("lendo...")
pedidos = pd.read_parquet(GOLD / "fct_pedidos.parquet")
itens = pd.read_parquet(GOLD / "fct_itens.parquet")
clientes = pd.read_parquet(GOLD / "dim_clientes.parquet")
produtos = pd.read_parquet(GOLD / "dim_produtos.parquet")

with open(RELATORIOS / "insights.json", encoding="utf-8") as f:
    insights = json.load(f)
with open(RELATORIOS / "dados_visaogeral.json", encoding="utf-8") as f:
    visao = json.load(f)

k = insights["kpis"]
sla = pedidos[pedidos["sla_valido"]].copy()
entregues = pedidos[pedidos["entregue"]]


# ========================================================= 1. FICHAS DOS CSVs
# Cada ficha responde, em ordem: o que e isso, de que tamanho, o que tem
# dentro, e como e uma linha de verdade.
print("montando fichas dos arquivos...")

DESCRICOES = {
    "olist_orders_dataset.csv": {
        "apelido": "Pedidos",
        "oque": "A lista de todas as compras. Uma linha por pedido, com o status "
                "e as cinco datas que marcam a viagem do pedido: quando foi "
                "comprado, quando o pagamento foi aprovado, quando saiu para a "
                "transportadora, quando chegou ao cliente e qual data havia sido "
                "prometida.",
        "papel": "É o arquivo central. Quase toda análise começa aqui.",
        "colunas": {
            "order_id": "Código do pedido — é a chave que liga este arquivo a quase todos os outros",
            "customer_id": "Código de quem comprou (atenção: é por pedido, não por pessoa)",
            "order_status": "Situação do pedido: entregue, enviado, cancelado, etc.",
            "order_purchase_timestamp": "Data e hora da compra",
            "order_approved_at": "Quando o pagamento foi aprovado",
            "order_delivered_carrier_date": "Quando o vendedor entregou à transportadora",
            "order_delivered_customer_date": "Quando o produto chegou na mão do cliente",
            "order_estimated_delivery_date": "A data que foi prometida ao cliente",
        },
    },
    "olist_order_items_dataset.csv": {
        "apelido": "Itens dos pedidos",
        "oque": "O que foi comprado dentro de cada pedido. Um pedido com três "
                "produtos aparece aqui em três linhas. Traz o preço de cada item "
                "e o frete cobrado por ele.",
        "papel": "É onde está o dinheiro e onde se descobre qual vendedor atendeu cada item.",
        "colunas": {
            "order_id": "Código do pedido ao qual este item pertence",
            "order_item_id": "Numeração do item dentro do pedido (1, 2, 3…)",
            "product_id": "Código do produto comprado",
            "seller_id": "Código do vendedor que vendeu este item",
            "shipping_limit_date": "Prazo-limite combinado para o vendedor postar",
            "price": "Preço do produto",
            "freight_value": "Frete cobrado por este item",
        },
    },
    "olist_order_reviews_dataset.csv": {
        "apelido": "Avaliações",
        "oque": "A nota de 1 a 5 que o cliente deu, e o comentário que ele "
                "escreveu — quando escreveu. A maioria não escreve nada.",
        "papel": "É a única voz do cliente no dataset inteiro.",
        "colunas": {
            "review_id": "Código da avaliação",
            "order_id": "Pedido que está sendo avaliado",
            "review_score": "A nota, de 1 a 5",
            "review_comment_title": "Título do comentário (quase sempre vazio)",
            "review_comment_message": "O texto escrito pelo cliente",
            "review_creation_date": "Quando a pesquisa foi enviada ao cliente",
            "review_answer_timestamp": "Quando o cliente respondeu",
        },
    },
    "olist_customers_dataset.csv": {
        "apelido": "Clientes",
        "oque": "Quem comprou e onde mora (cidade, estado e os primeiros "
                "dígitos do CEP). Os dados são anonimizados — não há nome, "
                "e-mail nem endereço completo.",
        "papel": "Liga o pedido a uma região do país.",
        "colunas": {
            "customer_id": "Código do cliente NAQUELE pedido",
            "customer_unique_id": "Código da PESSOA — é este que se repete quando alguém compra de novo",
            "customer_zip_code_prefix": "Os 5 primeiros dígitos do CEP",
            "customer_city": "Cidade",
            "customer_state": "Estado (UF)",
        },
    },
    "olist_sellers_dataset.csv": {
        "apelido": "Vendedores",
        "oque": "Os lojistas que vendem pela plataforma, e de onde eles "
                "despacham os produtos.",
        "papel": "Permite medir o desempenho de cada vendedor e a distância até o cliente.",
        "colunas": {
            "seller_id": "Código do vendedor",
            "seller_zip_code_prefix": "Os 5 primeiros dígitos do CEP de onde ele despacha",
            "seller_city": "Cidade do vendedor",
            "seller_state": "Estado do vendedor",
        },
    },
    "olist_products_dataset.csv": {
        "apelido": "Produtos",
        "oque": "O catálogo: categoria, peso, dimensões e quantas fotos o "
                "anúncio tem. Não traz nome nem descrição do produto.",
        "papel": "Permite analisar por categoria e entender o peso no cálculo do frete.",
        "colunas": {
            "product_id": "Código do produto",
            "product_category_name": "Categoria, em português",
            "product_name_lenght": "Quantos caracteres tem o título do anúncio",
            "product_description_lenght": "Quantos caracteres tem a descrição",
            "product_photos_qty": "Quantas fotos o anúncio tem",
            "product_weight_g": "Peso em gramas",
            "product_length_cm": "Comprimento em centímetros",
            "product_height_cm": "Altura em centímetros",
            "product_width_cm": "Largura em centímetros",
        },
    },
    "olist_order_payments_dataset.csv": {
        "apelido": "Pagamentos",
        "oque": "Como cada pedido foi pago: cartão, boleto, voucher ou débito, "
                "em quantas parcelas e qual valor. Um mesmo pedido pode ter mais "
                "de uma forma de pagamento.",
        "papel": "É a fonte do valor real pago — mais confiável que somar os itens.",
        "colunas": {
            "order_id": "Pedido pago",
            "payment_sequential": "Numeração, quando o pedido foi pago de várias formas",
            "payment_type": "Cartão de crédito, boleto, voucher ou cartão de débito",
            "payment_installments": "Número de parcelas",
            "payment_value": "Valor desta parcela de pagamento",
        },
    },
    "olist_geolocation_dataset.csv": {
        "apelido": "Geolocalização",
        "oque": "Latitude e longitude de prefixos de CEP do Brasil inteiro. "
                "É o maior arquivo do conjunto e o mais problemático: tem várias "
                "coordenadas para o mesmo CEP.",
        "papel": "Serve para calcular distância — mas exige tratamento antes de usar.",
        "colunas": {
            "geolocation_zip_code_prefix": "Os 5 primeiros dígitos do CEP",
            "geolocation_lat": "Latitude",
            "geolocation_lng": "Longitude",
            "geolocation_city": "Cidade",
            "geolocation_state": "Estado",
        },
    },
    "product_category_name_translation.csv": {
        "apelido": "Tradução de categorias",
        "oque": "Uma tabelinha que traduz o nome de cada categoria do português "
                "para o inglês. É o menor arquivo do conjunto.",
        "papel": "Só serve para apresentar os nomes de categoria em inglês.",
        "colunas": {
            "product_category_name": "Nome da categoria em português",
            "product_category_name_english": "Nome da categoria em inglês",
        },
    },
}

ORDEM = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_geolocation_dataset.csv",
    "product_category_name_translation.csv",
]

fichas = []
for arquivo in ORDEM:
    caminho = DATASET / arquivo
    df = pd.read_csv(caminho)
    linhas_texto = sum(1 for _ in open(caminho, encoding="utf-8")) - 1

    amostra = df.head(2).copy()
    for c in amostra.columns:
        if amostra[c].dtype == object:
            amostra[c] = amostra[c].map(lambda v: encurtar(v, 14) if pd.notna(v) else "—")

    d = DESCRICOES[arquivo]
    fichas.append({
        "arquivo": arquivo,
        "apelido": d["apelido"],
        "oque": d["oque"],
        "papel": d["papel"],
        "registros": j(len(df)),
        "linhas_texto": j(linhas_texto),
        "colunas": j(len(df.columns)),
        "tamanho_mb": j(caminho.stat().st_size / 1024 / 1024),
        "campos": [{"nome": c, "desc": d["colunas"].get(c, "")} for c in df.columns],
        "amostra": registros(amostra),
        # Quanto de cada coluna vem vazio: um publico nao tecnico precisa ver
        # que "dado faltando" e normal, nao defeito.
        "vazios": {c: j(df[c].isna().mean() * 100) for c in df.columns
                   if df[c].isna().any()},
    })
    print(f"  {arquivo:45} {len(df):>9,} registros")

# A diferenca entre linha de texto e registro so existe em avaliacoes, porque
# o comentario do cliente pode ter quebra de linha. Vale destacar no painel.
ficha_reviews = next(f for f in fichas if "reviews" in f["arquivo"])
ficha_reviews["pegadinha_linhas"] = {
    "linhas_texto": ficha_reviews["linhas_texto"],
    "registros": ficha_reviews["registros"],
    "diferenca": ficha_reviews["linhas_texto"] - ficha_reviews["registros"],
}


# ================================================== 2. COMO OS ARQUIVOS SE LIGAM
ligacoes = [
    {"de": "Pedidos", "para": "Clientes", "chave": "customer_id", "tipo": "1 para 1",
     "leitura": "cada pedido tem um comprador"},
    {"de": "Pedidos", "para": "Itens dos pedidos", "chave": "order_id", "tipo": "1 para muitos",
     "leitura": "um pedido pode ter vários produtos"},
    {"de": "Pedidos", "para": "Pagamentos", "chave": "order_id", "tipo": "1 para muitos",
     "leitura": "um pedido pode ser pago de várias formas"},
    {"de": "Pedidos", "para": "Avaliações", "chave": "order_id", "tipo": "1 para 1",
     "leitura": "cada pedido recebe uma avaliação"},
    {"de": "Itens dos pedidos", "para": "Produtos", "chave": "product_id", "tipo": "muitos para 1",
     "leitura": "o mesmo produto é vendido muitas vezes"},
    {"de": "Itens dos pedidos", "para": "Vendedores", "chave": "seller_id", "tipo": "muitos para 1",
     "leitura": "o mesmo vendedor atende muitos itens"},
    {"de": "Produtos", "para": "Tradução de categorias", "chave": "product_category_name",
     "tipo": "muitos para 1", "leitura": "vários produtos na mesma categoria"},
    {"de": "Clientes", "para": "Geolocalização", "chave": "zip_code_prefix", "tipo": "problemático",
     "leitura": "o CEP se repete muitas vezes no arquivo de coordenadas"},
]


# ============================================== 3. OS NUMEROS GERAIS
print("calculando respostas...")

geral = {
    "pedidos": j(k["pedidos"]),
    "clientes": j(k["clientes"]),
    "linhas_clientes": j(insights["qualidade"]["bronze"]["volumes"]["customers"]),
    "vendedores": j(k["sellers"]),
    "produtos": j(k["produtos"]),
    "itens": j(insights["qualidade"]["bronze"]["volumes"]["order_items"]),
    "avaliacoes": j(insights["atendimento"]["reviews_total"]),
    "categorias": j(visao["cartoes"]["categorias"]),
    "cidades": j(visao["cartoes"]["cidades"]),
    "estados": j(visao["cartoes"]["estados"]),
    "receita": j(k["receita_total"]),
    "ticket_medio": j(k["ticket_medio"]),
    "inicio": k["periodo_inicio"],
    "fim": k["periodo_fim"],
    "meses": j(visao["cartoes"]["meses"]),
    "linhas_totais": j(sum(f["registros"] for f in fichas)),
    "arquivos": len(fichas),
}


# ---------------------------------------------------- linha do tempo completa
mensal = (pedidos.assign(ano_mes=pedidos["order_purchase_timestamp"].dt.to_period("M").astype(str))
          .groupby("ano_mes")
          .agg(pedidos=("order_id", "count"), receita=("valor_pago", "sum"))
          .reset_index())
parciais = set(insights["qualidade"]["silver_gold"]["meses_parciais_excluidos"])
mensal["parcial"] = mensal["ano_mes"].isin(parciais)
linha_tempo = registros(mensal)


# ------------------------------------------------------------------ categorias
cat = (itens.dropna(subset=["product_category_name"])
       .groupby("product_category_name")
       .agg(itens=("order_id", "count"), receita=("valor_item", "sum"))
       .reset_index()
       .rename(columns={"product_category_name": "categoria"}))
notas_cat = (pedidos.dropna(subset=["categoria_principal", "review_score"])
             .groupby("categoria_principal")
             .agg(nota=("review_score", "mean"),
                  prazo=("lead_total", "median"),
                  atraso=("atrasado", "mean"))
             .reset_index()
             .rename(columns={"categoria_principal": "categoria"}))
cat = cat.merge(notas_cat, on="categoria", how="left")
cat["rotulo"] = cat["categoria"].map(titulo_categoria)
cat["atraso"] = cat["atraso"] * 100
cat["pct_itens"] = cat["itens"] / cat["itens"].sum() * 100
categorias = registros(cat.sort_values("itens", ascending=False))


# -------------------------------------------------------- quanto as pessoas gastam
faixas_preco = [(0, 50, "até R$ 50"), (50, 100, "R$ 50 a 100"), (100, 200, "R$ 100 a 200"),
                (200, 500, "R$ 200 a 500"), (500, 10**9, "acima de R$ 500")]
dist_preco = []
for lo, hi, rot in faixas_preco:
    m = (pedidos["valor_pago"] > lo) & (pedidos["valor_pago"] <= hi)
    dist_preco.append({"faixa": rot, "pedidos": j(int(m.sum())),
                       "pct": j(m.mean() * 100)})

pagamento = {
    "tipos": visao["pagamento"]["tipos"],
    "parcelas": visao["pagamento"]["parcelas"],
    "um_item_pct": j(visao["clientes"]["pct_um_item"]),
    "tamanho_pedido": visao["clientes"]["tamanho_pedido"],
}


# ------------------------------------------------------------------- geografia
estados = insights["estados"]
origem = (itens.groupby("seller_state").size().reset_index(name="itens")
          .sort_values("itens", ascending=False))
origem["pct"] = origem["itens"] / origem["itens"].sum() * 100
geografia = {
    "destino": estados,
    "origem": registros(origem.head(8)),
    "interestadual_pct": j(k["pct_interestadual"]),
    "sellers_sp_pct": j(k["sellers_sp_pct"]),
    "clientes_sp_pct": j(k["clientes_sp_pct"]),
    "top_cidades": visao["clientes"]["top_cidades"],
}


# -------------------------------------------------------------------- recompra
rec = insights["recorrencia"]
recompra = {
    "distribuicao": [{"pedidos": int(n), "clientes": j(q)} for n, q in sorted(rec.items(), key=lambda x: int(x[0]))],
    "taxa": j(k["taxa_recompra"]),
    "recorrentes": j(k["clientes_recorrentes"]),
    "uma_vez": j(rec.get("1", 0)),
}


# ------------------------------------------------- quanto tempo demora (histograma)
# Distribuicao, nao media: "a maioria chega em 5 a 10 dias" comunica muito mais
# do que "a media e 12,6 dias", sobretudo com uma cauda longa como esta.
bins = [0, 3, 5, 7, 10, 15, 20, 30, 10**6]
rotulos = ["até 3 dias", "3 a 5", "5 a 7", "7 a 10", "10 a 15", "15 a 20", "20 a 30", "mais de 30"]
h = pd.cut(sla["lead_total"], bins=bins, labels=rotulos, right=True)
dist_prazo = (h.value_counts().reindex(rotulos).reset_index())
dist_prazo.columns = ["faixa", "pedidos"]
dist_prazo["pct"] = dist_prazo["pedidos"] / dist_prazo["pedidos"].sum() * 100

tempo = {
    "distribuicao": registros(dist_prazo),
    "mediana": j(sla["lead_total"].median()),
    "media": j(sla["lead_total"].mean()),
    "p90": j(sla["lead_total"].quantile(0.90)),
    "maximo": j(sla["lead_total"].max()),
    "metade_ate": j(sla["lead_total"].median()),
}


# ------------------------------------------------------------------------ SLA
no_prazo = (sla["atraso"] <= 0).sum()
atrasados = (sla["atraso"] > 0).sum()
sla_dados = {
    "avaliados": j(len(sla)),
    "no_prazo": j(int(no_prazo)),
    "atrasados": j(int(atrasados)),
    "pct_no_prazo": j(no_prazo / len(sla) * 100),
    "pct_atrasado": j(atrasados / len(sla) * 100),
    "prazo_prometido_medio": j(k["prazo_prometido_medio"]),
    "entrega_real_media": j(k["lead_medio"]),
    "folga_media": j(k["folga_media"]),
    "atraso_medio_quando_atrasa": j(k["atraso_medio_quando_atrasa"]),
    "decomposicao": [
        {"etapa": "Aprovação do pagamento", "dias": j(k["decomposicao_lead"]["aprovacao"]),
         "pct": j(k["decomposicao_lead_pct"]["aprovacao"]), "quem": "Financeiro"},
        {"etapa": "Vendedor separa e posta", "dias": j(k["decomposicao_lead"]["handling"]),
         "pct": j(k["decomposicao_lead_pct"]["handling"]), "quem": "Vendedor"},
        {"etapa": "Transportadora leva até você", "dias": j(k["decomposicao_lead"]["transito"]),
         "pct": j(k["decomposicao_lead_pct"]["transito"]), "quem": "Transportadora"},
    ],
}


# ----------------------------------------------------------------- satisfação
notas = visao["avaliacoes"]["distribuicao"]
com_texto = pedidos.dropna(subset=["review_score"])
por_nota_texto = (com_texto.groupby("review_score")
                  .agg(total=("order_id", "count"), com_comentario=("tem_comentario", "sum"))
                  .reset_index())
por_nota_texto["pct_comenta"] = por_nota_texto["com_comentario"] / por_nota_texto["total"] * 100

satisfacao = {
    "distribuicao": notas,
    "media": j(k["nota_media"]),
    "pct_5": j(visao["avaliacoes"]["pct_5"]),
    "pct_1": j(visao["avaliacoes"]["pct_1"]),
    "pct_detrator": j(k["pct_detrator"]),
    "com_comentario": j(visao["avaliacoes"]["com_comentario"]),
    "pct_com_comentario": j(visao["avaliacoes"]["pct_com_comentario"]),
    "negativos_com_texto": j(visao["avaliacoes"]["negativos_com_texto"]),
    "por_nota": registros(por_nota_texto),
    "tamanho_medio_comentario": j(insights["atendimento"]["len_medio_comentario"]),
}


# ------------------------------------------------------- o atraso e a nota
penhasco = insights["penhasco_atraso"]

# Forma mais direta para publico leigo: nota media de quem recebeu no prazo
# contra nota media de quem recebeu atrasado.
n_prazo = sla[sla["atraso"] <= 0]["review_score"].mean()
n_atraso = sla[sla["atraso"] > 0]["review_score"].mean()
impacto = {
    "nota_no_prazo": j(n_prazo),
    "nota_atrasado": j(n_atraso),
    "queda": j(n_prazo - n_atraso),
    "detrator_no_prazo": j(sla[sla["atraso"] <= 0]["detrator"].mean() * 100),
    "detrator_atrasado": j(sla[sla["atraso"] > 0]["detrator"].mean() * 100),
    "penhasco": penhasco,
}


# ----------------------------------------------------------------- status
status = insights["status"]
nota_status = insights["nota_por_status"]


# ================================================================ 4. O FUNIL
# De 100 pedidos que entram, quantos chegam bem ao fim. Cada etapa usa a
# evidencia mais direta disponivel (a data daquele evento existe ou nao),
# em vez do campo de status — que, como a secao de metodo mostra, as vezes
# discorda das datas.
print("montando funil...")

n_total = len(pedidos)
etapas_funil = [
    ("Pedido feito", n_total,
     "o cliente fechou a compra"),
    ("Pagamento aprovado", int(pedidos["order_approved_at"].notna().sum()),
     "a operadora confirmou o pagamento"),
    ("Saiu para a transportadora", int(pedidos["order_delivered_carrier_date"].notna().sum()),
     "o vendedor separou e despachou"),
    ("Entregue ao cliente", int(pedidos["order_delivered_customer_date"].notna().sum()),
     "o produto chegou à porta"),
    ("Chegou dentro do prazo", int((pedidos["sla_valido"] & (pedidos["atraso"] <= 0)).sum()),
     "chegou até a data prometida"),
    ("Cliente avaliou com 4 ou 5", int((pedidos["sla_valido"] & (pedidos["atraso"] <= 0)
                                        & (pedidos["review_score"] >= 4)).sum()),
     "chegou no prazo e o cliente gostou"),
]

funil = []
anterior = None
for rot, qtd, desc in etapas_funil:
    funil.append({
        "etapa": rot,
        "descricao": desc,
        "pedidos": j(qtd),
        "pct": j(qtd / n_total * 100),
        "perda": j(0 if anterior is None else anterior - qtd),
        "perda_pct": j(0 if anterior is None else (anterior - qtd) / n_total * 100),
    })
    anterior = qtd


# ================================================================= 5. O MAPA
# O contorno do Brasil não vem de nenhum arquivo de geometria: ele emerge dos
# próprios pedidos. Cada ponto é uma célula da grade onde houve compra ou
# vendedor, o que mantém o painel autossuficiente (sem mapa externo) e é mais
# honesto — o mapa mostra onde a Olist de fato opera, não o país inteiro.
print("montando mapa...")


def grade(df, lat, lng, passo, extras=None, minimo=1):
    d = df.dropna(subset=[lat, lng]).copy()
    d["_la"] = (d[lat] / passo).round() * passo
    d["_ln"] = (d[lng] / passo).round() * passo
    agg = {"n": (lat, "size")}
    if extras:
        agg.update(extras)
    g = d.groupby(["_la", "_ln"]).agg(**agg).reset_index()
    g = g[g["n"] >= minimo]
    return g.rename(columns={"_la": "lat", "_ln": "lng"})


# Clientes: grade fina, para o contorno aparecer bem.
clientes_mapa = grade(pedidos, "lat", "lng", 0.5)

# Vendedores: mesma grade, para as duas metades serem comparáveis.
sellers_silver = pd.read_parquet(SILVER / "sellers.parquet")
itens_seller = itens.groupby("seller_id").size().rename("itens").reset_index()
sel_geo = sellers_silver.merge(itens_seller, on="seller_id", how="left")
sel_geo["itens"] = sel_geo["itens"].fillna(0)
vendedores_mapa = grade(sel_geo, "lat_seller", "lng_seller", 0.5,
                        extras={"itens": ("itens", "sum")})

# Atraso: grade mais grossa e volume mínimo, senão uma célula com 3 pedidos
# e 1 atraso pinta 33% e domina visualmente o mapa inteiro.
atraso_mapa = grade(sla, "lat", "lng", 1.0,
                    extras={"atraso": ("atrasado", "mean"),
                            "lead": ("lead_total", "median")},
                    minimo=40)
atraso_mapa["atraso"] = atraso_mapa["atraso"] * 100

# Rótulos de UF: posicionados no centro de massa dos próprios pedidos.
centroides = (pedidos.dropna(subset=["lat", "lng"])
              .groupby("customer_state")
              .agg(lat=("lat", "median"), lng=("lng", "median"), n=("order_id", "size"))
              .reset_index()
              .sort_values("n", ascending=False))

mapa = {
    "clientes": registros(clientes_mapa),
    "vendedores": registros(vendedores_mapa),
    "atraso": registros(atraso_mapa),
    "ufs": registros(centroides.head(14)),
    "limites": {
        "lat_min": j(min(clientes_mapa["lat"].min(), vendedores_mapa["lat"].min())),
        "lat_max": j(max(clientes_mapa["lat"].max(), vendedores_mapa["lat"].max())),
        "lng_min": j(min(clientes_mapa["lng"].min(), vendedores_mapa["lng"].min())),
        "lng_max": j(max(clientes_mapa["lng"].max(), vendedores_mapa["lng"].max())),
    },
    "cobertura_clientes": j(pedidos[["lat", "lng"]].notna().all(axis=1).mean() * 100),
    "cobertura_vendedores": j(sellers_silver[["lat_seller", "lng_seller"]].notna().all(axis=1).mean() * 100),
}


# ====================================================== 6. A MARGEM DO PRAZO
# A Olist embute folga no prazo prometido. A pergunta que ninguém fez: essa
# folga é distribuída onde ela é necessária?
print("calculando a margem do prazo...")

m = (sla.groupby("customer_state")
     .agg(n=("order_id", "size"),
          prometido=("prazo_prometido", "mean"),
          real=("lead_total", "mean"),
          atraso=("atrasado", "mean"),
          nota=("review_score", "mean"))
     .reset_index())
m = m[m["n"] >= 300].copy()
m["folga"] = m["prometido"] - m["real"]
m["folga_rel"] = m["folga"] / m["real"] * 100
m["atraso"] = m["atraso"] * 100
m = m.sort_values("folga_rel", ascending=False)

corr = m["folga_rel"].corr(m["atraso"])
mais_folga = m.iloc[0]
menos_folga = m.iloc[-1]

margem = {
    "ufs": registros(m),
    "correlacao": j(corr),
    "uf_mais_folga": {k: j(v) for k, v in mais_folga.items()},
    "uf_menos_folga": {k: j(v) for k, v in menos_folga.items()},
    "razao_folga": j(mais_folga["folga_rel"] / menos_folga["folga_rel"]),
    "razao_atraso": j(menos_folga["atraso"] / mais_folga["atraso"]),
    # A promessa acompanha a distância (correlação alta), mas a margem não.
    # São duas coisas diferentes, e é essa distinção que faz o achado.
    "corr_prometido_real": j(m["prometido"].corr(m["real"])),
}


# =========================================================== 7. MONTAGEM
dados = {
    "gerado_em": pd.Timestamp.now().strftime("%d/%m/%Y"),
    "fichas": fichas,
    "ligacoes": ligacoes,
    "geral": geral,
    "linha_tempo": linha_tempo,
    "categorias": categorias,
    "dist_preco": dist_preco,
    "pagamento": pagamento,
    "geografia": geografia,
    "recompra": recompra,
    "tempo": tempo,
    "sla": sla_dados,
    "satisfacao": satisfacao,
    "impacto": impacto,
    "funil": funil,
    "mapa": mapa,
    "margem": margem,
    "status": status,
    "nota_status": nota_status,
    "qualidade": {
        "geo_linhas": j(insights["qualidade"]["bronze"]["volumes"]["geolocation"]),
        "geo_ceps": j(insights["qualidade"]["bronze"]["geolocation_ceps_distintos"]),
        "geo_fator": j(insights["qualidade"]["bronze"]["geolocation_fator_explosao"]),
        "clientes_linhas": j(insights["qualidade"]["bronze"]["clientes_linhas"]),
        "clientes_reais": j(insights["qualidade"]["bronze"]["clientes_reais"]),
        "reviews_duplicadas": j(insights["qualidade"]["bronze"]["pk_duplicadas"]["reviews"]),
        "reviews_pedidos_multiplos": j(insights["qualidade"]["bronze"]["reviews_pedidos_com_mais_de_um"]),
        "pedidos_sem_item": j(insights["qualidade"]["bronze"]["completude"]["pedidos_sem_item"]),
        "pedidos_sem_review": j(insights["qualidade"]["bronze"]["completude"]["pedidos_sem_review"]),
        "sla_valido": j(insights["qualidade"]["silver_gold"]["sla_valido"]),
        "sem_data_entrega": j(insights["qualidade"]["bronze"]["nulos"]["orders"]["order_delivered_customer_date"]["nulos"]),
    },
}

SAIDA.parent.mkdir(parents=True, exist_ok=True)
with open(SAIDA, "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, indent=1)

SAIDA_JS = SAIDA.with_suffix(".js")
with open(SAIDA_JS, "w", encoding="utf-8") as f:
    f.write("window.PAINEL = ")
    json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";\n")

print(f"\nescrito: {SAIDA_JS.name} ({SAIDA_JS.stat().st_size / 1024:.0f} KB)")
print(f"         {SAIDA.name} ({SAIDA.stat().st_size / 1024:.0f} KB)")

print("\n--- conferencia ---")
print(f"arquivos descritos      : {len(fichas)}")
print(f"registros somados       : {geral['linhas_totais']:,}")
print(f"metade dos pedidos chega em ate {tempo['mediana']:.1f} dias")
print(f"no prazo                : {sla_dados['pct_no_prazo']:.1f}%")
print(f"nota no prazo x atrasado: {impacto['nota_no_prazo']:.2f} x {impacto['nota_atrasado']:.2f}")
print(f"comentam                : {satisfacao['pct_com_comentario']:.1f}% das avaliacoes")
print()
print("--- funil ---")
for e in funil:
    perda = f"  (-{e['perda']:,} aqui)" if e["perda"] else ""
    print(f"  {e['etapa']:30} {e['pedidos']:>7,}  {e['pct']:5.1f}%{perda}")
print()
print("--- mapa ---")
print(f"  celulas de cliente   : {len(mapa['clientes'])}")
print(f"  celulas de vendedor  : {len(mapa['vendedores'])}")
print(f"  celulas com atraso   : {len(mapa['atraso'])} (min. 40 pedidos)")
print(f"  cobertura de coordenada: {mapa['cobertura_clientes']:.1f}% dos pedidos")
print()
print("--- margem do prazo ---")
print(f"  correlacao folga relativa x atraso : {margem['correlacao']:.3f}")
print(f"  correlacao prometido x real        : {margem['corr_prometido_real']:.3f}")
mf, nf = margem["uf_mais_folga"], margem["uf_menos_folga"]
print(f"  mais folga : {mf['customer_state']} {mf['folga_rel']:.0f}% -> atraso {mf['atraso']:.1f}%")
print(f"  menos folga: {nf['customer_state']} {nf['folga_rel']:.0f}% -> atraso {nf['atraso']:.1f}%")
