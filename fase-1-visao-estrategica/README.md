# Fase 1 — Leitura do dataset

**Entrega:** [`painel/index.html`](painel/index.html) — abra com duplo-clique.

Um painel visual que responde **"o que o dataset da Olist está nos dizendo?"**
para quem nunca abriu um dataset na vida. Feito para ser apresentado numa
reunião de grupo: você rola a página e vai explicando.

---

## Por que este painel existe

A análise precisa ser **nossa**, não uma conclusão pronta entregue ao grupo.
Por isso o painel não começa pelas respostas: ele abre os arquivos, mostra o
que tem dentro de cada um, e só então faz perguntas — uma por vez, cada uma com
um gráfico e uma frase de resposta.

Quem terminar de ler sabe ler o dataset sozinho. É esse o objetivo.

---

## Como está organizado

| Parte | O que tem |
|---|---|
| **Comece por aqui** | O que é um dataset, explicado com a analogia dos cadernos de uma loja |
| **Os arquivos** | Mapa de como os 9 arquivos se conectam + ficha de cada um, com colunas explicadas e 2 linhas reais de exemplo |
| **Visão geral** | O funil: de 100 pedidos, quantos terminam bem — o resumo do painel inteiro num visual só |
| **11 perguntas** | Tamanho da operação · quando aconteceu · o que compram · quanto gastam · de onde sai e para onde vai (**com mapas**) · quanto demora · cumpre o prazo (**+ a margem invertida**) · onde o tempo se perde · o cliente está satisfeito · o que derruba a nota · os clientes voltam |
| **Nosso método** | O passo a passo da análise, incluindo as 4 armadilhas do dataset e como cada uma foi resolvida |
| **O que isso sugere** | 5 oportunidades, cada uma amarrada ao número que a sustenta |
| **Perguntas para decidir** | 5 decisões que são do grupo, não dos dados |

---

## Para apresentar

- Todo gráfico tem uma caixa **"Como ler"** — use-a como roteiro de fala.
- Passe o mouse em qualquer barra para ver os detalhes daquele item.
- Todo gráfico tem **"Ver os números em tabela"**, para quem pedir o número exato.
- O botão **Tema** alterna claro/escuro. Em projetor, o claro costuma funcionar melhor.

Para gerar PDF: botão **Imprimir / PDF** → "Salvar como PDF" → marque
**"Gráficos de plano de fundo"**, senão as cores somem. No PDF as fichas dos
arquivos saem todas abertas, o que resulta em cerca de 25 páginas — é um
documento de consulta, não de leitura corrida.

---

## As respostas, em resumo

Para você chegar na reunião sabendo onde quer chegar.

| Pergunta | Resposta curta |
|---|---|
| De que tamanho é? | 99.441 pedidos, 96.096 clientes, 3.095 vendedores, R$ 16 milhões em 2 anos |
| Estava crescendo? | Sim, forte até o fim de 2017; depois estável em ~6.500 pedidos/mês |
| O que compram? | Produtos de casa e uso pessoal; 3 categorias concentram boa parte das vendas |
| Quanto gastam? | Ticket médio de R$ 160,99 e 90% dos pedidos têm um único item |
| De onde para onde? | Sai de SP (59,7% dos vendedores) e 63,8% dos pedidos cruzam estado |
| Quanto demora? | Metade chega em até 10 dias; a cauda vai além de 30 |
| Cumpre o prazo? | 91,8% sim — mas promete 24 dias e entrega em 13, ou seja, 13 dias de folga. **E a folga está no lugar errado** |
| Onde o tempo se perde? | 79,3% na transportadora, 20,6% no vendedor, 0,1% na aprovação |
| O cliente está satisfeito? | Nota média 4,09, mas a distribuição é partida: ou 5 ou 1 |
| O que derruba a nota? | O atraso: 4,29 no prazo contra 2,56 atrasado, com desabamento no 3º dia |
| Os clientes voltam? | Quase não — 3,12% compraram mais de uma vez |
| De 100 pedidos, quantos terminam bem? | 97 chegam, 88 chegam no prazo, só **72** deixam o cliente satisfeito |

---

## Regenerar os dados

```bash
cd scripts
python exportar_painel.py
```

Lê a camada tratada em `../../00-dataset/data/gold/` e grava
`painel/assets/painel.js` (que a página carrega) e `painel.json` (para leitura
humana).

**Nenhum número está digitado no HTML** — nem os que aparecem no meio das
frases. Se uma regra de tratamento mudar no pipeline, basta rodar este script
de novo e o painel inteiro se atualiza.

---

## Estrutura

```
fase-1-visao-estrategica/
├── painel/
│   ├── index.html          o painel
│   └── assets/
│       ├── estilo.css      tipo grande, muito ar, regras de impressão
│       ├── graficos.js     gráficos em SVG, incluindo o waffle de 100 quadradinhos
│       ├── diagrama.js     mapa de conexão entre os arquivos
│       ├── render.js       preenche tudo a partir dos dados
│       ├── painel.js       os dados (carregável por duplo-clique)
│       └── painel.json     os mesmos dados, legíveis
└── scripts/
    └── exportar_painel.py
```

### Por que `painel.js` além de `painel.json`

Um HTML aberto por duplo-clique roda em `file://`, onde buscar um arquivo JSON
é bloqueado pelo navegador — mas carregar um `.js` não é. O `painel.js` é o
mesmo conteúdo embrulhado em `window.PAINEL = {...}`. O `.json` fica para
leitura humana e para as próximas fases.

---

## Os três destaques visuais

**O funil.** De 100 pedidos: 99,8 têm pagamento aprovado, 98,2 saem para a
transportadora, 97,0 chegam ao cliente, 87,8 chegam no prazo e apenas **72,3**
deixam o cliente satisfeito. As duas quedas grandes são as duas últimas — ou
seja, **entregar a Olist entrega; o problema é entregar no prazo e agradar**.

**Os mapas.** O contorno do Brasil não veio de nenhum arquivo de mapa: ele
emerge dos próprios pedidos. Dois mapas lado a lado mostram a assimetria —
vendedores amontoados em São Paulo, clientes espalhados pelo país — e um
terceiro pinta a taxa de atraso por região, escurecendo conforme sobe o mapa.

**A margem invertida.** Esse é o achado mais forte da análise, e é novo. A Olist
embute folga no prazo prometido, mas não a distribui onde é necessária:

| | Margem de segurança | Taxa de atraso |
|---|---|---|
| São Paulo | **117%** (promete 19 d, entrega em 8,8) | 6,0% |
| Alagoas | **34%** (promete 32,6 d, entrega em 24,4) | 23,7% |

A correlação entre margem e atraso é **−0,891**. Quanto menos margem, mais
atraso — e a menor margem está nas rotas mais longas e imprevisíveis, exatamente
onde ela precisaria ser maior.

A distinção que faz o achado: **o prazo prometido acompanha a distância** (para
o Norte se promete mais dias), mas a **margem de erro não acompanha**. É como
dar ao motorista estreante o mesmo tempo de sobra do experiente, numa estrada
pior.

---

## O trabalho de agentes

O desenho dos agentes está na Fase 2 ([`../fase-2-casos-de-uso/`](../fase-2-casos-de-uso/)):
três agentes, construídos a partir da leitura dos dados feita neste painel.
