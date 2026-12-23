"""Gera os cinco fluxogramas da Fase 2, em .drawio (editável) e .png (relatório).

Cada caixa traz a etiqueta do que o enunciado pede no fluxo: gatilho, entradas,
decisão, ação do agente, interação humana e saída.

Uso:  python fase-2-casos-de-uso/scripts/gerar_fluxos.py
Saída: fase-2-casos-de-uso/fluxos/*.drawio e *.png

O PNG usa o Google Chrome ou o Microsoft Edge instalado no computador. Quem
editar um .drawio à mão deve levar a mudança para cá, senão ela se perde na
próxima geração.
"""
from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "fluxos"
LARGURA = 900

# tipo: (etiqueta, fundo, borda, texto)
TIPOS = {
    "gatilho": ("GATILHO", "#12355b", "#12355b", "#ffffff"),
    "entrada": ("ENTRADAS", "#eef1f5", "#8a97a6", "#1c2733"),
    "acao": ("AÇÃO DO AGENTE", "#e3eefb", "#3d7cc9", "#1c2733"),
    "decisao": ("DECISÃO", "#fff4cf", "#d3a518", "#1c2733"),
    "ativo": ("O AGENTE FAZ SOZINHO ◆", "#dcf3ea", "#23936b", "#1c2733"),
    "pessoa": ("PESSOA DECIDE", "#ffe8d6", "#dc7a2c", "#1c2733"),
    "saida": ("SAÍDA", "#ece6f8", "#7d5fc0", "#1c2733"),
    "registro": ("REGISTRO", "#ffffff", "#8a97a6", "#1c2733"),
    "fonte": ("", "#eef1f5", "#8a97a6", "#1c2733"),
    "futuro": ("", "#ffffff", "#8a97a6", "#1c2733"),
    "titulo": ("", "#12355b", "#12355b", "#ffffff"),
    "celula": ("", "#ffffff", "#c3ccd6", "#1c2733"),
}
LEGENDA = [("acao", "Agente"), ("decisao", "Decisão"), ("ativo", "Agente age sozinho"),
           ("pessoa", "Pessoa decide"), ("saida", "Saída")]


class Fluxo:
    def __init__(self, arquivo, titulo, sub, altura, nota="", legenda=True):
        self.arquivo, self.titulo, self.sub, self.altura = arquivo, titulo, sub, altura
        self.nota, self.legenda = nota, legenda
        self.nos, self.setas = {}, []

    def no(self, id, tipo, texto, x, y, w, h, etiqueta=None, fonte=15, alinhar="center", reto=False):
        self.nos[id] = dict(tipo=tipo, texto=texto, x=x, y=y, w=w, h=h, fonte=fonte, alinhar=alinhar, reto=reto,
                            etiqueta=TIPOS[tipo][0] if etiqueta is None else etiqueta)

    def seta(self, a, lado_a, b, lado_b, rotulo="", via=(), pos=None):
        """lado: c(ima), b(aixo), e(squerda), d(ireita). via: pontos intermediários."""
        self.setas.append(dict(a=a, la=lado_a, b=b, lb=lado_b, rotulo=rotulo, via=list(via), pos=pos))

    def ponto(self, id, lado):
        n = self.nos[id]
        fx, fy = {"c": (.5, 0), "b": (.5, 1), "e": (0, .5), "d": (1, .5)}[lado]
        return n["x"] + n["w"] * fx, n["y"] + n["h"] * fy, fx, fy


def conteudo(n):
    """HTML da caixa, igual no .drawio e no PNG."""
    et = n["etiqueta"]
    topo = f'<font style="font-size:11px"><b>{et}</b></font><br>' if et else ""
    return topo + n["texto"]


