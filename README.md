# Olist Intelligent Marketplace

Tech Challenge — **Agentic AI** (pós-graduação, 5 fases).
Consultoria estratégica de IA Agêntica para a Olist, construída sobre o
*Brazilian E-Commerce Public Dataset by Olist*: 99.441 pedidos entre setembro
de 2016 e outubro de 2018.

O projeto é **cumulativo**. Cada fase reutiliza, refina e expande a anterior:
a camada de dados e a leitura da Fase 1 são a fundação das Fases 2 a 5.

---

## Escopo: três agentes

| Agente | O que resolve |
|---|---|
| **Monitoramento Logístico** | Pedidos travados ou atrasados que ninguém percebe até o cliente reclamar |
| **Análise de Reviews** | Avaliações negativas em fila cronológica, sem causa nem dono |
| **Recuperação de Clientes** | Primeira compra ruim que derruba a recompra |

Os agentes **recomendam e classificam**. Contato com clientes, compensações e
decisões comerciais ficam com pessoas.

---

## Onde o projeto está

| Fase | Objetivo | Estado |
|---|---|---|
| **1** | Ler o dataset e alinhar o grupo sobre o que os dados mostram | Entregue |
| **2** | Casos de uso e funcionamento dos agentes | **Em andamento** |
| 3 | Construir protótipos e validar soluções | A fazer |
| 4 | Orquestrar múltiplos agentes e automações | A fazer |
| 5 | Governança, liderança e escala corporativa | A fazer |

**Ver online (abre direto no navegador):** <https://alaerciomartins.github.io/olist-intelligent-marketplace/>

**Fase 1 — painel de leitura do dataset:**
[`fase-1-visao-estrategica/painel/index.html`](fase-1-visao-estrategica/painel/index.html)

**Fase 2 — painel dos agentes:**
[`fase-2-casos-de-uso/painel/painel-fase-2-agentes.html`](fase-2-casos-de-uso/painel/painel-fase-2-agentes.html)

---

## Estrutura

```
olist-intelligent-marketplace/
├── 00-dataset/
│   └── pipeline/                   bronze → silver → gold (compartilhado por todas as fases)
├── fase-1-visao-estrategica/       painel de leitura do dataset (HTML) e scripts
├── fase-2-casos-de-uso/            casos de uso, jornadas, fluxos (.drawio), painel e planilha
├── fase-3-prototipos/              escopo previsto
├── fase-4-orquestracao/            escopo previsto
└── fase-5-governanca/              escopo previsto
```

Os dados brutos (CSV do Kaggle) e a camada gerada (`parquet`) **não ficam no
repositório**. Veja abaixo como obtê-los.

---

## Por onde começar

| Quero… | Abra |
|---|---|
| Ver a entrega da Fase 1 | `fase-1-visao-estrategica/painel/index.html` |
| Entender o painel da Fase 1 | `fase-1-visao-estrategica/README.md` |
| Ver o que a Fase 2 pede e o que já existe | `fase-2-casos-de-uso/README.md` |
| Ver os diagramas dos agentes | `fase-2-casos-de-uso/fluxos/*.drawio` (abrir em diagrams.net) |
| Entender como os dados foram tratados | `00-dataset/pipeline/README.md` |

---

## Reproduzir do zero

1. Baixe o *Brazilian E-Commerce Public Dataset by Olist* no Kaggle e coloque os
   9 arquivos `olist_*.csv` em `00-dataset/`.
2. Rode os scripts:

```bash
pip install pandas pyarrow openpyxl

# 1. camada de dados: bronze → silver → gold
cd 00-dataset/pipeline
python run.py

# 2. dados do painel da Fase 1
cd ../../fase-1-visao-estrategica/scripts
python exportar_painel.py

# 3. dados, painel e planilha da Fase 2
cd ../../fase-2-casos-de-uso/scripts
python dados_agentes.py
python gerar_painel.py
python gerar_planilha.py
```

Nenhum número de nenhum documento é digitado à mão. Alterar uma regra de
negócio em `00-dataset/pipeline/config.py` e reexecutar propaga a mudança até
os painéis.

---

## Onde ver o raciocínio e como conferir os números

O caminho do dado até cada conclusão é público e refazível:

| Etapa | Onde está |
|---|---|
| Origem e tratamento dos dados (bronze, silver, gold) | `00-dataset/pipeline/` e o `README.md` dessa pasta |
| Leitura do dataset, gráfico por gráfico | `fase-1-visao-estrategica/painel/` |
| Números por agente, com a regra que gerou cada um | `fase-2-casos-de-uso/dados/dados_agentes.json` e a aba **Rastreabilidade** do painel da Fase 2 |
| Mapa do pipeline, jornadas e autonomia dos agentes | `fase-2-casos-de-uso/fluxos/*.drawio` |
| Scripts que recalculam tudo | `fase-1-visao-estrategica/scripts/` e `fase-2-casos-de-uso/scripts/` |

---

## Fonte dos dados e licença

Os dados são o *Brazilian E-Commerce Public Dataset by Olist*, publicado no
Kaggle (`olistbr/brazilian-ecommerce`) sob a licença
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/):
uso não comercial, com atribuição e compartilhamento pela mesma licença.
Os arquivos originais **não estão neste repositório**; o repositório traz o
código e resultados agregados derivados deles, para fins acadêmicos.

---

## Princípios que o projeto segue

**Sinalizar, não apagar.** Registros incoerentes recebem uma marca e permanecem
na base. A análise decide se os exclui.

**Separar o medido do estimado.** Números de execução e números de projeção
nunca aparecem na mesma tabela sem rótulo.

**Base histórica, não causa.** Os números descrevem o passado (2016 a 2018) e
os achados são associações, não relações de causa.

**Nenhum agente lê o arquivo cru.** Todos consultam a camada gold, onde as
regras de negócio estão escritas uma vez só.

**Pessoas decidem.** Os agentes recomendam; contato com cliente e compensação
são decisão humana.
