"""Confere as respostas dos prompts com o gabarito calculado nos dados.

O que dá para conferir por cálculo é conferido aqui: dias, risco, ordem da fila,
coerência com as datas, trecho literal, prioridade, limite de valor e mensagem.
A escolha da categoria de um comentário é interpretação: precisa de pessoas.

Uso:  python fase-2-casos-de-uso/scripts/teste_prompts_conferencia.py
Entrada: dados/privado/casos.json e respostas.json
Saída: fase-2-casos-de-uso/dados/teste_prompts.json (sem texto de clientes)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "fase-2-casos-de-uso" / "dados"
REF, REF_REC = pd.Timestamp("2018-04-17"), pd.Timestamp("2018-04-23")
TRANSPORTE, ANTECEDENCIA = 12, 3
CATEGORIAS = {"Atraso na entrega", "Produto não recebido", "Entrega incompleta", "Produto com defeito ou danificado",
              "Produto errado ou diferente do anunciado", "Qualidade abaixo da expectativa", "Atendimento",
              "Cobrança ou nota fiscal", "Não identificado"}
PROMESSA = re.compile(r"reembols|desconto|cupom|estorn|devolveremos|chegará|será entregue", re.I)


def dt(x):
    return pd.to_datetime(x, format="%d/%m/%Y") if re.match(r"\d", x) else None


def gab_logistica(c):
    if c["status"] == "entregue":
        return "NÃO SE APLICA", None, None
    falta = (dt(c["prometida"]) - REF).days
    posta, lim = dt(c["postagem"]), dt(c["limite_postagem"])
    if posta is None and lim is None:
        return "DADO INSUFICIENTE", None, falta
    alem = max(0, (REF - posta).days - TRANSPORTE) if posta is not None else max(0, (REF - lim).days)
    return ("ALTO" if falta <= ANTECEDENCIA else "MÉDIO" if alem else "BAIXO"), alem, falta


def main():
    casos = json.loads((PASTA / "privado" / "casos.json").read_text(encoding="utf-8"))
    resp = json.loads((PASTA / "privado" / "respostas.json").read_text(encoding="utf-8"))
    f = pd.read_parquet(RAIZ / "00-dataset/data/gold/fct_pedidos.parquet").set_index("order_id")

    # ---- Monitoramento Logístico
    log = []
    for c in casos["logistica"]:
        r = resp["logistica"]["casos"][c["caso"]]
        risco, alem, falta = gab_logistica(c)
        p = f.loc[c["order_id"]]
        ent = p.order_delivered_customer_date
        fim = ("sem entrega registrada" if pd.isna(ent) else "chegou atrasado" if bool(p.atrasado) else "chegou no prazo")
        log.append(dict(caso=c["caso"], order_id=c["order_id"], risco=r["risco"], esperado=risco,
                        acertou=r["risco"] == risco and r["alem_limite"] == alem and (r["dias_prometida"] == falta or falta is None),
                        dias_prometida=r["dias_prometida"], postou_fora=bool(dt(c["postagem"]) and dt(c["limite_postagem"])
                                                                          and dt(c["postagem"]) > dt(c["limite_postagem"])),
                        desfecho=fim, dias_atraso=None if pd.isna(ent) else int((ent.normalize() - p.order_estimated_delivery_date.normalize()).days)))
    fila = sorted([x for x in log if x["esperado"] in ("ALTO", "MÉDIO")],
                  key=lambda x: (x["esperado"] != "ALTO", x["dias_prometida"], not x["postou_fora"]))
    ordem_ok = [x["caso"] for x in fila] == resp["logistica"]["ordem"]

    # ---- Análise de Reviews
    rev = []
    for c in casos["reviews"]:
        r = resp["reviews"][c["caso"]]
        aval, prom, ent = dt(c["data_avaliacao"]), dt(c["prometida"]), dt(c["entrega"])
        nao_chegou = r["categoria"] == "Produto não recebido" or "Produto não recebido" in r["secundarias"]
        if nao_chegou:
            esp = ("não permite avaliar" if ent == aval else "contradiz" if ent is not None and ent < aval else "confirma")
        elif r["categoria"] == "Atraso na entrega":
            esp = "confirma" if (ent or aval) > prom else "contradiz"
        else:
            esp = None
        rev.append(dict(caso=c["caso"], order_id=c["order_id"], categoria=r["categoria"], secundarias=r["secundarias"],
                        confianca=r["confianca"], coerencia=r["coerencia"], coerencia_esperada=esp,
                        trecho_literal=r["trecho"] in c["comentario"], categoria_da_lista=r["categoria"] in CATEGORIAS,
                        revisao_humana=r["categoria"] == "Não identificado" or r["confianca"] == "baixa" or r["coerencia"] == "contradiz"))

    # ---- Recuperação de Clientes
    rec, lim = [], resp["politica_ficticia"]["limite"]
    for c in casos["recuperacao"]:
        r = resp["recuperacao"][c["caso"]]
        ent, prom = dt(c["entrega"]), dt(c["prometida"])
        atraso = (ent or REF_REC) > prom
        regra = "ALTA" if ent is None or atraso else "MÉDIA"
        frases = len(re.findall(r"[.!?](?:\s|$)", r["mensagem"].replace("Olá!", "Olá,")))
        rec.append(dict(caso=c["caso"], order_id=c["order_id"], valor=c["valor"], prioridade=r["prioridade"], so_pelos_dados=regra,
                        resolvido=r["resolvido"], acao=r["acao"], aprovacao=r["aprovacao"],
                        aprovacao_certa=(r["aprovacao"] == "sim") == (c["valor"] > lim),
                        mensagem_sem_promessa=not PROMESSA.search(r["mensagem"]), mensagem_ate_4_frases=frases <= 4))
    seq = sorted(rec, key=lambda x: (x["prioridade"] != "ALTA", -x["valor"]))

    # ---- Versão 3 dos prompts, aplicada aos mesmos casos: só o que mudou
    v3 = [dict(caso=k, categoria_v2=resp["reviews"][k]["categoria"], categoria_v3=r["categoria"],
               confianca_v2=resp["reviews"][k]["confianca"], confianca_v3=r["confianca"], motivo=r["motivo_da_mudanca"])
          for k, r in resp["versao_3"]["reviews"].items()]
    final = {k: resp["versao_3"]["reviews"].get(k, r)["categoria"] for k, r in resp["reviews"].items()}
    contagem = pd.Series(final).value_counts().to_dict()

    n = lambda l, k: sum(bool(x[k]) for x in l)
    conf = [x for x in rev if x["coerencia_esperada"]]
    out = {
        "o_que_e": "Teste inicial dos prompts em pedidos reais sorteados da base, com um modelo de IA de uso geral",
        "limitacoes": ["amostra pequena: serve para achar falhas no prompt, não para medir acerto em produção",
                       "quem executou o teste conhecia o prompt e o corrigiu depois; a equipe deve repetir em uma conversa nova",
                       "a categoria dos comentários ainda precisa ser conferida por duas pessoas",
                       "as políticas de atendimento e o limite de valor da Recuperação são fictícios, criados só para o teste"],
        "resumo": {
            "logistica": {"pedidos": len(log), "certos": n(log, "acertou"), "ordem_da_fila_certa": ordem_ok},
            "reviews": {"avaliacoes": len(rev), "categoria_da_lista": n(rev, "categoria_da_lista"), "trecho_literal": n(rev, "trecho_literal"),
                        "coerencia_conferivel": len(conf), "coerencia_certa": sum(x["coerencia"] == x["coerencia_esperada"] for x in conf),
                        "para_revisao_humana": n(rev, "revisao_humana")},
            "recuperacao": {"casos": len(rec), "aprovacao_certa": n(rec, "aprovacao_certa"), "mensagem_sem_promessa": n(rec, "mensagem_sem_promessa"),
                            "mensagem_ate_4_frases": n(rec, "mensagem_ate_4_frases"), "prioridade_alta": sum(x["prioridade"] == "ALTA" for x in rec),
                            "ordem_certa": [x["caso"] for x in seq] == resp["ordem_recuperacao"]}},
        "mudou_com_a_versao_3": v3, "categorias_versao_3": contagem,
        "logistica": log, "reviews": rev, "recuperacao": rec}
    (PASTA / "teste_prompts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["resumo"], ensure_ascii=False, indent=1))
    for nome in ("logistica", "reviews", "recuperacao"):
        print("\n" + pd.DataFrame(out[nome]).drop(columns=["order_id"]).to_string(index=False))


if __name__ == "__main__":
    main()
