"""Monta o painel HTML da Fase 2 a partir de dados/dados_agentes.json.

Saída: fase-2-casos-de-uso/painel/painel-fase-2-agentes.html (arquivo único,
abre offline, sem bibliotecas externas).

Uso:  python fase-2-casos-de-uso/scripts/gerar_painel.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "fase-2-casos-de-uso" / "dados" / "dados_agentes.json"
SAIDA = RAIZ / "fase-2-casos-de-uso" / "painel" / "painel-fase-2-agentes.html"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Painel Fase 2 · Os dados por trás de cada agente</title>
<style>
:root{
  color-scheme: light;
  --page:#f9f9f9; --surface:#ffffff; --ink:#191919; --ink2:#666666;
  --grid:#e7e7e7; --axis:#c2c2c2; --ring:rgba(11,11,11,.10);
  --s1:#257de0; --s2:#f47230; --s3:#00b894;
  --tint:#eef4fc; --warn-bg:#fff6e5;
}
@media (prefers-color-scheme: dark){
  :root{ color-scheme: dark;
    --page:#0b0b0b; --surface:#191919; --ink:#efefef; --ink2:#9c9c9c;
    --grid:#303030; --axis:#474747; --ring:rgba(255,255,255,.10);
    --s1:#338ced; --s2:#e76624; --s3:#00a888; --tint:#16263a; --warn-bg:#2c2412; }
}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{padding:28px 32px 8px;max-width:1180px;margin:0 auto}
header .kicker{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);font-weight:600}
h1{font-size:28px;margin:4px 0 6px;line-height:1.2}
header p{margin:0;color:var(--ink2);max-width:860px}
nav{position:sticky;top:0;z-index:5;background:var(--page);border-bottom:1px solid var(--grid)}
nav .in{max-width:1180px;margin:0 auto;padding:0 24px;display:flex;gap:4px;flex-wrap:wrap}
nav button{font:inherit;font-weight:600;background:none;border:0;border-bottom:3px solid transparent;color:var(--ink2);padding:12px 12px 9px;cursor:pointer}
nav button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--ink)}
nav button:focus-visible{outline:2px solid var(--s1);outline-offset:-2px}
main{max-width:1180px;margin:0 auto;padding:20px 32px 60px}
section.tab{display:none} section.tab.on{display:block}
h2{font-size:22px;margin:8px 0 4px;line-height:1.25}
h3{font-size:16px;margin:0 0 8px}
.lead{color:var(--ink2);margin:0 0 18px;max-width:900px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:0 0 20px}
.tile{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:16px 18px}
.tile .v{font-size:32px;font-weight:700;line-height:1.1}
.tile .l{color:var(--ink2);font-size:14px;margin-top:6px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:16px;margin-bottom:16px}
.card{background:var(--surface);border:1px solid var(--ring);border-radius:10px;padding:18px 20px;margin-bottom:16px}
.card .sub{color:var(--ink2);font-size:13px;margin:-4px 0 10px}
.chart{width:100%;position:relative}
.chart svg{display:block;overflow:visible}
.chart text{fill:var(--ink2);font-size:12px}
.chart .val{fill:var(--ink);font-size:12px;font-variant-numeric:tabular-nums}
.chart .lab{fill:var(--ink);font-size:13px}
.legend{display:flex;gap:16px;font-size:13px;color:var(--ink2);margin:0 0 6px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.tip{position:absolute;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--ring);box-shadow:0 4px 14px rgba(0,0,0,.12);border-radius:8px;padding:8px 10px;font-size:13px;white-space:nowrap;display:none;z-index:4}
.tip b{font-variant-numeric:tabular-nums}
details{margin-top:8px;font-size:13px} summary{cursor:pointer;color:var(--ink2)}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--grid);vertical-align:top}
th{font-weight:700;border-bottom:1px solid var(--axis)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.impl{background:var(--tint);border-radius:10px;padding:16px 20px;margin-bottom:16px}
.impl h3{margin-bottom:6px} .impl ol{margin:0;padding-left:20px} .impl li{margin:6px 0}
.agent{display:inline-flex;align-items:center;gap:8px;font-weight:700}
.agent i{width:12px;height:12px;border-radius:50%;display:inline-block}
.note{background:var(--warn-bg);border-radius:8px;padding:10px 14px;font-size:14px;margin:0 0 16px}
.cols3{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.cols3 ul{margin:6px 0 0;padding-left:18px} .cols3 li{margin:5px 0}
.chip{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:99px;border:1px solid var(--ring)}
.chip.ok{background:#e3f4e6;color:#0b5b18} .chip.mid{background:#fff1d6;color:#7a4a00} .chip.no{background:#fde4e4;color:#8f1d1d}
@media (prefers-color-scheme: dark){ .chip.ok{background:#173a1d;color:#9fe0a8} .chip.mid{background:#3a2c0f;color:#f3cf86} .chip.no{background:#3d1717;color:#f3a3a3} }
code{font-size:13px;background:var(--grid);padding:1px 5px;border-radius:4px}
footer{color:var(--ink2);font-size:13px;max-width:1180px;margin:0 auto;padding:0 32px 40px}
</style>
</head>
<body>
<header>
  <div class="kicker">Tech Challenge FIAP · Olist Intelligent Marketplace · Fase 2</div>
  <h1>Os dados por trás de cada agente</h1>
  <p>Uma leitura do dataset voltada para os três agentes aprovados na Fase 1. Cada número traz a regra que o produziu, na aba Rastreabilidade. Base histórica de set/2016 a out/2018: os resultados descrevem o passado e servem para desenhar regras, não para prever a operação atual.</p>
</header>
<nav><div class="in" role="tablist">
  <button role="tab" data-t="geral" aria-selected="true">Visão geral</button>
  <button role="tab" data-t="log">Monitoramento Logístico</button>
  <button role="tab" data-t="rev">Análise de Reviews</button>
  <button role="tab" data-t="rec">Recuperação de Clientes</button>
  <button role="tab" data-t="ras">Rastreabilidade</button>
</div></nav>
<main>

<section class="tab on" id="geral">
  <h2>Os dados mostram o que cada agente precisa vigiar</h2>
  <p class="lead">Quatro achados novos, calculados para a Fase 2, que mudam o desenho dos agentes.</p>
  <div class="tiles">
    <div class="tile"><div class="v" id="g1"></div><div class="l">de chance de atraso quando o vendedor posta depois do prazo dele, contra <span id="g1b"></span> quando posta no prazo</div></div>
    <div class="tile"><div class="v" id="g2"></div><div class="l">das reclamações escritas (nota 1 ou 2) vêm de pedidos entregues no prazo</div></div>
    <div class="tile"><div class="v" id="g3"></div><div class="l">menos recompra quando o primeiro pedido do cliente atrasa</div></div>
    <div class="tile"><div class="v" id="g4"></div><div class="l">pagos em pedidos com atraso ou nota 1 ou 2, <span id="g4b"></span> do valor total</div></div>
  </div>
  <div class="cols3">
    <div class="card"><div class="agent"><i style="background:var(--s1)"></i>Monitoramento Logístico</div>
      <ul><li>A postagem atrasada é o sinal mais forte, mas só aparece em <b id="gl1"></b> dos atrasos.</li>
      <li>O restante acontece no transporte: sem rastreamento da transportadora, o agente perde a maior parte.</li>
      <li><b id="gl2"></b> vendedores concentram metade dos atrasos.</li></ul></div>
    <div class="card"><div class="agent"><i style="background:var(--s3)"></i>Análise de Reviews</div>
      <ul><li>Reclamação não é sinônimo de atraso: a maioria fala de produto (incompleto, com defeito, errado).</li>
      <li>Palavras-chave deixam <b id="gr1"></b> dos comentários sem tema. Isso justifica um agente que interpreta texto.</li>
      <li>"Não recebi" em pedido entregue exige comparar datas antes de apontar contradição.</li></ul></div>
    <div class="card"><div class="agent"><i style="background:var(--s2)"></i>Recuperação de Clientes</div>
      <ul><li>O maior grupo é o de nota baixa sem atraso (<b id="gc1"></b> pedidos): o gatilho não pode depender só da logística.</li>
      <li>Recompra é rara (<b id="gc2"></b> na coorte) e cai com atraso.</li>
      <li>Metade das recompras em outro dia acontece em até <b id="gc3"></b> dias: é a janela para medir o efeito.</li></ul></div>
  </div>
  <div class="note">Associação não é causa. Os números mostram onde os problemas se concentram e ajudam a justificar regras e prioridades; a eficácia de cada agente só pode ser medida com teste (Fase 3).</div>
</section>

<section class="tab" id="log">
  <h2>Postar depois do prazo multiplica o risco por <span id="l_mult"></span>, mas a maioria dos atrasos nasce no transporte</h2>
  <p class="lead">Base: <span id="l_base"></span> pedidos com datas válidas para medir prazo, dos quais <span id="l_atr"></span> chegaram com atraso (<span id="l_taxa"></span>).</p>
  <div class="tiles">
    <div class="tile"><div class="v" id="l1"></div><div class="l">dos pedidos postados depois do limite atrasaram (<span id="l1b"></span> pedidos nessa situação)</div></div>
    <div class="tile"><div class="v" id="l2"></div><div class="l">dos atrasos tiveram postagem fora do prazo; os demais atrasaram depois da postagem</div></div>
    <div class="tile"><div class="v" id="l3"></div><div class="l">vendedores (<span id="l3b"></span> do total) somam metade de todos os atrasos</div></div>
    <div class="tile"><div class="v" id="l4"></div><div class="l">pedidos ainda em andamento no fim da base: o tipo de pedido que o agente vai monitorar</div></div>
  </div>
  <div class="grid2">
    <div class="card"><h3>Pedidos atrasados perdem tempo principalmente no transporte</h3><div class="sub">Mediana de dias em cada etapa</div><div class="chart" id="c_etapas"></div></div>
    <div class="card"><h3>A taxa de atraso variou de 1% a 21% conforme o mês</h3><div class="sub">Taxa de atraso por mês de compra (%), meses completos</div><div class="chart" id="c_mensal"></div></div>
  </div>
  <div class="card"><h3>Estados do Norte e Nordeste têm até 4 vezes a taxa de São Paulo</h3><div class="sub">Taxa de atraso por estado do cliente (%), estados com pelo menos 300 pedidos</div><div class="chart" id="c_estados"></div></div>
  <div class="impl"><h3>O que isso muda no desenho do agente</h3><ol>
    <li><b>Regra de risco baseada em evidência:</b> pedido postado depois do limite do vendedor sobe de nível. Na base, esse grupo atrasa <span id="li1"></span> vezes mais.</li>
    <li><b>Dado externo é obrigatório:</b> os outros atrasos acontecem com a postagem em dia. Sem o rastreamento da transportadora, o agente não enxerga a maior parte do problema. Registrar como dependência da Fase 3.</li>
    <li><b>Parâmetros por período:</b> a taxa subiu em nov/2017 e em fev–mar/2018. Limites fixos geram excesso de alertas nos picos; os parâmetros precisam de revisão periódica pela equipe.</li>
    <li><b>Destino pesa mais que categoria:</b> entre categorias grandes a taxa só varia de <span id="li4a"></span> a <span id="li4b"></span>; entre estados varia de <span id="li4c"></span> a <span id="li4d"></span>. Também há diferença entre envio no mesmo estado (<span id="li4e"></span>) e para outro estado (<span id="li4f"></span>).</li>
    <li><b>Concentração em poucos vendedores:</b> o histórico do vendedor pode entrar no cálculo de risco. Conversar com o vendedor continua sendo decisão da equipe.</li>
  </ol></div>
  <div class="card"><h3>Campos que o agente usa e o que falta</h3><table><tr><th>Usa da base</th><th>Falta, a integrar</th></tr><tr><td>Status do pedido; datas de compra, aprovação, postagem, entrega e prazo prometido; prazo limite de postagem do vendedor; estado do cliente e do vendedor; categoria</td><td>Rastreamento da transportadora em tempo real; parâmetros por etapa definidos pela operação; histórico de alertas aceitos e rejeitados</td></tr></table></div>
</section>

<section class="tab" id="rev">
  <h2><span id="r_t"></span> das reclamações escritas vêm de pedidos entregues no prazo</h2>
  <p class="lead">Base: <span id="r_base"></span> avaliações com nota 1 ou 2 e comentário escrito, cruzadas com a situação do pedido.</p>
  <div class="tiles">
    <div class="tile"><div class="v" id="r1"></div><div class="l">das reclamações escritas são de pedidos atrasados. A maior parte do problema não é logística</div></div>
    <div class="tile"><div class="v" id="r2"></div><div class="l">dos comentários não têm nenhuma das palavras-chave testadas</div></div>
    <div class="tile"><div class="v" id="r3"></div><div class="l">comentários "não recebi" em pedidos registrados como entregues</div></div>
    <div class="tile"><div class="v" id="r4"></div><div class="l">desses foram escritos antes da data de entrega registrada, então não são contradição</div></div>
  </div>
  <div class="grid2">
    <div class="card"><h3>Situação do pedido nas reclamações escritas</h3><div class="sub">Avaliações nota 1 ou 2 com comentário</div><div class="chart" id="c_sit"></div></div>
    <div class="card"><h3>Pedidos no prazo concentram as queixas de produto</h3><div class="sub">Comentários com palavras-chave de cada tema. Exploratório: um comentário pode cair em mais de um tema</div><div class="chart" id="c_temas"></div></div>
  </div>
  <div class="card"><h3>Móveis de escritório têm a maior proporção de notas 1 ou 2</h3><div class="sub">% de avaliações com nota 1 ou 2 por categoria, categorias com pelo menos 1.000 avaliações (10 maiores)</div><div class="chart" id="c_cat"></div></div>
  <div class="impl"><h3>O que isso muda no desenho do agente</h3><ol>
    <li><b>A regra do prompt da Fase 1 tem base nos dados:</b> "não presuma que toda nota baixa foi causada por atraso". A maioria das reclamações vem de pedidos no prazo, com temas de produto.</li>
    <li><b>Por que um agente e não uma lista de palavras:</b> palavras-chave deixam quase um terço sem tema e não entendem negação nem ironia. O agente interpreta o texto, cita o trecho e informa a confiança; baixa confiança vai para revisão humana.</li>
    <li><b>Checar a coerência por datas:</b> antes de marcar contradição em um "não recebi", comparar a data da avaliação com a data de entrega registrada.</li>
    <li><b>Indicador de concordância:</b> proposta de duas pessoas classificarem a mesma amostra (por exemplo, 200 comentários) com as nove categorias, para comparar depois com o agente.</li>
  </ol></div>
  <div class="card"><h3>Campos que o agente usa e o que falta</h3><table><tr><th>Usa da base</th><th>Falta, a integrar</th></tr><tr><td>Nota, título e texto do comentário, data da avaliação; situação do pedido e dias de atraso; data de entrega registrada; categoria do produto e quantidade de itens</td><td>Lista oficial de categorias mantida pela Qualidade; amostra rotulada por pessoas para medir concordância</td></tr></table></div>
</section>

<section class="tab" id="rec">
  <h2>Quando o primeiro pedido atrasa, a recompra cai <span id="c_t"></span></h2>
  <p class="lead">Coorte de <span id="c_base"></span> clientes com a primeira compra antes de mar/2018, o que garante pelo menos sete meses de observação. A recompra geral da base é <span id="c_geral"></span>.</p>
  <div class="tiles">
    <div class="tile"><div class="v" id="k1"></div><div class="l">clientes com experiência negativa (atraso ou nota 1 ou 2)</div></div>
    <div class="tile"><div class="v" id="k2"></div><div class="l">pagos nesses pedidos</div></div>
    <div class="tile"><div class="v" id="k3"></div><div class="l">dias até a segunda compra (mediana, sem contar compras no mesmo dia)</div></div>
    <div class="tile"><div class="v" id="k4"></div><div class="l">das recompras em outro dia acontecem em até 90 dias</div></div>
  </div>
  <div class="grid2">
    <div class="card"><h3>Recompra por experiência no primeiro pedido</h3><div class="sub">% de clientes da coorte que compraram de novo</div><div class="chart" id="c_recompra"></div></div>
    <div class="card"><h3>Nota baixa sem atraso é o maior grupo de experiência negativa</h3><div class="sub">Pedidos por tipo de experiência negativa</div><div class="chart" id="c_comp"></div></div>
  </div>
  <div class="impl"><h3>O que isso muda no desenho do agente</h3><ol>
    <li><b>Gatilho com duas portas:</b> o caso entra pela nota baixa (vinda do Agente de Reviews) ou pelo atraso (vindo do Agente Logístico). Só a logística deixaria de fora o maior grupo.</li>
    <li><b>Janela para medir:</b> definir o indicador de recompra em uma janela fixa, por exemplo 90 dias, e comparar com quem não recebeu acompanhamento.</li>
    <li><b>Prioridade explicável:</b> valor do pedido, gravidade do problema e se é a primeira compra são critérios que a equipe consegue auditar.</li>
    <li><b>Limite do agente:</b> o efeito medido é pequeno em pontos percentuais e é associação. A ação e qualquer compensação continuam com Atendimento e CRM.</li>
  </ol></div>
  <div class="card"><h3>Campos que o agente usa e o que falta</h3><table><tr><th>Usa da base</th><th>Falta, a integrar</th></tr><tr><td>Identificador único do cliente; histórico de pedidos; valor pago; nota e comentário; saídas dos agentes de Logística e de Reviews</td><td>Histórico de atendimento e contatos; políticas de atendimento e limites de alçada; resultado das ações (aceita, recusada, cliente respondeu)</td></tr></table></div>
</section>

<section class="tab" id="ras">
  <h2>Cada número deste painel pode ser recalculado</h2>
  <p class="lead">Para recalcular tudo: <code>python fase-2-casos-de-uso/scripts/dados_agentes.py</code> e depois <code>python fase-2-casos-de-uso/scripts/gerar_painel.py</code>. Os scripts leem só a base analítica preparada na Fase 1 (pasta <code>00-dataset/data</code>) e não gravam texto de comentários.</p>
  <div class="card"><table id="t_ras"></table></div>
</section>
</main>
<footer>Fonte: Brazilian E-Commerce Public Dataset by Olist (Kaggle), set/2016 a out/2018, preparado pelos scripts do projeto. Painel gerado por <code>gerar_painel.py</code>.</footer>
<div class="tip" id="tip"></div>
<script>
const D = __DADOS__;
const nf = (v,d=0)=> Number(v).toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
const pc = (v,d=1)=> nf(v,d)+'%';
const $ = id => document.getElementById(id);
const set = (id,t)=>{ const e=$(id); if(e) e.textContent=t; };
const L=D.logistica, R=D.reviews, C=D.recuperacao;
const brl = v => 'R$ '+nf(v/1e6,2).replace(/,(\d\d)$/,',$1')+' mi';

// textos
set('g1',pc(L.atraso_se_postou_depois_do_limite)); set('g1b',pc(L.atraso_se_postou_no_limite));
set('g2',pc(R.negativas_no_prazo_pct)); set('g3',pc(C.queda_recompra_atraso_pct,0));
set('g4',brl(C.valor_experiencia_negativa)); set('g4b',pc(C.valor_experiencia_negativa/C.valor_total*100,0));
set('gl1',pc(L.atrasos_com_postagem_atrasada_pct,0)); set('gl2',nf(L.vendedores_metade_dos_atrasos));
set('gr1',pc(R.sem_palavra_chave_pct,0)); set('gc1',nf(C.composicao['Só nota 1-2']));
set('gc2',pc(C.recompra_por_experiencia[0].recompra_pct)); set('gc3',nf(C.dias_ate_2a_compra_mediana_sem_mesmo_dia));
const mult = L.atraso_se_postou_depois_do_limite/L.atraso_se_postou_no_limite;
set('l_mult',nf(mult,1)); set('li1',nf(mult,1));
set('l_base',nf(L.pedidos_validos)); set('l_atr',nf(L.atrasados)); set('l_taxa',pc(L.taxa_atraso));
set('l1',pc(L.atraso_se_postou_depois_do_limite)); set('l1b',nf(L.pedidos_postados_depois_do_limite));
set('l2',pc(L.atrasos_com_postagem_atrasada_pct,0)); set('l3',nf(L.vendedores_metade_dos_atrasos)); set('l3b',pc(L.vendedores_metade_dos_atrasos_pct));
set('l4',nf(L.em_andamento_no_recorte));
set('li4a',pc(L.categoria_taxa_min)); set('li4b',pc(L.categoria_taxa_max));
const est=L.estados; set('li4c',pc(Math.min(...est.map(e=>e.taxa)))); set('li4d',pc(Math.max(...est.map(e=>e.taxa))));
set('li4e',pc(L.atraso_mesmo_estado)); set('li4f',pc(L.atraso_outro_estado));
set('r_t',pc(R.negativas_no_prazo_pct,0)); set('r_base',nf(R.negativas_com_comentario));
set('r1',pc(R.negativas_atrasado_pct,0)); set('r2',pc(R.sem_palavra_chave_pct,0));
set('r3',nf(R.nao_recebi_em_pedido_entregue)); set('r4',nf(R.nao_recebi_escrito_antes_da_entrega));
set('c_t',pc(C.queda_recompra_atraso_pct,0)); set('c_base',nf(C.coorte_clientes)); set('c_geral',pc(C.recompra_geral_pct,2));
set('k1',nf(C.clientes_experiencia_negativa)); set('k2',brl(C.valor_experiencia_negativa));
set('k3',nf(C.dias_ate_2a_compra_mediana_sem_mesmo_dia)); set('k4',pc(C.segunda_compra_ate_90_dias_sem_mesmo_dia_pct,0));

// tooltip
const tip=$('tip');
function showTip(ev,html){ tip.innerHTML=html; tip.style.display='block';
  const pad=14, w=tip.offsetWidth, h=tip.offsetHeight;
  let x=ev.pageX+pad, y=ev.pageY-h-pad; if(x+w>window.scrollX+innerWidth-8) x=ev.pageX-w-pad; if(y<window.scrollY+8) y=ev.pageY+pad;
  tip.style.left=x+'px'; tip.style.top=y+'px'; }
function hideTip(){ tip.style.display='none'; }
const NS='http://www.w3.org/2000/svg';
function el(tag,attrs,parent){ const e=document.createElementNS(NS,tag); for(const k in attrs) e.setAttribute(k,attrs[k]); if(parent) parent.appendChild(e); return e; }
function txt(parent,x,y,s,cls,anchor){ const t=el('text',{x,y,class:cls||'','text-anchor':anchor||'start','dominant-baseline':'middle'},parent); t.textContent=s; return t; }
function rbar(g,x,y,w,h,color){ // barra horizontal com ponta arredondada de 4px, base reta
  w=Math.max(w,0.5); const r=Math.min(4,h/2,w);
  return el('path',{d:`M${x},${y} H${x+w-r} Q${x+w},${y} ${x+w},${y+r} V${y+h-r} Q${x+w},${y+h} ${x+w-r},${y+h} H${x} Z`,fill:color},g); }
function addTable(host,head,rows){ const d=document.createElement('details'); d.innerHTML='<summary>Ver tabela</summary>';
  const t=document.createElement('table'); t.innerHTML='<tr>'+head.map((h,i)=>`<th class="${i?'n':''}">${h}</th>`).join('')+'</tr>'+rows.map(r=>'<tr>'+r.map((c,i)=>`<td class="${i?'n':''}">${c}</td>`).join('')+'</tr>').join('');
  d.appendChild(t); host.appendChild(d); }

// barras horizontais: series = [{nome,cor,valores[]}]
function hbars(id,labels,series,fmt,opts={}){
  const host=$(id); host.innerHTML=''; const W=Math.max(300,host.clientWidth), labW=Math.min(opts.labW||190, W*0.42), rowH=series.length>1?40:26, barH=series.length>1?13:16, gap=2;
  const H=labels.length*rowH+10, max=opts.max||Math.max(...series.flatMap(s=>s.valores))*1.12;
  if(series.length>1){ const lg=document.createElement('div'); lg.className='legend'; lg.innerHTML=series.map(s=>`<span><i style="background:${s.cor}"></i>${s.nome}</span>`).join(''); host.appendChild(lg); }
  const svg=el('svg',{width:W,height:H,viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':opts.aria||''},host);
  const pw=W-labW-70, sx=v=>v/max*pw;
  el('line',{x1:labW,x2:labW,y1:0,y2:H-6,stroke:'var(--axis)','stroke-width':1},svg);
  labels.forEach((lab,i)=>{
    const y0=i*rowH+6, tot=series.length*barH+(series.length-1)*gap, yb=y0+(rowH-tot)/2-3;
    txt(svg,labW-10,y0+rowH/2-3,lab,'lab','end');
    series.forEach((s,j)=>{ const v=s.valores[i], y=yb+j*(barH+gap);
      const b=rbar(svg,labW,y,sx(v),barH,s.cor);
      txt(svg,labW+sx(v)+6,y+barH/2,fmt(v),'val');
      const hit=el('rect',{x:labW,y:y0,width:pw+50,height:rowH,fill:'transparent'},svg);
      hit.addEventListener('mousemove',ev=>showTip(ev,`<div>${lab}</div>`+series.map(ss=>`<div><span style="color:${ss.cor}">■</span> ${ss.nome?ss.nome+': ':''}<b>${fmt(ss.valores[i])}</b></div>`).join('')+(opts.extra?opts.extra(i):'')));
      hit.addEventListener('mouseleave',hideTip);
    });
  });
  addTable(host,[opts.cat||'Item',...series.map(s=>s.nome||'Valor')],labels.map((l,i)=>[l,...series.map(s=>fmt(s.valores[i]))]));
}

function line(id,pts,fmt){
  const host=$(id); host.innerHTML=''; const W=Math.max(300,host.clientWidth), H=260, ml=44, mr=24, mt=22, mb=34;
  const max=Math.ceil(Math.max(...pts.map(p=>p.taxa))/5)*5;
  const svg=el('svg',{width:W,height:H,viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':'Taxa de atraso por mês'},host);
  const sx=i=>ml+i*(W-ml-mr)/(pts.length-1), sy=v=>mt+(1-v/max)*(H-mt-mb);
  for(let v=0;v<=max;v+=5){ el('line',{x1:ml,x2:W-mr,y1:sy(v),y2:sy(v),stroke:v?'var(--grid)':'var(--axis)','stroke-width':1},svg); txt(svg,ml-8,sy(v),v+'%','','end'); }
  pts.forEach((p,i)=>{ if(i%3===0){ const [a,m]=p.mes.split('-'); txt(svg,sx(i),H-mb+16,m+'/'+a.slice(2),'','middle'); } });
  el('path',{d:pts.map((p,i)=>(i?'L':'M')+sx(i)+','+sy(p.taxa)).join(' '),fill:'none',stroke:'var(--s1)','stroke-width':2,'stroke-linejoin':'round'},svg);
  // rótulos só nos picos
  const picos=[...pts].map((p,i)=>({...p,i})).sort((a,b)=>b.taxa-a.taxa).slice(0,2);
  picos.forEach(p=>{ el('circle',{cx:sx(p.i),cy:sy(p.taxa),r:4,fill:'var(--s1)',stroke:'var(--surface)','stroke-width':2},svg); const [a,m]=p.mes.split('-'); txt(svg,sx(p.i),sy(p.taxa)-12,`${m}/${a.slice(2)}: ${fmt(p.taxa)}`,'val','middle'); });
  const cross=el('line',{y1:mt,y2:H-mb,stroke:'var(--axis)','stroke-width':1,visibility:'hidden'},svg);
  const dot=el('circle',{r:4,fill:'var(--s1)',stroke:'var(--surface)','stroke-width':2,visibility:'hidden'},svg);
  const hit=el('rect',{x:ml,y:mt,width:W-ml-mr,height:H-mt-mb,fill:'transparent'},svg);
  hit.addEventListener('mousemove',ev=>{ const r=svg.getBoundingClientRect(); const x=(ev.clientX-r.left)*W/r.width;
    const i=Math.max(0,Math.min(pts.length-1,Math.round((x-ml)/((W-ml-mr)/(pts.length-1))))); const p=pts[i];
    cross.setAttribute('x1',sx(i)); cross.setAttribute('x2',sx(i)); cross.setAttribute('visibility','visible');
    dot.setAttribute('cx',sx(i)); dot.setAttribute('cy',sy(p.taxa)); dot.setAttribute('visibility','visible');
    const [a,m]=p.mes.split('-'); showTip(ev,`<div>${m}/${a}</div><div>Taxa de atraso: <b>${fmt(p.taxa)}</b></div><div>Pedidos: <b>${nf(p.pedidos)}</b></div>`); });
  hit.addEventListener('mouseleave',()=>{ hideTip(); cross.setAttribute('visibility','hidden'); dot.setAttribute('visibility','hidden'); });
  addTable(host,['Mês','Taxa de atraso','Pedidos'],pts.map(p=>[p.mes,fmt(p.taxa),nf(p.pedidos)]));
}

const CH=[];
const P1='var(--s1)', P2='var(--s2)';
const et=L.etapas_mediana_dias, en=Object.keys(et);
CH.push(()=>hbars('c_etapas',en,[{nome:'No prazo',cor:P1,valores:en.map(k=>et[k]['no prazo'])},{nome:'Atrasado',cor:P2,valores:en.map(k=>et[k]['atrasado'])}],v=>nf(v,1)+' dias',{labW:170,cat:'Etapa'}));
CH.push(()=>line('c_mensal',L.mensal,v=>pc(v)));
CH.push(()=>hbars('c_estados',est.map(e=>e.uf),[{nome:'',cor:P1,valores:est.map(e=>e.taxa)}],v=>pc(v),{labW:50,cat:'Estado',extra:i=>`<div>Pedidos: <b>${nf(est[i].pedidos)}</b></div>`}));
const sitOrd=['no prazo','atrasado','não entregue','sem data válida'], sitLab={'no prazo':'Entregue no prazo','atrasado':'Entregue com atraso','não entregue':'Não entregue','sem data válida':'Entregue, sem data válida'};
const sit=R.situacao_do_pedido;
CH.push(()=>hbars('c_sit',sitOrd.map(k=>sitLab[k]),[{nome:'',cor:P1,valores:sitOrd.map(k=>sit[k]||0)}],v=>nf(v),{labW:200,cat:'Situação',extra:i=>`<div>${pc((sit[sitOrd[i]]||0)/R.negativas_com_comentario*100)} das reclamações escritas</div>`}));
const tm=R.temas_palavra_chave, tn=Object.keys(tm);
CH.push(()=>hbars('c_temas',tn,[{nome:'Pedido no prazo',cor:P1,valores:tn.map(k=>tm[k]['no prazo'])},{nome:'Pedido atrasado',cor:P2,valores:tn.map(k=>tm[k]['atrasado'])}],v=>nf(v),{labW:220,cat:'Tema'}));
const cat=R.categorias_detrator.slice(0,10), catName=c=>c==='desconhecida'?'sem categoria informada':c.replace(/_/g,' ');
CH.push(()=>hbars('c_cat',cat.map(c=>catName(c.categoria)),[{nome:'',cor:P1,valores:cat.map(c=>c.pct_nota_1_2)}],v=>pc(v),{labW:220,cat:'Categoria',extra:i=>`<div>Avaliações: <b>${nf(cat[i].avaliacoes)}</b></div>`}));
const rp=C.recompra_por_experiencia;
CH.push(()=>hbars('c_recompra',rp.map(r=>r.grupo),[{nome:'',cor:P1,valores:rp.map(r=>r.recompra_pct)}],v=>pc(v,2),{labW:170,cat:'Grupo',extra:i=>`<div>Clientes: <b>${nf(rp[i].clientes)}</b></div>`}));
const cp=C.composicao, cpk=['Só nota 1-2','Atraso e nota 1-2','Só atraso'];
CH.push(()=>hbars('c_comp',cpk,[{nome:'',cor:P1,valores:cpk.map(k=>cp[k])}],v=>nf(v),{labW:150,cat:'Tipo'}));

const fmtV=v=> typeof v==='object' ? Object.entries(v).map(([k,x])=>k+': '+x).join('; ') : (typeof v==='number'? nf(v, Number.isInteger(v)?0:2):v);
$('t_ras').innerHTML='<tr><th>Número</th><th class="n">Valor</th><th>Tabela</th><th>Regra de cálculo</th></tr>'+D.rastreabilidade.map(r=>`<tr><td>${r.rotulo}</td><td class="n">${fmtV(r.valor)}</td><td><code>${r.tabela}</code></td><td>${r.regra}</td></tr>`).join('');

// abas
document.querySelectorAll('nav button').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('nav button').forEach(x=>x.setAttribute('aria-selected',x===b));
  document.querySelectorAll('section.tab').forEach(s=>s.classList.toggle('on',s.id===b.dataset.t));
  history.replaceState(null,'','#'+b.dataset.t); window.scrollTo({top:0});
}));
function drawVisible(){ CH.forEach(f=>{ try{ f(); }catch(e){} }); }
document.querySelectorAll('nav button').forEach(b=>b.addEventListener('click',()=>requestAnimationFrame(drawVisible)));
let rz; window.addEventListener('resize',()=>{ clearTimeout(rz); rz=setTimeout(drawVisible,150); });
drawVisible();
const h=location.hash.slice(1); if(h){ const b=document.querySelector(`nav button[data-t="${h}"]`); if(b) b.click(); }
</script>
</body>
</html>
"""


def main():
    dados = json.loads(DADOS.read_text(encoding="utf-8"))
    html = TEMPLATE.replace("__DADOS__", json.dumps(dados, ensure_ascii=False))
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(html, encoding="utf-8")
    print(f"Painel gravado em {SAIDA} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
