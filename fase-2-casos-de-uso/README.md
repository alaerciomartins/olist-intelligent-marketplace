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
| `fluxos/*.drawio` | Cinco diagramas: arquitetura e fluxo de dados, três jornadas e autonomia |
| `scripts/dados_agentes.py` | Calcula os números que sustentam o desenho dos agentes e grava `dados/dados_agentes.json` |
| `scripts/gerar_painel.py` | Gera `painel/painel-fase-2-agentes.html` a partir do JSON |
| `scripts/gerar_planilha.py` | Gera a planilha de dados dos agentes (`dados/*.xlsx`, arquivo gerado, não versionado) |

## Recalcular

```bash
python fase-2-casos-de-uso/scripts/dados_agentes.py
python fase-2-casos-de-uso/scripts/gerar_painel.py
python fase-2-casos-de-uso/scripts/gerar_planilha.py
```

Os scripts leem só a camada analítica em `00-dataset/data` (gerada por
`00-dataset/pipeline/run.py`) e não gravam texto de comentários de clientes,
apenas contagens. Cada número sai com a regra que o produziu, na lista
`rastreabilidade` do JSON e na aba Rastreabilidade do painel e da planilha.

## Cuidados

- Base histórica (set/2016 a out/2018): os números descrevem o passado.
- Os achados são associações, não causas.
- Os agentes recomendam e classificam; contato com clientes, compensações e
  decisões comerciais ficam com pessoas.
