"""Testa, nos pedidos históricos, as regras propostas para os agentes.

Monitoramento Logístico: repete cada pedido "como se fosse na época" e verifica
em que dia a regra teria gerado alerta, usando só o que já se sabia naquele dia.
Depois compara o alerta com o que aconteceu (chegou atrasado ou não).

Recuperação de Clientes: aplica a ordem de prioridade proposta aos pedidos com
experiência negativa e conta quantos caem em cada nível.

Só as regras fixas são testadas. A parte que a IA interpreta (texto, ação
sugerida) não entra aqui, porque os agentes ainda não foram construídos.

Uso:  python fase-2-casos-de-uso/scripts/teste_regras.py
Saída: fase-2-casos-de-uso/dados/teste_regras.json
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
GOLD = RAIZ / "00-dataset" / "data" / "gold"
SAIDA = RAIZ / "fase-2-casos-de-uso" / "dados" / "teste_regras.json"

# Limites iniciais propostos nas fichas dos agentes.
LIMITE_APROVACAO = 2    # dias
LIMITE_TRANSPORTE = 12  # dias
ANTECEDENCIA = 3        # dias antes da data prometida
ANTECEDENCIAS = [1, 2, 3, 4, 5, 7, 10]

DIA = pd.Timedelta(days=1)


def pct(x) -> float:
    return round(float(x) * 100, 1)


def medir(alerta: pd.Series, atrasado: pd.Series) -> dict:
    """Precisão: alertas que viraram atraso. Cobertura: atrasos com alerta."""
    certos = int((alerta & atrasado).sum())
    return {"alertas": int(alerta.sum()), "alertas_que_atrasaram": certos,
            "precisao_pct": pct(certos / alerta.sum()),
            "cobertura_pct": pct(certos / atrasado.sum())}


def logistica(f: pd.DataFrame) -> dict:
    s = f[f.sla_valido].copy()
    atr = s.atrasado.astype(bool)
    prometida = s.order_estimated_delivery_date.dt.normalize()
    compra, aprov = s.order_purchase_timestamp, s.order_approved_at
    posta, entrega = s.order_delivered_carrier_date, s.order_delivered_customer_date

    # Alerta alto: ainda não entregue quando faltam N dias para a data prometida.
    def alto(n):
        dia = (prometida - n * DIA).where(lambda d: d > compra, compra)
        return entrega > dia

    out = {"pedidos_testados": int(len(s)), "pedidos_atrasados": int(atr.sum()),
           "linha_de_base_postagem_fora_do_limite": medir(s.furou_sla_postagem.astype(bool), atr),
           "alto_por_antecedencia": [{"dias_antes": n, **medir(alto(n), atr)} for n in ANTECEDENCIAS]}

    # Sensibilidade: a base promete uma data (00:00). Quem chega no próprio dia
    # prometido conta como atraso na regra do projeto, que compara data e hora.
    no_dia = atr & (entrega.dt.normalize() == prometida)
    cal = atr & ~no_dia
    out["definicao_de_atraso"] = {
        "atrasados_regra_do_projeto": int(atr.sum()), "taxa_regra_do_projeto_pct": pct(atr.mean()),
        "entregues_no_proprio_dia_prometido": int(no_dia.sum()),
        "atrasados_contando_so_dias_seguintes": int(cal.sum()), "taxa_contando_so_dias_seguintes_pct": pct(cal.mean()),
        "precisao_alto_contando_so_dias_seguintes_pct": medir(alto(ANTECEDENCIA), cal)["precisao_pct"]}

    # Alerta médio: passou do limite de uma etapa antes de entrar na faixa de risco alto.
    inicio_alto = prometida - ANTECEDENCIA * DIA
    estouro = pd.DataFrame({
        "aprovacao": (compra + LIMITE_APROVACAO * DIA).where(aprov > compra + LIMITE_APROVACAO * DIA),
        "postagem": s.shipping_limit.where(posta > s.shipping_limit),
        "transporte": (posta + LIMITE_TRANSPORTE * DIA).where(entrega > posta + LIMITE_TRANSPORTE * DIA),
    })
    dia_medio = estouro.min(axis=1)
    medio = dia_medio.notna() & (dia_medio < inicio_alto)
    ralto = alto(ANTECEDENCIA)
    out["medio"] = medir(medio, atr)
    out["alto_ou_medio"] = medir(medio | ralto, atr)
    dias_antes = (prometida - dia_medio).dt.total_seconds() / 86400
    out["medio_dias_antes_da_data_prometida_mediana"] = round(float(dias_antes[medio & atr].median()), 1)

    # Entre os alertas altos, quais atrasam mais? Sustenta a ordem da fila.
    a = s[ralto]
    a_atr, corte = atr[ralto], inicio_alto[ralto]
    sem_postar = posta[ralto] > corte
    postou_tarde = ~sem_postar & a.furou_sla_postagem.astype(bool)
    grupos = {"Ainda não postado": sem_postar,
              "Postado fora do limite": postou_tarde,
              "Postado no limite": ~sem_postar & ~postou_tarde}
    out["fila_do_risco_alto"] = [{"grupo": k, "pedidos": int(m.sum()), "atrasaram": int(a_atr[m].sum()),
                                  "taxa_atraso_pct": pct(a_atr[m].mean())} for k, m in grupos.items()]

    # Volume de trabalho: alertas altos novos por dia em 2018 (meses completos).
    d = corte[(corte >= "2018-01-01") & (corte < "2018-08-01")]
    out["alertas_altos_por_dia_2018"] = round(len(d) / d.dt.normalize().nunique(), 1)
    return out


def recuperacao(f: pd.DataFrame) -> dict:
    ruim = (f.review_score <= 2).fillna(False) | (f.sla_valido & f.atrasado).fillna(False)
    g = f[ruim].copy()
    nota = (g.review_score <= 2).fillna(False).astype(bool)
    atraso = (g.sla_valido & g.atrasado).fillna(False).astype(bool)
    aberto = ~g.entregue.astype(bool)
    n_ped = f.groupby("customer_unique_id").order_id.transform("size")[ruim]
    ordem = f.sort_values("order_purchase_timestamp").groupby("customer_unique_id").cumcount()[ruim.index][ruim]
    alta = aberto | (atraso & nota)
    media = ~alta & (nota | (ordem == 0))
    baixa = ~alta & ~media
    assert int(alta.sum() + media.sum() + baixa.sum()) == len(g) and len(n_ped) == len(g)
    return {"pedidos_com_experiencia_negativa": int(len(g)),
            "prioridade": [{"nivel": k, "pedidos": int(m.sum()), "pct": pct(m.mean()),
                            "valor_pago": round(float(g[m].valor_pago.sum()), 2)}
                           for k, m in (("Alta", alta), ("Média", media), ("Baixa", baixa))],
            "alta_sem_entrega_registrada": int(aberto.sum()),
            "alta_atraso_e_nota_baixa": int((alta & ~aberto).sum())}


def main():
    f = pd.read_parquet(GOLD / "fct_pedidos.parquet")
    dados = {
        "fonte": "Base histórica Olist (set/2016 a out/2018), camada analítica do projeto",
        "limites_testados": {"aprovacao_dias": LIMITE_APROVACAO, "transporte_dias": LIMITE_TRANSPORTE,
                             "antecedencia_dias": ANTECEDENCIA, "postagem": "data limite de cada pedido"},
        "logistica": logistica(f),
        "recuperacao": recuperacao(f),
        "regras": {
            "atraso": "entregue depois da data prometida (coluna atrasado, pedidos com sla_valido)",
            "alto": "não entregue quando faltam N dias para a data prometida",
            "medio": "passou do limite de aprovação, postagem ou transporte antes de entrar na faixa de risco alto",
            "precisao": "alertas que viraram atraso / alertas",
            "cobertura": "atrasos que tiveram alerta / atrasos",
            "limitacao": "só entram pedidos entregues com datas válidas; pedidos nunca entregues ficam fora",
        },
    }
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dados, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
