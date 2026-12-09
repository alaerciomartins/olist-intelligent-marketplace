# Pipeline de tratamento — Dataset Olist

Pipeline em três camadas (bronze → silver → gold) sobre o dataset público
**Olist Brazilian E-Commerce**: 99.441 pedidos de set/2016 a out/2018.

## Executar

Antes: baixe os 9 arquivos `olist_*.csv` do dataset no Kaggle e coloque-os em
`00-dataset/` (a pasta acima desta).

```bash
pip install pandas pyarrow
cd 00-dataset/pipeline
python run.py
```

Opções: `--silver` (para na silver), `--gold` (sem relatório), `--report`
(só regera o relatório a partir da gold existente).

## Estrutura

```
00-dataset/
├── olist_*.csv                    ← bronze (9 CSVs crus, não são alterados; não ficam no repositório)
├── pipeline/
│   ├── config.py                  caminhos, chaves, regras de negócio
│   ├── bronze.py                  leitura crua + tipagem
│   ├── silver.py                  limpeza, deduplicação, flags
│   ├── gold.py                    tabelas analíticas
│   ├── quality.py                 relatório + insights.json
│   └── run.py                     orquestrador
├── data/                          gerado pelo pipeline; não fica no repositório
│   ├── silver/*.parquet           8 tabelas limpas
│   └── gold/*.parquet             9 tabelas analíticas
└── reports/                       gerado pelo pipeline; não fica no repositório
    ├── relatorio_qualidade.md     diagnóstico completo
    └── insights.json              alimenta o dashboard
```

## As quatro armadilhas deste dataset

O pipeline existe principalmente para neutralizar estas quatro, que são a causa
de quase todo número errado publicado sobre o Olist:

| # | Armadilha | Efeito se ignorada | Tratamento |
|---|---|---|---|
| 1 | `geolocation` não tem chave: 1.000.163 coordenadas para 19.015 CEPs | join direto multiplica a tabela por ~53 | agregação por CEP com lat/lng medianos → 19.010 linhas |
| 2 | `customers` tem 1 linha por **pedido**, não por cliente | base de clientes superestimada em 3.345; retenção impossível | `customer_unique_id` é a chave de pessoa em `dim_clientes` |
| 3 | `reviews` tem 814 `review_id` duplicados e 551 pedidos com >1 avaliação | notas contadas em dobro | mantém a avaliação mais recente por pedido |
| 4 | `order_items` e `payments` são **ambos** 1:N com `orders` | produto cartesiano infla a receita | cada um é agregado ao grão de pedido **antes** do merge |

Validação: a soma de `valor_pago` em `fct_pedidos` é idêntica à soma bruta de
`payment_value` (R$ 16.008.872,12) e `fct_pedidos` tem exatamente 1 linha por
`order_id`.

## Princípio: sinalizar, não apagar

Registros incoerentes recebem uma coluna `flag_*` e **permanecem** na tabela.
A gold decide se os exclui do cálculo via `sla_valido`. Isso mantém o volume
auditável — ninguém precisa confiar na palavra do pipeline sobre quantas linhas
desapareceram.

Principais flags em `fct_pedidos`:

| Flag | Qtd | Significado |
|---|---:|---|
| `flag_handling_negativo` | 1.359 | carrier recebeu antes da aprovação do pagamento |
| `flag_transito_negativo` | 23 | cliente recebeu antes da transportadora |
| `flag_entregue_sem_data` | 8 | `status=delivered` sem data de entrega |
| `flag_data_sem_entregue` | 6 | status não-delivered com data de entrega |
| `flag_sem_item` | 775 | pedido sem nenhum item |
| `flag_divergencia_valor` | ~249 | pagamento difere de itens+frete em mais de R$1 |

`sla_valido = entregue AND tem data de entrega AND sem incoerência temporal` →
95.491 pedidos elegíveis para análise de prazo.

## Colunas derivadas que destravam a análise

A decomposição do lead time é o que permite atribuir responsabilidade:

```python
lead_total  = delivered_customer - purchase          # ciclo completo
t_aprovacao = approved_at        - purchase          # 0,1% do tempo
t_handling  = delivered_carrier  - approved_at       # 20,6% — seller
t_transito  = delivered_customer - delivered_carrier # 79,3% — transportadora
atraso      = delivered_customer - estimated_delivery
furou_sla_postagem = delivered_carrier > shipping_limit_date
```

`t_handling` é o único componente **contratualmente acionável** com o seller —
daí ele virar métrica central do scorecard em `dim_sellers`.

## Camada gold

| Tabela | Linhas | Grão |
|---|---:|---|
| `fct_pedidos` | 99.441 | 1 pedido — tabela central, 75 colunas |
| `fct_itens` | 112.650 | 1 item, com seller, produto e rota |
| `dim_clientes` | 96.096 | 1 cliente real, com RFM |
| `dim_sellers` | 3.095 | 1 seller, com scorecard e classe operacional |
| `dim_produtos` | 32.951 | 1 produto, com desempenho agregado |
| `agg_mensal` | 25 | 1 mês |
| `agg_estado` | 27 | 1 UF do cliente |
| `agg_categoria` | 74 | 1 categoria |
| `agg_rota` | 131 | 1 par UF seller → UF cliente (mín. 30 itens) |

Meses parciais (`2016-09`, `2016-10`, `2016-12`, `2018-09`, `2018-10`) ficam
marcados com `periodo_parcial` e são excluídos das séries temporais — sem isso
a tendência fica irreconhecível.

### Classificação operacional de seller

`dim_sellers.classe_operacional`, usada como entrada do agente de monitoramento:

| Classe | Critério (mín. 50 itens) |
|---|---|
| `critico` | atraso ≥ 20% |
| `atencao` | atraso ≥ 12% |
| `regular` | atraso ≥ 6% |
| `bom` | atraso < 6% |
| `sem_volume` | menos de 50 itens |

## Reprodutibilidade

Nenhum número do `relatorio_qualidade.md` é escrito à mão — todos são
calculados na execução. Alterar uma regra em `config.py` e rodar
`python run.py --report` mostra na hora o que mudou de comportamento.