# ---------------------------------------------------------------- .drawio
def drawio(f: Fluxo) -> str:
    e = lambda s: html.escape(s, quote=True)
    c = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']

    def caixa(id, valor, estilo, x, y, w, h):
        c.append(f'<mxCell id="{id}" value="{e(valor)}" style="{estilo}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    txt = "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;whiteSpace=wrap;"
    caixa("titulo", f.titulo, txt + "fontSize=22;fontStyle=1;fontColor=#12355b;", 30, 18, 840, 30)
    caixa("subtitulo", f.sub, txt + "fontSize=14;fontColor=#51606f;", 30, 46, 840, 24)
    for id, n in f.nos.items():
        _, fundo, borda, cor = TIPOS[n["tipo"]]
        forma = {"decisao": "rhombus;spacingLeft=34;spacingRight=34;", "gatilho": "rounded=1;arcSize=50;"}.get(
            n["tipo"], "rounded=0;" if n["reto"] else "rounded=1;arcSize=10;")
        trac = "dashed=1;" if n["tipo"] in ("registro", "futuro") else ""
        esp = "spacingLeft=10;spacingRight=8;" if n["tipo"] != "decisao" else ""
        caixa(id, conteudo(n), f"{forma}{trac}{esp}whiteSpace=wrap;html=1;fillColor={fundo};strokeColor={borda};"
              f"fontColor={cor};fontSize={n['fonte']};align={n['alinhar']};verticalAlign=middle;strokeWidth=1.5;",
              n["x"], n["y"], n["w"], n["h"])
    for i, s in enumerate(f.setas):
        _, _, ax, ay = f.ponto(s["a"], s["la"])
        _, _, bx, by = f.ponto(s["b"], s["lb"])
        pts = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in s["via"])
        pts = f'<Array as="points">{pts}</Array>' if pts else ""
        c.append(f'<mxCell id="e{i}" value="" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;'
                 f'endArrow=block;endFill=1;strokeWidth=1.8;strokeColor=#4a5866;exitX={ax};exitY={ay};exitDx=0;exitDy=0;'
                 f'entryX={bx};entryY={by};entryDx=0;entryDy=0;" edge="1" parent="1" source="{s["a"]}" target="{s["b"]}">'
                 f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry></mxCell>')
        if s["rotulo"]:
            x, y = pos_rotulo(f, s)
            w = larg_rotulo(s["rotulo"])
            caixa(f"rot{i}", s["rotulo"], "text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;fontStyle=1;"
                  "fontSize=13;fontColor=#33414f;fillColor=none;strokeColor=none;", x - w / 2, y - 10, w, 20)
    y = f.altura - 46
    if f.legenda:
        x = 30
        for i, (tp, nome) in enumerate(LEGENDA):
            _, fundo, borda, _ = TIPOS[tp]
            caixa(f"leg{i}", "", f"rounded=1;fillColor={fundo};strokeColor={borda};", x, y + 3, 18, 14)
            caixa(f"legt{i}", nome, txt + "fontSize=12;fontColor=#51606f;", x + 24, y, 140, 20)
            x += 46 + 7.2 * len(nome)
    if f.nota:
        caixa("nota", f.nota, txt + "fontSize=12;fontColor=#51606f;", 30, y + (20 if f.legenda else 12), 840, 20)
    ids = [x.split('"')[1] for x in c]
    assert len(ids) == len(set(ids)), f"códigos repetidos em {f.arquivo}"
    return (f'<mxfile host="app.diagrams.net"><diagram name="{e(f.titulo)}" id="d1"><mxGraphModel dx="1000" dy="800" '
            f'grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            f'pageWidth="{LARGURA}" pageHeight="{f.altura}" math="0" shadow="0"><root>{"".join(c)}</root>'
            f'</mxGraphModel></diagram></mxfile>\n')


# ---------------------------------------------------------------- .png
def larg_rotulo(t):
    return 14 + 7.6 * len(t)


def linha(f, s):
    x1, y1, _, _ = f.ponto(s["a"], s["la"])
    x2, y2, _, _ = f.ponto(s["b"], s["lb"])
    return [(x1, y1), *s["via"], (x2, y2)]


def pos_rotulo(f, s):
    if s["pos"]:
        return s["pos"]
    (x1, y1), (x2, y2) = linha(f, s)[:2]
    if y1 == y2:                                   # linha horizontal: rótulo em cima
        return (x1 + x2) / 2, y1 - 13
    return x1 + larg_rotulo(s["rotulo"]) / 2 + 4, (y1 + y2) / 2 - 3


def pagina(f: Fluxo) -> str:
    o = []
    for n in f.nos.values():
        _, fundo, borda, cor = TIPOS[n["tipo"]]
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        trac = 'stroke-dasharray="6 4"' if n["tipo"] in ("registro", "futuro") else ""
        if n["tipo"] == "decisao":
            forma = f'<polygon points="{x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h} {x},{y+h/2}"'
            pad = 34
        else:
            r = h / 2 if n["tipo"] == "gatilho" else (0 if n["reto"] else 8)
            forma = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"'
            pad = 10
        o.append(f'{forma} fill="{fundo}" stroke="{borda}" stroke-width="1.5" {trac}/>'
                 f'<foreignObject x="{x}" y="{y}" width="{w}" height="{h}"><div class="c" style="color:{cor};'
                 f'font-size:{n["fonte"]}px;padding:0 {pad}px;text-align:{n["alinhar"]}"><div style="width:100%">'
                 f'{conteudo(n)}</div></div></foreignObject>')
    setas = []
    for s in f.setas:
        pts = " ".join(f"{x},{y}" for x, y in linha(f, s))
        setas.append(f'<polyline points="{pts}" fill="none" stroke="#4a5866" stroke-width="1.8" stroke-linejoin="round" marker-end="url(#p)"/>')
    for s in f.setas:
        if s["rotulo"]:
            x, y = pos_rotulo(f, s)
            setas.append(f'<text x="{x}" y="{y+4.5}" text-anchor="middle" font-size="13" font-weight="700" fill="#33414f">{s["rotulo"]}</text>')
    y, x = f.altura - 46, 30
    if f.legenda:
        for tp, nome in LEGENDA:
            _, fundo, borda, _ = TIPOS[tp]
            o.append(f'<rect x="{x}" y="{y+3}" width="18" height="14" rx="3" fill="{fundo}" stroke="{borda}"/>'
                     f'<text x="{x+24}" y="{y+14.5}" font-size="12" fill="#51606f">{nome}</text>')
            x += 46 + 7.2 * len(nome)
    if f.nota:
        o.append(f'<text x="30" y="{y+(34 if f.legenda else 26)}" font-size="12" fill="#51606f">{f.nota}</text>')
    return (f'<!DOCTYPE html><meta charset="utf-8"><style>*{{margin:0;box-sizing:border-box}}body{{background:#fff;font-family:Arial,Helvetica,sans-serif}}'
            f'svg{{display:block}}.c{{height:100%;display:flex;align-items:center;line-height:1.22}}</style>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{f.altura}" font-family="Arial,Helvetica,sans-serif">'
            f'<defs><marker id="p" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M0 0L10 5L0 10z" fill="#4a5866"/></marker></defs>'
            f'<text x="30" y="40" font-size="22" font-weight="700" fill="#12355b">{f.titulo}</text>'
            f'<text x="30" y="63" font-size="14" fill="#51606f">{f.sub}</text>{"".join(setas)}{"".join(o)}</svg>')


def navegador() -> str:
    for c in (shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chrome"),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if c and Path(c).exists():
            return c
    raise SystemExit("Chrome ou Edge não encontrado: os .drawio foram gerados, os .png não.")


# ---------------------------------------------------------------- conteúdo
NOTA = "◆ Proposta: ação interna, sem contato com o cliente. Os limites são confirmados pela equipe da operação."
C, W = 300, 300          # coluna do meio
E, D, L = 30, 660, 210   # colunas da esquerda e da direita


def arquitetura():
    f = Fluxo("01-arquitetura-fluxo-de-dados", "Arquitetura e fluxo de dados",
              "Da origem do dado até a decisão de uma pessoa", 910,
              "O tracejado indica o que a base histórica não tem e que a operação precisaria fornecer.", False)
    f.no("a1", "fonte", "Base pública da Olist no Kaggle, com 9 arquivos CSV e 99.441 pedidos (set/2016 a out/2018)", 30, 90, 540, 74, "1. ORIGEM")
    f.no("a2", "futuro", "Rastreamento, histórico de atendimento, políticas e limites", 600, 90, 270, 74, "DADOS A INTEGRAR")
    f.no("b", "acao", "Leitura dos arquivos por script, sem alterar o original. Cada carga pode ser refeita do zero.", 30, 196, 840, 62, "2. INGESTÃO")
    f.no("c", "acao", "Datas conferidas &nbsp;•&nbsp; avaliação mais recente de cada pedido &nbsp;•&nbsp; pagamentos e itens somados por pedido &nbsp;•&nbsp; cliente único &nbsp;•&nbsp; CEP com uma só localização", 30, 290, 840, 74, "3. TRATAMENTO E VALIDAÇÃO")
    f.no("d", "fonte", "Visão por pedido: prazos, atraso, nota, valor e rota. &nbsp; Visão por cliente: pedidos e recompra.", 30, 396, 840, 62, "4. BASE ANALÍTICA")
    xs = (30, 335, 640)
    for x, i, t, g in zip(xs, "132", ("Monitoramento Logístico", "Recuperação de Clientes", "Análise de Reviews"),
                          ("Usa status e datas do pedido. Aponta quem corre risco de atrasar.",
                           "Usa pedido, cliente e os avisos dos outros dois. Sugere como agir.",
                           "Usa nota, comentário e datas. Diz o motivo da reclamação.")):
        f.no("g" + i, "acao", f"<b>{t}</b><br>{g}", x, 500, 230, 124, "5. AGENTE")
    for x, i, t in zip(xs, "132", ("Operações e Logística contata e resolve", "Atendimento e CRM aprova e envia a mensagem",
                                   "Experiência do Cliente e Qualidade escolhe melhorias")):
        f.no("p" + i, "pessoa", t, x, 664, 230, 82, "6. PESSOA DECIDE")
    f.no("r", "registro", "O que foi aceito, recusado ou corrigido, e o que aconteceu depois. Mostra se cada agente acerta e o que ajustar.", 30, 796, 840, 70, "7. REGISTRO E MEDIÇÃO")
    f.seta("a1", "b", "b", "c", via=[(300, 180), (450, 180)])
    f.seta("a2", "b", "b", "c", via=[(735, 180), (450, 180)])
    f.seta("b", "b", "c", "c")
    f.seta("c", "b", "d", "c")
    for i, x in zip("132", (145, 450, 755)):
        f.seta("d", "b", "g" + i, "c", via=[] if i == "3" else [(450, 479), (x, 479)])
        f.seta("g" + i, "b", "p" + i, "c")
        f.seta("p" + i, "b", "r", "c", via=[] if i == "3" else [(x, 771), (450, 771)])
    f.seta("g1", "d", "g3", "e", "risco")
    f.seta("g2", "e", "g3", "d", "motivo")
    return f


def logistica():
    f = Fluxo("02-jornada-monitoramento-logistico", "Jornada do Monitoramento Logístico",
              "Avisa a equipe antes que o atraso chegue ao cliente", 1090, NOTA)
    f.no("g", "gatilho", "Todo dia: pedidos em andamento", C, 90, W, 62)
    f.no("i", "entrada", "Datas do pedido, limite de cada etapa e data da análise", C, 184, W, 70)
    f.no("d1", "decisao", "Datas e limites<br>completos?", C, 286, W, 110)
    f.no("h1", "pessoa", "Confere o pedido manualmente. O agente não estima datas.", D, 296, L, 90)
    f.no("a", "acao", "Identifica a etapa do pedido e conta os dias até a data prometida", C, 432, W, 74)
    f.no("d2", "decisao", "Qual é o<br>risco?", C, 538, W, 110)
    f.no("b", "acao", "Nada a fazer hoje. O pedido volta amanhã.", E, 552, L, 82)
    f.no("x", "ativo", "Põe o pedido no topo da fila da equipe e avisa o Agente de Recuperação", D, 538, L, 110)
    f.no("s", "saida", "Lista por prioridade: risco, área responsável, ação sugerida e o porquê", C, 700, W, 78)
    f.no("h2", "pessoa", "Operações e Logística confere, fala com vendedor ou transportadora e age", C, 812, W, 82)
    f.no("r", "registro", "Compara os alertas com os atrasos que aconteceram e ajusta os limites", C, 928, W, 74)
    f.seta("g", "b", "i", "c"); f.seta("i", "b", "d1", "c")
    f.seta("d1", "d", "h1", "e", "Não")
    f.seta("d1", "b", "a", "c", "Sim")
    f.seta("a", "b", "d2", "c")
    f.seta("d2", "e", "b", "d", "Baixo")
    f.seta("d2", "d", "x", "e", "Alto")
    f.seta("d2", "b", "s", "c", "Médio")
    f.seta("x", "b", "s", "d", via=[(765, 739)])
    f.seta("s", "b", "h2", "c"); f.seta("h2", "b", "r", "c")
    return f


def reviews():
    f = Fluxo("03-jornada-analise-de-reviews", "Jornada da Análise de Reviews",
              "Transforma reclamações soltas em motivos que a equipe consegue atacar", 1180, NOTA)
    f.no("g", "gatilho", "Toda semana: avaliações com nota 1 ou 2 e comentário", C, 90, W, 66)
    f.no("i", "entrada", "Nota, comentário, data da avaliação e dados do pedido", C, 188, W, 70)
    f.no("a", "acao", "Escolhe o motivo em uma lista fechada, cita o trecho que prova e diz o grau de confiança", C, 290, W, 86)
    f.no("d1", "decisao", "O motivo<br>está claro?", C, 408, W, 110)
    f.no("b", "acao", "Compara o relato com a situação do pedido no dia da avaliação", C, 556, W, 74)
    f.no("d2", "decisao", "O relato contradiz<br>o pedido?", C, 662, W, 110)
    f.no("h1", "pessoa", "Experiência do Cliente e Qualidade revisa o caso e corrige o motivo, se preciso", D, 526, L, 128)
    f.no("s", "saida", "Tabela com o motivo de cada avaliação e resumo de até cinco pontos", C, 812, W, 78)
    f.no("x", "ativo", "Envia o motivo ao Agente de Recuperação e avisa a equipe se uma reclamação crescer muito", E, 791, L, 120)
    f.no("h2", "pessoa", "Experiência do Cliente e Qualidade escolhe o que melhorar primeiro", C, 924, W, 78)
    f.no("r", "registro", "As correções das pessoas mostram quanto o agente acerta", C, 1036, W, 62)
    f.seta("g", "b", "i", "c"); f.seta("i", "b", "a", "c"); f.seta("a", "b", "d1", "c")
    f.seta("d1", "d", "h1", "c", "Não", via=[(765, 463)])
    f.seta("d1", "b", "b", "c", "Sim")
    f.seta("b", "b", "d2", "c")
    f.seta("d2", "d", "h1", "b", "Sim", via=[(765, 717)])
    f.seta("d2", "b", "s", "c", "Não")
    f.seta("h1", "d", "s", "d", via=[(885, 590), (885, 851)])
    f.seta("s", "e", "x", "d")
    f.seta("s", "b", "h2", "c"); f.seta("h2", "b", "r", "c")
    return f


def recuperacao():
    f = Fluxo("04-jornada-recuperacao-de-clientes", "Jornada da Recuperação de Clientes",
              "Ajuda a equipe a procurar primeiro quem teve o pior problema", 1190, NOTA)
    f.no("g", "gatilho", "Chega uma reclamação classificada ou um aviso de risco alto", C, 90, W, 66)
    f.no("i", "entrada", "Pedido, avaliação, histórico do cliente, políticas de atendimento e limite de valor", C, 188, W, 78)
    f.no("a", "acao", "Resume o caso em uma frase e define a prioridade: alta, média ou baixa", C, 298, W, 78)
    f.no("x", "ativo", "Se a prioridade é alta, abre uma tarefa interna para a equipe", E, 291, L, 92)
    f.no("d1", "decisao", "O problema já<br>foi resolvido?", C, 408, W, 110)
    f.no("b", "acao", "Recomenda resolver o problema antes de qualquer oferta", E, 418, L, 90)
    f.no("s", "saida", "Uma ação prevista nas políticas e um rascunho de mensagem, sem prometer nada", C, 566, W, 82)
    f.no("d2", "decisao", "Precisa do<br>gestor?", C, 682, W, 110)
    f.no("h1", "pessoa", "Gestor avalia quando:<br>• cita Procon ou processo<br>• valor acima do limite<br>• faltam dados ou políticas", D, 672, L, 130, alinhar="left", fonte=14)
    f.no("h2", "pessoa", "Atendimento e CRM ajusta a mensagem e fala com o cliente", C, 838, W, 78)
    f.no("r", "registro", "Recomendação aceita ou não, resposta do cliente e nova compra em 90 dias", C, 950, W, 78, "REGISTRO")
    f.no("k", "futuro", "O agente nunca fala com o cliente nem promete reembolso, desconto, cupom ou novo prazo.", C, 1062, W, 62, "LIMITE", fonte=13)
    f.seta("g", "b", "i", "c"); f.seta("i", "b", "a", "c")
    f.seta("a", "e", "x", "d")
    f.seta("a", "b", "d1", "c")
    f.seta("d1", "e", "b", "d", "Não")
    f.seta("d1", "b", "s", "c", "Sim")
    f.seta("b", "b", "s", "e", via=[(135, 607)])
    f.seta("s", "b", "d2", "c")
    f.seta("d2", "d", "h1", "e", "Sim")
    f.seta("d2", "b", "h2", "c", "Não")
    f.seta("h1", "b", "h2", "d", via=[(765, 877)])
    f.seta("h2", "b", "r", "c")
    return f


def autonomia():
    f = Fluxo("05-autonomia-dos-agentes", "Autonomia dos agentes",
              "O que cada agente faz sozinho, o que recomenda e o que só uma pessoa decide", 800,
              "◆ Proposta: ação interna, sem contato com o cliente. Os limites são confirmados pela equipe da operação.", False)
    xs, ws = (30, 180, 412, 644), (150, 232, 232, 226)
    for i, (x, w, tp, t) in enumerate(zip(xs, ws, ("titulo", "ativo", "acao", "pessoa"),
                                          ("Agente", "Faz sozinho", "Recomenda e a pessoa aprova", "Só a pessoa decide"))):
        f.no(f"c{i}", tp, f"<b>{t}</b>", x, 90, w, 50, "", reto=True)
    linhas = [
        ("Monitoramento Logístico", 132,
         "• Calcula os dias até a data prometida<br>• Classifica o risco e ordena a fila<br>• ◆ Coloca o alerta de risco alto na fila da equipe",
         "• Área que deve agir: Financeiro, Vendedor ou Transportadora<br>• Ação para cada pedido em risco",
         "• Falar com vendedor, transportadora ou cliente<br>• Mudar prazos<br>• Definir os limites de cada etapa"),
        ("Análise de Reviews", 142,
         "• Escolhe o motivo e cita o trecho que prova<br>• Compara o relato com o pedido<br>• ◆ Avisa a equipe quando um motivo cresce muito",
         "• Casos que precisam de revisão: motivo não identificado, confiança baixa ou contradição<br>• Temas que merecem atenção",
         "• Mudar a lista de motivos<br>• Escolher as melhorias<br>• Conferir a amostra que mede o acerto"),
        ("Recuperação de Clientes", 142,
         "• Resume o caso<br>• Define a prioridade<br>• ◆ Abre tarefa interna nos casos de prioridade alta",
         "• Uma ação prevista nas políticas<br>• Rascunho da mensagem, sem prometer reembolso, desconto, cupom ou prazo",
         "• Enviar a mensagem<br>• Dar reembolso, desconto, cupom ou novo prazo<br>• Casos com Procon, processo ou valor acima do limite"),
    ]
    y = 140
    for j, (nome, h, *cels) in enumerate(linhas):
        f.no(f"n{j}", "celula", f"<b>{nome}</b>", xs[0], y, ws[0], h, reto=True)
        for i, t in enumerate(cels):
            f.no(f"v{j}{i}", "celula", t, xs[i + 1], y, ws[i + 1], h, alinhar="left", fonte=14, reto=True)
        y += h
    f.altura = y + 50
    return f


def main():
    fluxos = [arquitetura(), logistica(), reviews(), recuperacao(), autonomia()]
    for f in fluxos:
        (SAIDA / f"{f.arquivo}.drawio").write_text(drawio(f), encoding="utf-8", newline="\n")
    exe = navegador()
    with tempfile.TemporaryDirectory() as tmp:
        procs = []
        for i, f in enumerate(fluxos):
            p = Path(tmp) / f"{i}.html"
            p.write_text(pagina(f), encoding="utf-8")
            procs.append(subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/u{i}",
                                           "--force-device-scale-factor=2", f"--window-size={LARGURA},{f.altura}",
                                           f"--screenshot={SAIDA / (f.arquivo + '.png')}", p.as_uri()],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for p in procs:
            p.wait(60)
    for f in fluxos:
        png = SAIDA / f"{f.arquivo}.png"
        print(png.name, f"{png.stat().st_size // 1024} KB" if png.exists() else "FALHOU")


if __name__ == "__main__":
    main()
