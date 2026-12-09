"""Gera os números da Fase 2 que sustentam o desenho dos três agentes.

Lê só a base analítica já preparada (00-dataset/data/gold e a tabela de
avaliações em silver, que guarda o texto do comentário) e grava
fase-2-casos-de-uso/dados/dados_agentes.json.

Cada número sai junto com a regra que o produziu (campo "rastreio"), para que
qualquer pessoa da equipe consiga recalcular. Nenhum texto de comentário de
cliente é gravado na saída: só contagens.

Uso:  python fase-2-casos-de-uso/scripts/dados_agentes.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
GOLD = RAIZ / "00-dataset" / "data" / "gold"
SILVER = RAIZ / "00-dataset" / "data" / "silver"
SAIDA = RAIZ / "fase-2-casos-de-uso" / "dados" / "dados_agentes.json"

# Coorte com janela justa para medir recompra: primeira compra até esta data
# deixa pelo menos ~7 meses de observação até o fim da base (out/2018).
CORTE_COORTE = "2018-03-01"
MIN_PEDIDOS_ESTADO = 300
MIN_PEDIDOS_CATEGORIA = 1000

# Sinais exploratórios por palavra-chave, alinhados às categorias do prompt
# entregue na Fase 1. Não substituem a classificação do agente: servem para
# dimensionar os temas e mostrar o limite de regras fixas.
TEMAS = {
    "Produto não recebido": r"(?:nao|ainda nao|nunca)\s+(?:recebi|chegou|foi entregue|entregaram|recebemos)|nao recebi",
    "Atraso na entrega": r"atras|demor|prazo|ainda nao chegou|esperando",
    "Entrega incompleta": r"(?:so|apenas|somente)\s+(?:veio|chegou|recebi)|falt(?:ou|ando|a)\s|incomplet|veio so|parte do pedido|um dos produtos|1 dos produtos",
    "Defeito ou danificado": r"defeit|quebrad|danific|nao funciona|parou de funcionar|avariad|amassad|rasgad|trincad",
    "Produto errado ou diferente": r"errad|diferente|outro produto|nao (?:e|era) o (?:que|mesmo)|nao corresponde",
    "Qualidade abaixo da expectativa": r"qualidade|pessim|ruim|fragil|fraco|nao gostei|material",
    "Atendimento": r"atendimento|nao responde|sem resposta|contato|sac|reclamacao|ninguem",
    "Cobrança ou nota fiscal": r"cobr|nota fiscal|estorno|reembolso|dinheiro de volta|pagamento|boleto|cartao",
}

NUMEROS: list[dict] = []


def reg(chave, valor, rotulo, tabela, regra):
    """Guarda um número com a regra que o produziu (rastreabilidade)."""
    if isinstance(valor, float):
        valor = round(valor, 4)
    NUMEROS.append({"chave": chave, "valor": valor, "rotulo": rotulo,
                    "tabela": tabela, "regra": regra})
    return valor


def pct(x):
    return round(float(x) * 100, 2)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t).lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def situacao(df: pd.DataFrame) -> pd.Series:
    s = pd.Series("no prazo", index=df.index)
    s[df.sla_valido & df.atrasado] = "atrasado"
    s[df.entregue & ~df.sla_valido] = "sem data válida"
    s[~df.entregue] = "não entregue"
    return s


def logistica(f: pd.DataFrame) -> dict:
    s = f[f.sla_valido]
    T = "gold/fct_pedidos"
    out = {}
    out["pedidos_validos"] = reg("log_validos", int(len(s)), "Pedidos com datas válidas para medir prazo", T, "sla_valido = verdadeiro")
    out["atrasados"] = reg("log_atrasados", int(s.atrasado.sum()), "Pedidos entregues com atraso", T, "sla_valido e atrasado")
    out["taxa_atraso"] = reg("log_taxa", pct(s.atrasado.mean()), "Taxa de atraso (%)", T, "atrasados / pedidos válidos")

    etapas = {}
    for col, nome in [("t_aprovacao", "Aprovação"),
                      ("t_handling", "Postagem pelo vendedor"),
                      ("t_transito", "Transporte")]:
        m = s.groupby("atrasado")[col].median()
        etapas[nome] = {"no prazo": round(float(m[False]), 1), "atrasado": round(float(m[True]), 1)}
        reg(f"log_etapa_{col}", etapas[nome], f"Mediana de dias na etapa: {nome}", T, f"mediana de {col} por atrasado")
    out["etapas_mediana_dias"] = etapas

    fur = s.groupby("furou_sla_postagem").atrasado.mean()
    out["atraso_se_postou_depois_do_limite"] = reg("log_furo_sim", pct(fur[True]), "Taxa de atraso quando o vendedor postou depois do limite (%)", T, "atrasado entre furou_sla_postagem = verdadeiro")
    out["atraso_se_postou_no_limite"] = reg("log_furo_nao", pct(fur[False]), "Taxa de atraso quando o vendedor postou dentro do limite (%)", T, "atrasado entre furou_sla_postagem = falso")
    out["pedidos_postados_depois_do_limite"] = reg("log_furo_n", int(s.furou_sla_postagem.sum()), "Pedidos postados depois do limite do vendedor", T, "furou_sla_postagem (data de postagem > shipping_limit_date)")
    out["atrasos_com_postagem_atrasada_pct"] = reg("log_furo_share", pct(s[s.atrasado].furou_sla_postagem.mean()), "Atrasos em que o vendedor também postou depois do limite (%)", T, "furou_sla_postagem entre os atrasados")

    inter = s.groupby("interestadual").atrasado.mean()
    out["atraso_mesmo_estado"] = reg("log_inter_nao", pct(inter[False]), "Taxa de atraso, vendedor e cliente no mesmo estado (%)", T, "interestadual = falso")
    out["atraso_outro_estado"] = reg("log_inter_sim", pct(inter[True]), "Taxa de atraso, vendedor e cliente em estados diferentes (%)", T, "interestadual = verdadeiro")

    m = s[~s.periodo_parcial].groupby("ano_mes").atrasado.agg(["size", "mean"])
    out["mensal"] = [{"mes": k, "pedidos": int(v["size"]), "taxa": pct(v["mean"])} for k, v in m.iterrows()]
    reg("log_mensal", "série", "Taxa de atraso por mês de compra", T, "sla_valido, sem meses parciais, agrupado por ano_mes")

    e = s.groupby("customer_state").atrasado.agg(["size", "mean"])
    e = e[e["size"] >= MIN_PEDIDOS_ESTADO].sort_values("mean", ascending=False)
    out["estados"] = [{"uf": k, "pedidos": int(v["size"]), "taxa": pct(v["mean"])} for k, v in e.iterrows()]
    reg("log_estados", "série", "Taxa de atraso por estado do cliente", T, f"sla_valido, estados com pelo menos {MIN_PEDIDOS_ESTADO} pedidos")

    g = s.groupby("seller_id").agg(n=("atrasado", "size"), atr=("atrasado", "sum")).sort_values("atr", ascending=False)
    acum = g.atr.cumsum() / g.atr.sum()
    k50 = int((acum < 0.5).sum() + 1)
    out["vendedores_total"] = reg("log_sellers", int(len(g)), "Vendedores principais com pedidos válidos", T, "seller_id = vendedor do item de maior preço do pedido")
    out["vendedores_metade_dos_atrasos"] = reg("log_sellers_50", k50, "Vendedores que somam metade dos atrasos", T, "ordenar vendedores por nº de atrasos e acumular até 50%")
    out["vendedores_metade_dos_atrasos_pct"] = reg("log_sellers_50_pct", pct(k50 / len(g)), "Esses vendedores sobre o total (%)", T, "k50 / vendedores")

    c = s.groupby("categoria_principal").atrasado.agg(["size", "mean"])
    c = c[c["size"] >= MIN_PEDIDOS_CATEGORIA]
    out["categoria_taxa_min"] = reg("log_cat_min", pct(c["mean"].min()), "Menor taxa de atraso entre categorias grandes (%)", T, f"categorias com pelo menos {MIN_PEDIDOS_CATEGORIA} pedidos")
    out["categoria_taxa_max"] = reg("log_cat_max", pct(c["mean"].max()), "Maior taxa de atraso entre categorias grandes (%)", T, f"categorias com pelo menos {MIN_PEDIDOS_CATEGORIA} pedidos")

    st = f.order_status.value_counts()
    andamento = int(st.reindex(["shipped", "invoiced", "processing", "created", "approved"]).fillna(0).sum())
    out["status"] = {k: int(v) for k, v in st.items()}
    out["em_andamento_no_recorte"] = reg("log_andamento", andamento, "Pedidos ainda em andamento no recorte da base", T, "order_status em shipped, invoiced, processing, created, approved")
    return out


def reviews(f: pd.DataFrame, r: pd.DataFrame) -> dict:
    T = "silver/reviews + gold/fct_pedidos"
    out = {}
    dist = r.review_score.value_counts().sort_index()
    com = r.groupby("review_score").tem_comentario.mean()
    out["notas"] = [{"nota": int(k), "avaliacoes": int(v), "com_comentario_pct": pct(com[k])} for k, v in dist.items()]
    reg("rev_notas", "série", "Avaliações por nota e % com comentário", "silver/reviews", "uma avaliação por pedido (a mais recente)")

    neg = r[(r.review_score <= 2) & r.tem_comentario].merge(
        f[["order_id", "entregue", "sla_valido", "atrasado", "order_delivered_customer_date"]], on="order_id", how="left")
    neg["situacao"] = situacao(neg)
    out["negativas_com_comentario"] = reg("rev_neg", int(len(neg)), "Avaliações nota 1 ou 2 com comentário", T, "review_score <= 2 e tem_comentario")
    sit = neg.situacao.value_counts()
    out["situacao_do_pedido"] = {k: int(v) for k, v in sit.items()}
    out["negativas_no_prazo_pct"] = reg("rev_neg_prazo", pct(sit.get("no prazo", 0) / len(neg)), "Negativas com comentário de pedidos entregues no prazo (%)", T, "situação = no prazo (sla_valido e não atrasado)")
    out["negativas_atrasado_pct"] = reg("rev_neg_atraso", pct(sit.get("atrasado", 0) / len(neg)), "Negativas com comentário de pedidos atrasados (%)", T, "situação = atrasado")

    neg["t"] = neg.review_comment_message.map(norm)
    temas = {}
    for nome, padrao in TEMAS.items():
        hit = neg.t.str.contains(padrao, regex=True)
        temas[nome] = {"total": int(hit.sum()),
                       "no prazo": int((hit & (neg.situacao == "no prazo")).sum()),
                       "atrasado": int((hit & (neg.situacao == "atrasado")).sum())}
        neg[nome] = hit
    out["temas_palavra_chave"] = temas
    reg("rev_temas", "série", "Comentários com palavras-chave de cada tema (exploratório)", T, "expressões regulares em TEMAS; um comentário pode cair em mais de um tema")
    sem = ~neg[list(TEMAS)].any(axis=1)
    out["sem_palavra_chave"] = reg("rev_sem_tema", int(sem.sum()), "Comentários sem nenhuma palavra-chave", T, "nenhum padrão de TEMAS encontrado")
    out["sem_palavra_chave_pct"] = reg("rev_sem_tema_pct", pct(sem.mean()), "Comentários sem nenhuma palavra-chave (%)", T, "sem tema / negativas com comentário")

    nr = neg[neg["Produto não recebido"] & neg.entregue]
    antes = pd.to_datetime(nr.review_creation_date) < pd.to_datetime(nr.order_delivered_customer_date).dt.normalize()
    out["nao_recebi_em_pedido_entregue"] = reg("rev_nr_entregue", int(len(nr)), "Comentários 'não recebi' em pedido registrado como entregue", T, "tema Produto não recebido e entregue")
    out["nao_recebi_escrito_antes_da_entrega"] = reg("rev_nr_antes", int(antes.sum()), "Desses, avaliação feita antes da data de entrega registrada", T, "review_creation_date < order_delivered_customer_date")
    out["nao_recebi_depois_da_entrega"] = reg("rev_nr_depois", int((~antes).sum()), "Desses, avaliação feita no dia ou depois da entrega registrada", T, "review_creation_date >= order_delivered_customer_date")

    cat = f[f.review_score.notna()].groupby("categoria_principal").agg(n=("detrator", "size"), d=("detrator", "mean"))
    cat = cat[cat.n >= MIN_PEDIDOS_CATEGORIA].sort_values("d", ascending=False)
    out["categorias_detrator"] = [{"categoria": k, "avaliacoes": int(v.n), "pct_nota_1_2": pct(v.d)} for k, v in cat.iterrows()]
    reg("rev_cat", "série", "% de notas 1 ou 2 por categoria", "gold/fct_pedidos", f"categorias com pelo menos {MIN_PEDIDOS_CATEGORIA} avaliações")
    return out


def recuperacao(f: pd.DataFrame) -> dict:
    T = "gold/fct_pedidos"
    out = {}
    f = f.assign(ts=pd.to_datetime(f.order_purchase_timestamp)).sort_values("ts")
    n_ped = f.groupby("customer_unique_id").order_id.size()
    prim = f.drop_duplicates("customer_unique_id").copy()
    prim["recompra"] = prim.customer_unique_id.map(n_ped) > 1
    out["clientes"] = reg("rec_clientes", int(len(prim)), "Clientes únicos", T, "customer_unique_id distintos")
    out["recompra_geral_pct"] = reg("rec_geral", pct(prim.recompra.mean()), "Clientes com mais de uma compra (%)", T, "clientes com 2+ pedidos / clientes")

    co = prim[prim.ts < CORTE_COORTE]
    out["coorte_clientes"] = reg("rec_coorte_n", int(len(co)), f"Clientes da coorte (1ª compra antes de {CORTE_COORTE})", T, "primeiro pedido de cada customer_unique_id")
    grupos = {
        "Todos da coorte": co.recompra,
        "1º pedido no prazo": co[co.sla_valido & ~co.atrasado].recompra,
        "1º pedido atrasado": co[co.sla_valido & co.atrasado].recompra,
        "1ª nota 4 ou 5": co[co.review_score >= 4].recompra,
        "1ª nota 1 ou 2": co[co.review_score <= 2].recompra,
    }
    out["recompra_por_experiencia"] = [{"grupo": k, "clientes": int(len(v)), "recompra_pct": pct(v.mean())} for k, v in grupos.items()]
    for k, v in grupos.items():
        reg(f"rec_{k}", pct(v.mean()), f"Recompra (%): {k}", T, f"coorte; grupo '{k}' definido pelo 1º pedido")
    a, p = grupos["1º pedido atrasado"].mean(), grupos["1º pedido no prazo"].mean()
    out["queda_recompra_atraso_pct"] = reg("rec_queda", pct(1 - a / p), "Recompra menor quando o 1º pedido atrasa (%)", T, "1 - recompra(atrasado) / recompra(no prazo)")

    f["ordem"] = f.groupby("customer_unique_id").ts.rank(method="first")
    t1 = f[f.ordem == 1].set_index("customer_unique_id").ts
    t2 = f[f.ordem == 2].set_index("customer_unique_id").ts
    dias = (t2 - t1.reindex(t2.index)).dt.days
    dias_sem0 = dias[dias > 0]
    out["dias_ate_2a_compra_mediana"] = reg("rec_dias_med", float(dias.median()), "Dias até a 2ª compra (mediana, todos)", T, "2º pedido - 1º pedido")
    out["segunda_compra_mesmo_dia"] = reg("rec_mesmo_dia", int((dias == 0).sum()), "2ª compra no mesmo dia da 1ª", T, "diferença de 0 dias")
    out["dias_ate_2a_compra_mediana_sem_mesmo_dia"] = reg("rec_dias_med2", float(dias_sem0.median()), "Dias até a 2ª compra (mediana, sem compras no mesmo dia)", T, "2º pedido - 1º pedido, > 0 dias")
    out["segunda_compra_ate_90_dias_sem_mesmo_dia_pct"] = reg("rec_90d", pct((dias_sem0 <= 90).mean()), "2ª compra em até 90 dias (%, sem mesmo dia)", T, "entre quem recomprou em outro dia")

    ruim = (f.review_score <= 2) | (f.sla_valido & f.atrasado)
    out["pedidos_experiencia_negativa"] = reg("rec_alvo_ped", int(ruim.sum()), "Pedidos com experiência negativa (atraso ou nota 1-2)", T, "review_score <= 2 ou (sla_valido e atrasado)")
    out["clientes_experiencia_negativa"] = reg("rec_alvo_cli", int(f[ruim].customer_unique_id.nunique()), "Clientes com experiência negativa", T, "customer_unique_id distintos nesses pedidos")
    out["valor_experiencia_negativa"] = reg("rec_alvo_valor", round(float(f[ruim].valor_pago.sum()), 2), "Valor pago nesses pedidos (R$)", T, "soma de valor_pago")
    out["valor_total"] = reg("rec_valor_total", round(float(f.valor_pago.sum()), 2), "Valor pago total (R$)", T, "soma de valor_pago")
    nota = f.review_score <= 2
    atr = f.sla_valido & f.atrasado
    out["composicao"] = {
        "Atraso e nota 1-2": reg("rec_ambos", int((nota & atr).sum()), "Pedidos com atraso e nota 1-2", T, "as duas condições"),
        "Só nota 1-2": reg("rec_so_nota", int((nota & ~atr).sum()), "Pedidos só com nota 1-2", T, "nota baixa sem atraso medido"),
        "Só atraso": reg("rec_so_atraso", int((~nota & atr).sum()), "Pedidos só com atraso", T, "atraso sem nota baixa"),
    }
    return out


def main():
    f = pd.read_parquet(GOLD / "fct_pedidos.parquet")
    r = pd.read_parquet(SILVER / "reviews.parquet")
    dados = {
        "fonte": "Base histórica Olist (set/2016 a out/2018), camada analítica do projeto",
        "logistica": logistica(f),
        "reviews": reviews(f, r),
        "recuperacao": recuperacao(f),
        "rastreabilidade": NUMEROS,
    }
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(NUMEROS)} números gravados em {SAIDA}")


if __name__ == "__main__":
    main()
