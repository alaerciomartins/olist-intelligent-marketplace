"""Gera os dados do painel de visao geral (publico nao tecnico).

Enquanto `quality.py` produz o diagnostico para quem vai mexer nos dados, este
script produz o conjunto que explica a empresa para quem nunca viu o dataset:
quantos clientes, o que vendem, quem avalia bem, o que explica a satisfacao.

Saida: reports/dados_visaogeral.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import GOLD, RELATORIOS, SILVER  # noqa: E402


def j(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if pd.isna(o) else round(float(o), 4)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def registros(df, cols=None):
    return json.loads((df[cols] if cols else df).to_json(orient="records"))


def construir() -> dict:
    f = pd.read_parquet(GOLD / "fct_pedidos.parquet")
    i = pd.read_parquet(GOLD / "fct_itens.parquet")
    cli = pd.read_parquet(GOLD / "dim_clientes.parquet")
    sel = pd.read_parquet(GOLD / "dim_sellers.parquet")
    pro = pd.read_parquet(GOLD / "dim_produtos.parquet")
    cat = pd.read_parquet(GOLD / "agg_categoria.parquet")
    est = pd.read_parquet(GOLD / "agg_estado.parquet")
    mes = pd.read_parquet(GOLD / "agg_mensal.parquet")
    rev = pd.read_parquet(SILVER / "reviews.parquet")
    val = f[f.sla_valido.fillna(False)]

    # ---------------------------------------------------------- 1. a empresa
    cartoes = {
        "pedidos": len(f),
        "clientes": len(cli),
        "produtos": int(pro.product_id.nunique()),
        "vendedores": int(i.seller_id.nunique()),
        "categorias": int(pro.product_category_name.nunique()),
        "cidades": int(cli.cidade.nunique()),
        "estados": int(cli.uf.nunique()),
        "avaliacoes": len(rev),
        "receita": round(float(f.valor_pago.sum()), 2),
        "ticket_medio": round(float(f.valor_pago.mean()), 2),
        "itens_vendidos": len(i),
        "inicio": f.order_purchase_timestamp.min().strftime("%Y-%m-%d"),
        "fim": f.order_purchase_timestamp.max().strftime("%Y-%m-%d"),
        "meses": int(mes[~mes.periodo_parcial].shape[0]),
    }

    # ---------------------------------------------------------- 2. avaliacoes
    dist = rev.review_score.value_counts().sort_index()
    avaliacoes = {
        "nota_media": round(float(rev.review_score.mean()), 2),
        "total": len(rev),
        "distribuicao": [{"nota": int(n), "qtd": int(q),
                          "pct": round(q / len(rev) * 100, 1)} for n, q in dist.items()],
        "pct_5": round(float((rev.review_score == 5).mean() * 100), 1),
        "pct_1": round(float((rev.review_score == 1).mean() * 100), 1),
        "pct_detrator": round(float((rev.review_score <= 2).mean() * 100), 1),
        "com_comentario": int(rev.tem_comentario.sum()),
        "pct_com_comentario": round(float(rev.tem_comentario.mean() * 100), 1),
        "negativos_com_texto": int(((rev.review_score <= 2) & rev.tem_comentario).sum()),
    }

    # ---------------------------------------------------------- 3. o catalogo
    cat_ok = cat[cat.itens >= 200].copy()
    catalogo = {
        "preco_mediano": round(float(i.price.median()), 2),
        "preco_medio": round(float(i.price.mean()), 2),
        "preco_max": round(float(i.price.max()), 2),
        "fotos_mediana": int(pro.product_photos_qty.median()),
        "top_receita": registros(
            cat.sort_values("receita", ascending=False).head(12),
            ["product_category_name", "itens", "receita", "ticket_medio", "nota_media", "pct_atraso"]),
        "top_volume": registros(
            cat.sort_values("itens", ascending=False).head(12),
            ["product_category_name", "itens", "receita", "nota_media"]),
        "melhores_nota": registros(
            cat_ok.sort_values("nota_media", ascending=False).head(8),
            ["product_category_name", "itens", "nota_media", "receita", "lead_mediano"]),
        "piores_nota": registros(
            cat_ok.sort_values("nota_media").head(8),
            ["product_category_name", "itens", "nota_media", "receita", "lead_mediano"]),
        "todas": registros(
            cat_ok.sort_values("receita", ascending=False),
            ["product_category_name", "itens", "receita", "ticket_medio", "nota_media",
             "pct_atraso", "lead_mediano", "frete_medio", "qtd_sellers"]),
    }

    # ---------------------------------------------------------- 4. quem compra
    dow = f.groupby("dia_semana").size()
    NOMES_DIA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    faixas_hora = f.groupby(f.hora_compra // 4 * 4).size()
    ROTULO_HORA = {0: "0h-4h", 4: "4h-8h", 8: "8h-12h",
                   12: "12h-16h", 16: "16h-20h", 20: "20h-0h"}
    tam = f.qtd_itens.value_counts().sort_index()

    clientes = {
        "por_dia_semana": [{"dia": NOMES_DIA[int(d)], "pedidos": int(q)} for d, q in dow.items()],
        "por_faixa_hora": [{"faixa": ROTULO_HORA[int(h)], "pedidos": int(q)}
                           for h, q in faixas_hora.items()],
        "tamanho_pedido": [{"itens": int(k), "pedidos": int(v),
                            "pct": round(v / f.qtd_itens.notna().sum() * 100, 1)}
                           for k, v in tam.head(5).items()],
        "pct_um_item": round(float((f.qtd_itens == 1).sum() / f.qtd_itens.notna().sum() * 100), 1),
        "taxa_recompra": round(float(cli.recorrente.mean() * 100), 2),
        "recorrentes": int(cli.recorrente.sum()),
        "top_cidades": registros(
            cli.groupby("cidade").agg(clientes=("customer_unique_id", "size"),
                                      uf=("uf", "first"),
                                      ticket=("ticket_medio", "mean"))
               .sort_values("clientes", ascending=False).head(10).reset_index()),
        "por_estado": registros(
            est.sort_values("pedidos", ascending=False),
            ["uf", "pedidos", "clientes", "receita", "ticket_medio", "nota_media",
             "pct_atraso", "lead_mediano", "frete_medio"]),
    }

    # ---------------------------------------------------------- 5. pagamento
    tipos = f.tipo_pagamento.value_counts()
    NOME_PAG = {"credit_card": "Cartão de crédito", "boleto": "Boleto",
                "voucher": "Voucher", "debit_card": "Cartão de débito",
                "not_defined": "Não informado"}
    pr = f.assign(fp=pd.cut(f.parcelas, [0, 1, 3, 6, 12, 24],
                            labels=["1x", "2-3x", "4-6x", "7-12x", "13x+"]).astype("string"))
    pagamento = {
        "tipos": [{"tipo": NOME_PAG.get(t, t), "pedidos": int(q),
                   "pct": round(q / len(f) * 100, 1)} for t, q in tipos.items()],
        "parcelas": registros(
            pr.groupby("fp").agg(pedidos=("order_id", "size"),
                                 ticket=("valor_pago", "mean"),
                                 nota=("review_score", "mean"))
              .reindex(["1x", "2-3x", "4-6x", "7-12x", "13x+"])  # ordem natural, não alfabética
              .reset_index()),
    }

    # ---------------------------------------------------------- 6. entrega
    faixa_lead = pd.cut(val.lead_total, [0, 3, 7, 14, 21, 30, 1e9],
                        labels=["até 3 dias", "3-7 dias", "7-14 dias",
                                "14-21 dias", "21-30 dias", "mais de 30"])
    entrega = {
        "lead_medio": round(float(val.lead_total.mean()), 1),
        "lead_mediano": round(float(val.lead_total.median()), 1),
        "prazo_prometido": round(float(val.prazo_prometido.mean()), 1),
        "folga": round(float(-val.loc[~val.atrasado.astype(bool), "atraso"].mean()), 1),
        "taxa_atraso": round(float(val.atrasado.mean() * 100), 2),
        "pedidos_atrasados": int(val.atrasado.sum()),
        "frete_medio": round(float(i.freight_value.mean()), 2),
        "distribuicao_lead": [
            {"faixa": str(k), "pedidos": int(v), "pct": round(v / len(val) * 100, 1)}
            for k, v in faixa_lead.value_counts().reindex(faixa_lead.cat.categories).items()],
        "etapas": {
            "aprovacao": round(float(val.t_aprovacao.median()), 2),
            "handling": round(float(val.t_handling.median()), 2),
            "transito": round(float(val.t_transito.median()), 2),
        },
    }

    # ---------------------------------------------------------- 7. o que explica a nota
    def media_nota(df, col, bins, rotulos):
        """Agrupa por faixa preservando a ORDEM das faixas.

        groupby sobre coluna de texto ordena alfabeticamente — "R$120-250" viria
        antes de "R$30-60". O reindex pela lista de rotulos devolve a ordem
        natural, que e a unica que faz sentido num eixo.
        """
        d = df.copy()
        d["_f"] = pd.cut(d[col], bins, labels=rotulos).astype("string")
        g = (d.groupby("_f").agg(n=("review_score", "size"), nota=("review_score", "mean"))
             .reindex(rotulos))
        return [{"faixa": k, "n": int(r.n), "nota": round(float(r.nota), 2)}
                for k, r in g.iterrows() if pd.notna(r.nota)]

    FAIXAS_ATRASO_ROT = ["mais de 10 dias adiantado", "5 a 10 dias adiantado",
                         "até 5 dias adiantado", "até 3 dias de atraso",
                         "3 a 7 dias de atraso", "7 a 15 dias de atraso",
                         "mais de 15 dias de atraso"]

    ipf = i  # fct_itens ja traz product_photos_qty; fazer merge duplicaria a coluna
    explicacao = {
        "por_atraso": [
            {"faixa": k, "pedidos": int(v["n"]), "nota": v["nota"], "pct_detrator": v["det"]}
            for k, v in (
                val[val.review_score.notna()]
                .assign(_f=lambda d: pd.cut(d.atraso, [-1e9, -10, -5, 0, 3, 7, 15, 1e9],
                                            labels=FAIXAS_ATRASO_ROT).astype("string"))
                .groupby("_f").apply(lambda g: {
                    "n": len(g), "nota": round(float(g.review_score.mean()), 2),
                    "det": round(float((g.review_score <= 2).mean() * 100), 1)},
                    include_groups=False)
                .reindex(FAIXAS_ATRASO_ROT).items()) if isinstance(v, dict)],
        "por_preco": media_nota(i[i.review_score.notna()], "price",
                                [0, 30, 60, 120, 250, 500, 1e9],
                                ["até R$30", "R$30-60", "R$60-120", "R$120-250",
                                 "R$250-500", "mais de R$500"]),
        "por_fotos": media_nota(ipf[ipf.review_score.notna()], "product_photos_qty",
                                [0, 1, 2, 3, 5, 30], ["1 foto", "2 fotos", "3 fotos",
                                                      "4-5 fotos", "6 ou mais"]),
        "por_frete": media_nota(i[i.review_score.notna()], "freight_value",
                                [-0.01, 10, 20, 30, 50, 1e9],
                                ["até R$10", "R$10-20", "R$20-30", "R$30-50", "mais de R$50"]),
        "por_estado_nota": registros(
            est.sort_values("nota_media").head(6), ["uf", "nota_media", "pct_atraso", "lead_mediano"]),
    }

    # ---------------------------------------------------------- 8. serie mensal
    m = mes[~mes.periodo_parcial]
    serie = registros(m, ["ano_mes", "pedidos", "receita", "clientes", "ticket_medio",
                          "nota_media", "pct_atraso", "lead_mediano"])

    # ---------------------------------------------------------- 9. reclamacoes
    reclamacoes = None
    resumo_triagem = RELATORIOS / "triagem_resumo.json"
    if resumo_triagem.exists():
        reclamacoes = json.loads(resumo_triagem.read_text(encoding="utf-8"))

    # ---------------------------------------------------------- 10. vendedores
    s = sel.sort_values("receita", ascending=False)
    vendedores = {
        "total": len(sel),
        "ativos": int(i.seller_id.nunique()),
        "pct_sp": round(float((sel.seller_state == "SP").mean() * 100), 1),
        "top5_pct_receita": round(float(s.head(int(len(s) * .05)).receita.sum() / s.receita.sum() * 100), 1),
        "mediana_itens": int(sel.qtd_itens.median()),
        "classes": json.loads(sel.classe_operacional.value_counts().to_json()),
    }

    return {
        "cartoes": cartoes,
        "avaliacoes": avaliacoes,
        "catalogo": catalogo,
        "clientes": clientes,
        "pagamento": pagamento,
        "entrega": entrega,
        "explicacao": explicacao,
        "serie": serie,
        "vendedores": vendedores,
        "reclamacoes": reclamacoes,
    }


if __name__ == "__main__":
    dados = construir()
    destino = RELATORIOS / "dados_visaogeral.json"
    destino.write_text(json.dumps(dados, ensure_ascii=False, default=j, separators=(",", ":")),
                       encoding="utf-8")
    print(f"-> {destino}  ({destino.stat().st_size / 1024:.0f} KB)")
    c = dados["cartoes"]
    print(f"   {c['pedidos']:,} pedidos · {c['clientes']:,} clientes · "
          f"{c['produtos']:,} produtos · {c['vendedores']:,} vendedores")
    print(f"   nota media {dados['avaliacoes']['nota_media']} · "
          f"{dados['avaliacoes']['pct_5']}% deram 5 estrelas")
