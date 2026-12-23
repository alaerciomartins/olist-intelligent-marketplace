"""Gera os gráficos prontos para o relatório da Fase 2 (PNG, fundo branco).

Lê a base analítica (00-dataset/data/gold) e os dois JSON de
fase-2-casos-de-uso/dados. Nenhum número é digitado à mão.

Uso:  python fase-2-casos-de-uso/scripts/gerar_graficos.py
Saída: fase-2-casos-de-uso/graficos/*.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
BASE = RAIZ / "fase-2-casos-de-uso"
SAIDA = BASE / "graficos"

AZUL, CINZA, LARANJA = "#1f5fbf", "#b4bcc6", "#c2570c"
TINTA, TINTA2, GRADE = "#1b232c", "#5b6673", "#e6e9ed"
plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 10.5,
                     "text.color": TINTA, "axes.edgecolor": GRADE, "axes.labelcolor": TINTA2,
                     "xtick.color": TINTA2, "ytick.color": TINTA2})


def br(x, casas=1) -> str:
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def figura(titulo, sub, alt=4.3):
    fig, ax = plt.subplots(figsize=(8, alt), dpi=200)
    fig.subplots_adjust(left=.09, right=.97, top=1 - .92 / alt, bottom=.86 / alt)
    fig.text(.03, 1 - .3 / alt, titulo, fontsize=13.5, fontweight="bold", va="center")
    fig.text(.03, 1 - .58 / alt, sub, fontsize=10, color=TINTA2, va="center")
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    return fig, ax


def salvar(fig, nome, nota):
    fig.text(.03, .035, f"Fonte: base histórica Olist (set/2016 a out/2018). {nota}",
             fontsize=8, color=TINTA2, va="bottom")
    fig.savefig(SAIDA / nome, facecolor="white")
    plt.close(fig)
    print(nome)


def colunas(ax, rotulos, valores, cores, fmt=lambda v: br(v) + "%", largura=.56):
    b = ax.bar(range(len(valores)), valores, width=largura, color=cores)
    for r, v in zip(b, valores):
        ax.text(r.get_x() + r.get_width() / 2, v + max(valores) * .02, fmt(v), ha="center", fontweight="bold")
    ax.set_xticks(range(len(valores)), rotulos)
    ax.set_yticks([])
    ax.set_ylim(0, max(valores) * 1.14)


def barras(ax, rotulos, valores, cores, fmt):
    y = range(len(valores))[::-1]
    ax.barh(list(y), valores, height=.6, color=cores)
    for i, v in zip(y, valores):
        ax.text(v + max(valores) * .012, i, fmt(v), va="center", fontweight="bold")
    ax.set_yticks(list(y), rotulos, color=TINTA)
    ax.set_xticks([])
    ax.set_xlim(0, max(valores) * 1.2)
    ax.spines["bottom"].set_visible(False)
    ax.figure.subplots_adjust(bottom=.5 / ax.figure.get_figheight())


def main():
    SAIDA.mkdir(exist_ok=True)
    f = pd.read_parquet(RAIZ / "00-dataset" / "data" / "gold" / "fct_pedidos.parquet")
    d = json.loads((BASE / "dados" / "dados_agentes.json").read_text(encoding="utf-8"))
    t = json.loads((BASE / "dados" / "teste_regras.json").read_text(encoding="utf-8"))
    s = f[f.sla_valido]
    atr = s.atrasado.astype(bool)

    # 1. Do total de pedidos aos atrasados
    fig, ax = figura("De 99 mil pedidos, 95 mil permitem medir o prazo",
                     "Pedidos que restam em cada etapa da preparação dos dados", 3.5)
    fig.subplots_adjust(left=.31)
    v = [len(f), int(f.entregue.sum()), len(s), int(atr.sum())]
    barras(ax, ["Pedidos na base", "Entregues", "Entregues com datas válidas", "Chegaram com atraso"], v,
           [CINZA, CINZA, AZUL, LARANJA], lambda x: br(x, 0))
    salvar(fig, "01-pedidos-usados-na-analise.png", "A taxa de 8,2% é atrasados sobre pedidos com datas válidas.")

    # 2. Notas baixas por faixa de atraso
    faixas = ["0-3d atraso", "3-7d atraso", "7-15d atraso", ">15d atraso"]
    b = [s[~atr].detrator.mean()] + [s[s.faixa_atraso == x].detrator.mean() for x in faixas]
    fig, ax = figura("Depois de 3 dias de atraso, a maioria das notas é 1 ou 2",
                     "Percentual de avaliações com nota 1 ou 2, por tempo de atraso")
    colunas(ax, ["No prazo", "Até 3 dias", "3 a 7 dias", "7 a 15 dias", "Mais de 15 dias"],
            [float(x) * 100 for x in b], [CINZA] + [AZUL] * 4)
    salvar(fig, "02-notas-baixas-por-tempo-de-atraso.png", "Mostra associação, e não causa.")

    # 3. Folga do prazo e atraso por estado
    g = s.groupby("customer_state").agg(n=("order_id", "size"), p=("prazo_prometido", "mean"),
                                        e=("lead_total", "mean"), a=("atrasado", "mean"))
    g = g[g.n >= 300]
    g["folga"], g["a"] = (g.p - g.e) / g.e * 100, g.a.astype(float) * 100
    fig, ax = figura("Estados com menos folga no prazo atrasam mais",
                     f"Cada ponto é um estado com 300 pedidos ou mais. Correlação: {br(g.folga.corr(g.a), 2)}", 4.6)
    ax.scatter(g.folga, g.a, s=58, color=[LARANJA if u in ("AL", "SP") else AZUL for u in g.index],
               edgecolor="white", linewidth=1.2, zorder=3)
    for u in ("AL", "MA", "SP", "RJ", "MG"):
        ax.annotate(u, (g.folga[u], g.a[u]), xytext=(7, 5), textcoords="offset points", fontweight="bold")
    ax.grid(color=GRADE)
    ax.set_xlabel("Folga: prazo prometido acima do tempo real de entrega (%)")
    ax.set_ylabel("Pedidos atrasados (%)")
    fig.subplots_adjust(bottom=.24)
    salvar(fig, "03-folga-do-prazo-e-atraso-por-estado.png", "Mostra associação, e não causa.")

    # 4. Tempo por etapa
    et = d["logistica"]["etapas_mediana_dias"]
    fig, ax = figura("Nos atrasos, o tempo extra está no transporte", "Mediana de dias em cada etapa do pedido")
    x = range(len(et))
    for desl, chave, cor, rot in ((-.19, "no prazo", CINZA, "Pedidos no prazo"), (.19, "atrasado", AZUL, "Pedidos atrasados")):
        vals = [e[chave] for e in et.values()]
        ax.bar([i + desl for i in x], vals, width=.36, color=cor, label=rot)
        for i, v in zip(x, vals):
            ax.text(i + desl, v + .5, br(v) if v >= .1 else "< 0,1", ha="center", fontweight="bold")
    ax.set_xticks(list(x), list(et))
    ax.set_yticks([])
    ax.legend(frameon=False, loc="upper left")
    salvar(fig, "04-tempo-por-etapa.png", "Pedidos com datas válidas (95.097).")

    # 5. Reclamações por situação do pedido
    sit, tot = d["reviews"]["situacao_do_pedido"], d["reviews"]["negativas_com_comentario"]
    ordem = ["no prazo", "atrasado", "não entregue", "sem data válida"]
    fig, ax = figura("Mais da metade das reclamações vem de pedidos entregues no prazo",
                     f"Situação do pedido nas {br(tot, 0)} avaliações com nota 1 ou 2 e comentário", 3.5)
    fig.subplots_adjust(left=.22)
    barras(ax, ["Entregue no prazo", "Entregue com atraso", "Não entregue", "Sem data válida"],
           [sit[k] / tot * 100 for k in ordem], [AZUL, CINZA, CINZA, CINZA], lambda v: br(v) + "%")
    salvar(fig, "05-reclamacoes-por-situacao-do-pedido.png", "Monitorar só o atraso não explica essas reclamações.")

    # 6. Temas das reclamações
    te = sorted(((k, v["total"]) for k, v in d["reviews"]["temas_palavra_chave"].items()), key=lambda z: -z[1])
    te.append(("Sem tema identificado", d["reviews"]["sem_palavra_chave"]))
    fig, ax = figura("Busca por palavras deixa quase 1 em cada 3 reclamações sem tema",
                     "Comentários com nota 1 ou 2 por tema. Um comentário pode ter mais de um tema", 4.9)
    fig.subplots_adjust(left=.31)
    barras(ax, [k for k, _ in te], [v for _, v in te], [CINZA] * (len(te) - 1) + [LARANJA], lambda v: br(v, 0))
    salvar(fig, "06-temas-das-reclamacoes.png", "Contagem exploratória por palavras-chave, não é a classificação do agente.")

    # 7. Recompra por experiência
    r = {x["grupo"]: x["recompra_pct"] for x in d["recuperacao"]["recompra_por_experiencia"]}
    gr = ["1º pedido no prazo", "1º pedido atrasado", "1ª nota 4 ou 5", "1ª nota 1 ou 2"]
    fig, ax = figura("Quem tem uma primeira experiência ruim volta menos",
                     "Clientes que compraram de novo, conforme a experiência no primeiro pedido")
    colunas(ax, ["Primeiro pedido\nno prazo", "Primeiro pedido\natrasado", "Primeira nota\n4 ou 5", "Primeira nota\n1 ou 2"],
            [r[k] for k in gr], [CINZA, AZUL, CINZA, AZUL], lambda v: br(v, 2) + "%")
    salvar(fig, "07-recompra-por-experiencia.png",
           f"{br(d['recuperacao']['coorte_clientes'], 0)} clientes com 1ª compra antes de mar/2018. Associação, e não causa.")

    # 8. Teste da regra de risco alto
    a = [z for z in t["logistica"]["alto_por_antecedencia"] if z["dias_antes"] in (1, 2, 3, 5, 7, 10)]
    base = t["logistica"]["linha_de_base_postagem_fora_do_limite"]
    fig, ax = figura("Avisar 3 dias antes acerta 6 em cada 10 alertas",
                     "Alertas que de fato viraram atraso: regra simples (laranja) e risco alto, por antecedência", 4.6)
    colunas(ax, [f"Postagem fora\ndo limite\n{br(base['alertas'], 0)} alertas"]
            + [f"{z['dias_antes']} dia{'s' if z['dias_antes'] > 1 else ''}\nantes\n{br(z['alertas'], 0)} alertas" for z in a],
            [base["precisao_pct"]] + [z["precisao_pct"] for z in a],
            [LARANJA] + [AZUL if z["dias_antes"] == 3 else CINZA for z in a])
    ax.tick_params(axis="x", labelsize=9)
    fig.subplots_adjust(bottom=.25)
    salvar(fig, "08-teste-da-regra-de-risco-alto.png", "Regra testada em 95.097 pedidos entregues, com datas válidas.")


if __name__ == "__main__":
    main()
