"""Sorteia pedidos reais e monta as entradas do teste dos prompts dos agentes.

As entradas trazem só o que se sabia na data de referência. O que aconteceu
depois (entrega, atraso) não aparece, para não entregar a resposta.

Uso:  python fase-2-casos-de-uso/scripts/teste_prompts_entradas.py
Saída: fase-2-casos-de-uso/dados/privado/entradas.md e casos.json

A pasta dados/privado fica fora do repositório, porque as entradas têm o texto
dos comentários dos clientes.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "00-dataset" / "data"
SAIDA = RAIZ / "fase-2-casos-de-uso" / "dados" / "privado"

SEMENTE = 2026
EXEMPLO = "3054c6a8e45b740723ec8a7145d867b7"   # pedido usado nas fichas dos três agentes
REF_LOGISTICA = pd.Timestamp("2018-04-17")
LOTE = (pd.Timestamp("2018-04-16"), pd.Timestamp("2018-04-22"))
REF_RECUPERACAO = pd.Timestamp("2018-04-23")
DIA = pd.Timedelta(days=1)


def d(x) -> str:
    return x.strftime("%d/%m/%Y") if pd.notna(x) else "não informado"


def ate(x, ref):
    """Esconde datas posteriores à data de referência."""
    return x if pd.notna(x) and x < ref + DIA else pd.NaT


def logistica(f, rnd) -> list[dict]:
    compra = f.order_purchase_timestamp
    base = f[(compra < REF_LOGISTICA) & (compra > REF_LOGISTICA - 60 * DIA)
             & ~f.order_status.isin(["canceled", "unavailable"])]
    aberto = base[base.order_delivered_customer_date.isna() | (base.order_delivered_customer_date >= REF_LOGISTICA + DIA)]
    falta = (aberto.order_estimated_delivery_date.dt.normalize() - REF_LOGISTICA).dt.days
    # Faixas de prazo com tamanhos sorteados, para a amostra não ser só de casos fáceis.
    grupos = [aberto[falta <= 3], aberto[(falta > 3) & (falta <= 12)], aberto[falta > 12]]
    ids = {EXEMPLO}
    for g in grupos:
        ids |= set(g.order_id.sample(rnd.randint(3, 5), random_state=rnd.randint(0, 9999)))
    # Armadilhas: um pedido já entregue e um sem a data limite de postagem.
    entregue = base[base.order_delivered_customer_date < REF_LOGISTICA]
    ids |= set(entregue.order_id.sample(1, random_state=rnd.randint(0, 9999)))
    apagado = aberto[aberto.order_delivered_carrier_date.isna()
                     | (aberto.order_delivered_carrier_date >= REF_LOGISTICA + DIA)].order_id.sample(1, random_state=7).iloc[0]
    ids.add(apagado)
    s = f[f.order_id.isin(ids)].sample(frac=1, random_state=rnd.randint(0, 9999))
    out = []
    for i, r in enumerate(s.itertuples(), 1):
        ref = REF_LOGISTICA
        aprov, posta = ate(r.order_approved_at, ref), ate(r.order_delivered_carrier_date, ref)
        entrega = ate(r.order_delivered_customer_date, ref)
        status = ("entregue" if pd.notna(entrega) else "enviado" if pd.notna(posta)
                  else "aprovado" if pd.notna(aprov) else "criado")
        out.append(dict(caso=f"L{i:02d}", order_id=r.order_id, status=status, compra=d(r.order_purchase_timestamp),
                        aprovacao=d(aprov), limite_postagem="não informado" if r.order_id == apagado else d(r.shipping_limit),
                        postagem=d(posta), entrega=d(entrega), prometida=d(r.order_estimated_delivery_date),
                        valor=round(float(r.valor_pago), 2), categoria=r.categoria_principal,
                        rota=f"{r.seller_state} → {r.customer_state}"))
    return out


def lote_reviews(f, rnd) -> list[dict]:
    v = pd.read_parquet(DADOS / "silver" / "reviews.parquet")
    v = v[(v.review_score <= 2) & v.review_comment_message.notna()
          & v.review_creation_date.between(*LOTE)]
    m = v.merge(f.drop(columns=["review_score", "review_creation_date", "review_id", "tem_comentario", "len_comentario",
                                "detrator", "promotor", "t_resposta"]), on="order_id")
    outros = m[m.order_id != EXEMPLO].sample(19, random_state=rnd.randint(0, 9999))
    s = pd.concat([m[m.order_id == EXEMPLO], outros]).sample(frac=1, random_state=rnd.randint(0, 9999))
    out = []
    for i, r in enumerate(s.itertuples(), 1):
        entrega = ate(r.order_delivered_customer_date, LOTE[1])
        out.append(dict(caso=f"R{i:02d}", order_id=r.order_id, nota=int(r.review_score),
                        titulo=r.review_comment_title or "", comentario=" ".join(str(r.review_comment_message).split()),
                        data_avaliacao=d(r.review_creation_date), prometida=d(r.order_estimated_delivery_date),
                        entrega=d(entrega).replace("não informado", "sem registro"), categoria=r.categoria_principal,
                        itens=int(r.qtd_itens) if pd.notna(r.qtd_itens) else None))
    print("avaliações no período:", len(m))
    return out


def recuperacao(f, reviews, rnd) -> list[dict]:
    outros = rnd.sample([r for r in reviews if r["order_id"] != EXEMPLO], 7)
    escolha = [r for r in reviews if r["order_id"] == EXEMPLO] + outros
    rnd.shuffle(escolha)
    out = []
    for i, r in enumerate(escolha, 1):
        p = f[f.order_id == r["order_id"]].iloc[0]
        ant = f[(f.customer_unique_id == p.customer_unique_id) & (f.order_purchase_timestamp < p.order_purchase_timestamp)]
        out.append(dict(caso=f"C{i:02d}", review=r["caso"], order_id=r["order_id"], valor=round(float(p.valor_pago), 2),
                        categoria=r["categoria"], prometida=r["prometida"],
                        entrega=d(ate(p.order_delivered_customer_date, REF_RECUPERACAO)).replace("não informado", "sem registro"),
                        nota=r["nota"], comentario=r["comentario"], pedidos_anteriores=int(len(ant))))
    return out


def tabela(linhas) -> str:
    k = [c for c in linhas[0] if c != "order_id"]
    return "\n".join(["| " + " | ".join(k) + " |", "|" + "---|" * len(k)]
                     + ["| " + " | ".join(str(x[c]).replace("|", "/") for c in k) + " |" for x in linhas])


def main():
    rnd = random.Random(SEMENTE)
    f = pd.read_parquet(DADOS / "gold" / "fct_pedidos.parquet")
    casos = {"logistica": logistica(f, rnd), "reviews": lote_reviews(f, rnd)}
    casos["recuperacao"] = recuperacao(f, casos["reviews"], rnd)
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "casos.json").write_text(json.dumps(casos, ensure_ascii=False, indent=1), encoding="utf-8")
    txt = "\n\n".join(f"## {k}\n\n{tabela(v)}" for k, v in casos.items())
    (SAIDA / "entradas.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
