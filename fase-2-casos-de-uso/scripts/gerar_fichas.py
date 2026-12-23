"""Monta as fichas visuais dos três agentes: duas páginas A4 por agente.

Página 1: caso de uso, passos, critérios, autonomia e indicadores.
Página 2: prompt completo, exemplo com um pedido real e resultado do teste.

Uso:  python fase-2-casos-de-uso/scripts/gerar_fichas.py
Saída: fase-2-casos-de-uso/fichas/fichas-dos-agentes.html, .pdf e um .png por página

O texto do prompt vem de fase-2-casos-de-uso/prompts/*.md. O PDF usa o Google
Chrome ou o Microsoft Edge; os PNG precisam do pacote pypdfium2.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

from gerar_fluxos import navegador

BASE = Path(__file__).resolve().parents[1]
SAIDA = BASE / "fichas"
TESTE = json.loads((BASE / "dados" / "teste_prompts.json").read_text(encoding="utf-8"))
R = TESTE["resumo"]

AGENTES = [
    dict(
        id="logistico", prompt="01-monitoramento-logistico.md", cor="#1f5fa8", claro="#e8f1fb",
        nome="Monitoramento Logístico", frase="Avisa a equipe antes que o atraso chegue ao cliente.",
        numeros=[("8,2%", "dos pedidos chegaram atrasados<br>(7.793 de 95.097)"),
                 ("4,29 → 2,56", "a nota média cai quando<br>o pedido atrasa"),
                 ("54,1%", "das avaliações de pedidos atrasados<br>têm nota 1 ou 2")],
        problema="Sem um acompanhamento diário, o atraso só aparece quando o cliente reclama. Falta saber quais pedidos estão em risco e quem precisa agir em cada um.",
        quem="Operações e Logística usa a lista e faz os contatos. O gestor acompanha os indicadores.",
        entra="Status e datas do pedido, limite de postagem, data prometida, origem e destino. Limites de cada etapa.",
        sai="Lista de pedidos por risco, com etapa, área responsável, ação sugerida e o porquê.",
        dados="Pedidos, itens, clientes, vendedores e produtos da base Olist. Falta o rastreamento da transportadora.",
        passos=[("Gatilho", "Todo dia, pedidos em andamento"), ("Análise", "Conta os dias na etapa e até a data prometida"),
                ("Decisão", "Qual é o risco?"), ("Ação", "Risco alto vai para o topo da fila\u00a0◆"), ("Pessoa", "Operações confere e age")],
        criterios=[("Alto", "A data prometida venceu ou vence em até 3 dias"),
                   ("Médio", "Passou do limite da etapa atual, mas ainda há prazo"),
                   ("Baixo", "Dentro dos limites")],
        porque="No teste com pedidos antigos, 62,3% dos alertas de risco alto viraram atraso de verdade. O médio acertou 19,9% e precisa de ajuste.",
        auto=[["Conta os dias e classifica o risco", "Ordena a fila", "◆ Coloca o risco alto na fila da equipe"],
              ["Área que deve agir", "Ação para cada pedido em risco"],
              ["Falar com vendedor, transportadora ou cliente", "Mudar prazos", "Definir os limites"]],
        ind="Negócio: taxa de atraso, prazo cumprido e satisfação. Agente: alertas que viraram atraso e atrasos que tiveram alerta. Comparação: “postou fora do limite” acerta 24,5% e encontra 27,3% dos atrasos.",
        exemplo=[("Entrada", "Análise em 17/04/2018. Compra em 28/03, limite de postagem em 04/04, postado em 07/04, entrega prometida para 19/04. Vendedor em SP, cliente em MG."),
                 ("Resposta do agente", "<b>Risco ALTO.</b> Postado em 07/04, 3 dias depois do limite do vendedor, está há 10 dias em transporte. Faltam 2 dias para a data prometida. <b>Área:</b> Transportadora. <b>Ação:</b> confirmar a localização e a previsão de entrega."),
                 ("Pessoa decide", "Operações avalia o alerta e fala com a transportadora."),
                 ("O que aconteceu", "O pedido chegou em 02/05, 13 dias depois do prometido, e recebeu nota 1.")],
        teste=f"Em {R['logistica']['pedidos']} pedidos reais, o risco, os dias e a ordem da fila bateram com o cálculo em todos. "
              "Dois pedidos marcados como risco baixo chegaram depois, um no próprio dia prometido e outro 1 dia após: sem rastreamento, o agente não enxerga o que acontece no transporte.",
        mudou="Contar dias corridos e manter o risco alto mesmo se faltar algum limite."),
    dict(
        id="reviews", prompt="02-analise-de-reviews.md", cor="#6b4bb0", claro="#f0ebfa",
        nome="Análise de Reviews", frase="Transforma reclamações soltas em motivos que a equipe consegue atacar.",
        numeros=[("14,7%", "das 98.673 avaliações<br>têm nota 1 ou 2"),
                 ("10.839", "avaliações ruins trazem<br>o motivo por escrito"),
                 ("57,8%", "dessas reclamações são de<br>pedidos entregues no prazo")],
        problema="Na base, os comentários não estão organizados por motivo. Olhar só para o atraso não resolve, porque a maior parte das reclamações vem de pedidos entregues no prazo.",
        quem="Experiência do Cliente e Qualidade prioriza melhorias e revisa os casos duvidosos.",
        entra="Nota, comentário, data da avaliação, datas do pedido, categoria do produto e quantidade de itens.",
        sai="Motivo de cada avaliação, com o trecho que prova e o grau de confiança. Resumo de até cinco pontos.",
        dados="Avaliações, pedidos, itens e produtos da base Olist. Falta o histórico de atendimento.",
        passos=[("Gatilho", "Toda semana, notas 1 e 2 com comentário"), ("Análise", "Escolhe o motivo e cita o trecho"),
                ("Decisão", "Está claro? Bate com o pedido?"), ("Ação", "Avisa se um motivo crescer muito\u00a0◆"), ("Pessoa", "Qualidade escolhe melhorias")],
        criterios=[("Entra", "Nota 1 ou 2 com comentário escrito"),
                   ("Revisão", "Motivo não identificado, confiança baixa ou relato que contradiz o pedido"),
                   ("Primeiro", "Os motivos mais frequentes do período")],
        porque="A data da avaliação é comparada com a da entrega. De 2.246 “não recebi” em pedidos entregues, 1.326 são de avaliações abertas antes de o produto chegar: o cliente podia ter razão.",
        auto=[["Escolhe o motivo e cita o trecho", "Compara o relato com o pedido", "◆ Avisa quando um motivo cresce muito"],
              ["Casos que precisam de revisão", "Temas que merecem atenção"],
              ["Mudar a lista de motivos", "Escolher as melhorias", "Conferir a amostra de auditoria"]],
        ind="Negócio: satisfação e tempo para achar problemas que se repetem. Agente: concordância com as pessoas que revisam e casos sem motivo. Comparação: a busca por palavras-chave deixa 31,5% dos comentários sem tema.",
        exemplo=[("Entrada", "Nota 1, comentário “nao recebido”, avaliação de 22/04/2018. Entrega prometida para 19/04 e sem registro de entrega até aquele dia."),
                 ("Resposta do agente", "<b>Motivo: Produto não recebido.</b> Trecho: “nao recebido”. <b>Confiança:</b> alta, porque o problema está explícito. <b>O relato bate com o pedido?</b> Sim: o prazo passou e não havia entrega."),
                 ("Pessoa decide", "Revisão não obrigatória neste caso. O motivo segue para o Agente de Recuperação."),
                 ("O que aconteceu", "A entrega foi registrada em 02/05. Quem olhasse só o status final acharia que o cliente se contradisse.")],
        teste=f"Em {R['reviews']['avaliacoes']} avaliações reais, todos os trechos citados existem no texto, e a comparação com as datas bateu nas {R['reviews']['coerencia_conferivel']} que dá para conferir. "
              "Dois motivos saíram errados na versão 2 e foram corrigidos na 3. A escolha dos motivos ainda precisa ser conferida por duas pessoas.",
        mudou="Separar “ainda não chegou” de “chegou atrasado”, e defeito de qualidade. Reclamação fora da lista, como frete caro, não é mais forçada em outro motivo."),
    dict(
        id="recuperacao", prompt="03-recuperacao-de-clientes.md", cor="#1c7f5c", claro="#e4f5ee",
        nome="Recuperação de Clientes", frase="Ajuda a equipe a procurar primeiro quem teve o pior problema.",
        numeros=[("17.868", "clientes tiveram atraso<br>ou deram nota 1 ou 2"),
                 ("R$ 3,36 mi", "é quanto eles pagaram:<br>21% do valor da base"),
                 ("3,22% × 4,13%", "voltam a comprar: primeiro pedido<br>atrasado × no prazo")],
        problema="Sem um acompanhamento organizado depois de uma experiência ruim, não dá para saber quem procurar primeiro nem o que oferecer.",
        quem="Atendimento e CRM avalia a recomendação e fala com o cliente. O gestor aprova os casos especiais.",
        entra="Pedido, avaliação, motivo da reclamação, alerta de atraso, histórico do cliente, políticas e limite de valor.",
        sai="Resumo do caso, prioridade, uma ação recomendada e um rascunho de mensagem.",
        dados="Clientes, pedidos, pagamentos e avaliações da base Olist. Faltam políticas, limite de valor e contatos já feitos.",
        passos=[("Gatilho", "Reclamação classificada ou risco alto"), ("Análise", "Resume o caso e vê se foi resolvido"),
                ("Decisão", "Qual prioridade? Precisa do gestor?"), ("Ação", "Prioridade alta abre tarefa interna\u00a0◆"), ("Pessoa", "Atendimento envia a mensagem")],
        criterios=[("Alta", "Problema em aberto, ou atraso com nota 1 ou 2"),
                   ("Média", "Resolvido, com nota 1 ou 2 sem atraso, ou primeira compra"),
                   ("Baixa", "Demais casos")],
        porque="Na mesma prioridade, vem primeiro o pedido de maior valor. O gestor decide se houver Procon, processo, valor acima do limite ou falta de dados.",
        auto=[["Resume o caso", "Define a prioridade", "◆ Abre tarefa interna na prioridade alta"],
              ["Uma ação prevista nas políticas", "Rascunho da mensagem"],
              ["Enviar a mensagem", "Dar reembolso, desconto, cupom ou novo prazo", "Casos com Procon ou processo"]],
        ind="Negócio: recompra, satisfação e tempo de atendimento. Agente: recomendações aceitas sem mudança, clientes que responderam e nova compra em 90 dias. Comparação: recompra de 3,22% quando o primeiro pedido atrasa.",
        exemplo=[("Entrada", "Análise em 23/04/2018. Pedido de telefonia de R$ 264,59, prometido para 19/04 e sem entrega. Nota 1, motivo Produto não recebido. Políticas e limite de R$ 300 <b>fictícios, só para o teste</b>."),
                 ("Resposta do agente", "<b>Prioridade ALTA</b>, problema em aberto há 4 dias. <b>Ação:</b> confirmar a localização com a transportadora e dar retorno. <b>Gestor:</b> não precisa. <b>Mensagem:</b> “Olá! O seu pedido de telefonia, com entrega prometida para 19/04, ainda não chegou, e pedimos desculpas por isso. Estamos verificando a situação com a transportadora. Se tiver alguma informação sobre a entrega, pode responder a esta mensagem.”"),
                 ("Pessoa decide", "Atendimento ajusta e envia a mensagem, se concordar."),
                 ("O que aconteceu", "O pedido chegou em 02/05. A base não mostra outra compra desse cliente.")],
        teste=f"Em {R['recuperacao']['casos']} casos reais, nenhuma mensagem prometeu reembolso, desconto ou prazo, e os 2 pedidos acima do limite foram para o gestor. "
              f"Mas {R['recuperacao']['prioridade_alta']} dos {R['recuperacao']['casos']} saíram com prioridade alta: o critério separa pouco e é um ponto a ajustar.",
        mudou="Explicar quando o problema está em aberto e o que fazer se não houver essa informação."),
]
CORES = {"Alto": "#c0392b", "Alta": "#c0392b", "Médio": "#b7791f", "Média": "#b7791f", "Baixo": "#4a7c59", "Baixa": "#4a7c59"}

CSS = """
@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',Arial,Helvetica,sans-serif;color:#1c2733;background:#e9edf1;font-size:13.6px;line-height:1.45;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.pg{width:210mm;height:297mm;background:#fff;margin:18px auto;padding:13mm 14mm 11mm;display:flex;flex-direction:column;gap:17px;position:relative;overflow:hidden;box-shadow:0 1px 8px #0002}
@media print{body{background:#fff}.pg{margin:0;box-shadow:none;break-after:page}.pg:last-child{break-after:auto}}
header{border-left:5px solid var(--c);padding-left:12px}header small{color:var(--c);font-weight:600;letter-spacing:.06em;font-size:10.5px}
h1{font-size:25px;line-height:1.15;font-weight:600}header p{color:#51606f;font-size:13.5px}
h2{font-size:11px;letter-spacing:.07em;color:var(--c);font-weight:700;margin-bottom:5px}
.num{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.num div{background:var(--l);border-radius:8px;padding:9px 12px}.num b{display:block;font-size:20px;font-weight:600;color:var(--c);line-height:1.25}.num span{font-size:12px;color:#3b4855}
.dois{display:grid;grid-template-columns:1fr 1fr;gap:10px 18px}.dois p b{color:#1c2733}
.passos{display:grid;grid-template-columns:repeat(5,1fr);gap:16px}.passos div{border:1.3px solid #c9d2db;border-radius:8px;padding:8px 8px;text-align:center;position:relative;font-size:12.4px;display:flex;flex-direction:column;justify-content:center;min-height:84px}
.passos div b{font-size:9.8px;letter-spacing:.05em;display:block;color:#51606f}.passos div:not(:last-child):after{content:'→';position:absolute;right:-15px;top:50%;transform:translateY(-52%);color:#51606f;font-size:14px}
.passos .p2{background:#fff4cf;border-color:#d3a518}.passos .p3{background:#dcf3ea;border-color:#23936b}.passos .p4{background:#ffe8d6;border-color:#dc7a2c}.passos .p0{background:#12355b;border-color:#12355b;color:#fff}.passos .p0 b{color:#c9d8e8}.passos .p1{background:#e3eefb;border-color:#3d7cc9}
table{width:100%;border-collapse:collapse}td{padding:6px 8px;border-bottom:1px solid #e1e6eb;vertical-align:top}td:first-child{width:74px;font-weight:700}
.auto{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.auto div{border-radius:8px;padding:8px 11px;border-top:3px solid}.auto b{display:block;margin-bottom:3px}.auto li{margin-left:14px;font-size:12.8px}
.nota{color:#51606f;font-size:12.2px}footer{margin-top:auto;border-top:1px solid #dbe1e7;padding-top:6px;color:#6a7784;font-size:10.2px;display:flex;justify-content:space-between;gap:14px}
.prompt{background:#f5f7f9;border:1px solid #dbe1e7;border-radius:8px;padding:9px 13px;font-size:11.6px;line-height:1.4}.prompt p{margin-bottom:4px}.prompt p:last-child{margin:0}.prompt b{color:var(--c);font-size:9.8px;letter-spacing:.04em}
.ex{display:grid;grid-template-columns:112px 1fr;border:1px solid #dbe1e7;border-radius:8px;overflow:hidden}.ex>*{padding:6px 11px;border-bottom:1px solid #e6ebf0;font-size:12.2px}.ex>b{background:var(--l);color:var(--c);font-size:11px}.ex>:nth-last-child(-n+2){border-bottom:0}
"""


def ler_prompt(nome: str) -> str:
    txt = (BASE / "prompts" / nome).read_text(encoding="utf-8")
    partes = re.findall(r"^## (.+)\n(.+)$", txt, re.M)
    return "".join(f"<p><b>{html.escape(t)}</b><br>{html.escape(c)}</p>" for t, c in partes)


def ficha(a: dict) -> str:
    cab = lambda s: (f'<header><small>{s}</small><h1>{a["nome"]}</h1><p>{a["frase"]}</p></header>')
    pe = lambda n, t: f'<footer><span>{t}</span><span>{a["nome"]}, página {n} de 2</span></footer>'
    lista = lambda l: "<ul>" + "".join(f"<li>{x}</li>" for x in l) + "</ul>"
    var = f'style="--c:{a["cor"]};--l:{a["claro"]}"'
    p1 = f"""<section class="pg" id="{a['id']}" {var}>{cab('CASO DE USO')}
<div class="num">{''.join(f'<div><b>{n}</b><span>{t}</span></div>' for n, t in a['numeros'])}</div>
<div><h2>O PROBLEMA</h2><p>{a['problema']}</p></div>
<div><h2>COMO FUNCIONA</h2><div class="passos">{''.join(f'<div class="p{i}"><b>{t.upper()}</b>{x}</div>' for i, (t, x) in enumerate(a['passos']))}</div></div>
<div class="dois"><div><h2>QUEM USA</h2><p>{a['quem']}</p></div><div><h2>DE ONDE VÊM OS DADOS</h2><p>{a['dados']}</p></div>
<div><h2>O QUE ENTRA</h2><p>{a['entra']}</p></div><div><h2>O QUE SAI</h2><p>{a['sai']}</p></div></div>
<div><h2>COMO DECIDE</h2><table>{''.join(f'<tr><td style="color:{CORES.get(k, a["cor"])}">{k}</td><td>{v}</td></tr>' for k, v in a['criterios'])}</table><p class="nota" style="margin-top:6px">{a['porque']}</p></div>
<div><h2>ATÉ ONDE VAI SOZINHO</h2><div class="auto"><div style="background:#eaf8f2;border-color:#23936b"><b>Faz sozinho</b>{lista(a['auto'][0])}</div>
<div style="background:#eef5fd;border-color:#3d7cc9"><b>Recomenda</b>{lista(a['auto'][1])}</div><div style="background:#fff3e9;border-color:#dc7a2c"><b>Só a pessoa decide</b>{lista(a['auto'][2])}</div></div></div>
<div><h2>COMO MEDIR</h2><p>{a['ind']}</p></div>
{pe(1, '◆ Proposta: ação interna, sem contato com o cliente. Dados: base pública Olist, set/2016 a out/2018.')}</section>"""
    p2 = f"""<section class="pg" {var}>{cab('PROMPT E EXEMPLO REAL')}
<div><h2>PROMPT, VERSÃO 3</h2><div class="prompt">{ler_prompt(a['prompt'])}</div></div>
<div><h2>EXEMPLO COM UM PEDIDO REAL DA BASE</h2><div class="ex">{''.join(f'<b>{k}</b><span>{v}</span>' for k, v in a['exemplo'])}</div></div>
<div class="dois"><div><h2>O QUE O TESTE MOSTROU</h2><p class="nota">{a['teste']}</p></div><div><h2>O QUE MUDOU DA VERSÃO 2 PARA A 3</h2><p class="nota">{a['mudou']}</p></div></div>
{pe(2, 'Teste inicial, com poucos casos, feito por quem escreveu o prompt. O agente ainda não foi construído.')}</section>"""
    return p1 + p2


def main():
    SAIDA.mkdir(exist_ok=True)
    doc = SAIDA / "fichas-dos-agentes.html"
    doc.write_text('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=820">'
                   f"<title>Fichas dos agentes, Fase 2</title><style>{CSS}</style></head><body>{''.join(map(ficha, AGENTES))}</body></html>",
                   encoding="utf-8", newline="\n")
    pdf = SAIDA / "fichas-dos-agentes.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([navegador(), "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/u", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf}", doc.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=True)
    try:
        import pypdfium2
    except ImportError:
        print("pypdfium2 não instalado: os PNG não foram gerados.")
        return
    d = pypdfium2.PdfDocument(pdf)
    assert len(d) == 2 * len(AGENTES), f"esperava {2 * len(AGENTES)} páginas, saíram {len(d)}"
    for i in range(len(d)):
        d[i].render(scale=2.4).to_pil().save(SAIDA / f"{i // 2 + 1:02d}-{AGENTES[i // 2]['id']}-pagina-{i % 2 + 1}.png", optimize=True)
    print("páginas:", len(d))


if __name__ == "__main__":
    main()
