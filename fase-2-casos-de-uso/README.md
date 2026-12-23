# Fase 2: casos de uso e funcionamento dos agentes

> **Status:** em andamento (dez/2026). A referência oficial é o relatório da
> Fase 1 entregue ao professor, com **três
> agentes**: Monitoramento Logístico, Análise de Reviews e Recuperação de
> Clientes.

## O que a Fase 2 pede

1. Evolução do relatório executivo (15 a 30 páginas no total, sem refazer a Fase 1).
2. Caso de uso de cada agente: objetivo, problema, usuários, dados, entradas e saídas, indicadores.
3. Jornada de funcionamento: gatilho, entradas, decisões, ações, interação humana, saída.
4. Exemplos de prompt por agente.
5. Vídeo de até 5 minutos, com o link dentro do relatório.

## O que está nesta pasta

| Caminho | O que é |
|---|---|
| `fluxos/*.drawio` e `*.png` | Cinco fluxogramas: arquitetura e fluxo de dados, três jornadas e autonomia. O `.png` é para o relatório, o `.drawio` é editável |
| `scripts/gerar_fluxos.py` | Desenha os cinco fluxogramas nos dois formatos |
| `scripts/dados_agentes.py` | Calcula os números que sustentam o desenho dos agentes e grava `dados/dados_agentes.json` |
| `scripts/teste_regras.py` | Testa as regras de prioridade dos agentes nos pedidos históricos e grava `dados/teste_regras.json` |
| `scripts/gerar_graficos.py` | Gera os oito gráficos de `graficos/`, prontos para o relatório |
| `scripts/gerar_painel.py` | Gera `painel/painel-fase-2-agentes.html` a partir do JSON |
| `scripts/gerar_planilha.py` | Gera a planilha de dados dos agentes (`dados/*.xlsx`, arquivo gerado, não versionado) |

## Recalcular

```bash
python fase-2-casos-de-uso/scripts/dados_agentes.py
python fase-2-casos-de-uso/scripts/teste_regras.py
python fase-2-casos-de-uso/scripts/gerar_graficos.py
python fase-2-casos-de-uso/scripts/gerar_fluxos.py
python fase-2-casos-de-uso/scripts/gerar_painel.py
python fase-2-casos-de-uso/scripts/gerar_planilha.py
```

Os scripts leem só a camada analítica em `00-dataset/data` (gerada por
`00-dataset/pipeline/run.py`) e não gravam texto de comentários de clientes,
apenas contagens. Cada número sai com a regra que o produziu, na lista
`rastreabilidade` do JSON e na aba Rastreabilidade do painel e da planilha.

## Resultado do teste das regras

- **Risco alto, 3 dias antes da data prometida:** 62,3% dos alertas viraram
  atraso. A regra simples de comparação (postagem fora do limite) acerta 24,5%.
- **Risco médio:** avisa mais cedo, mas acerta só 19,9%. Os limites de cada
  etapa ainda precisam ser calibrados.
- **Definição de atraso:** o projeto compara data e hora. Dos 7.793 atrasados,
  1.283 chegaram no próprio dia prometido. Contando só os dias seguintes, a taxa
  cai de 8,2% para 6,8%.
- O teste cobre só as regras fixas, em pedidos entregues com datas válidas. Os
  agentes ainda não foram construídos.

Os gráficos precisam de `matplotlib`, além de `pandas` e `pyarrow`.

## Cuidados

- Base histórica (set/2016 a out/2018): os números descrevem o passado.
- Os achados são associações, não causas.
- Os agentes recomendam e classificam; contato com clientes, compensações e
  decisões comerciais ficam com pessoas.
