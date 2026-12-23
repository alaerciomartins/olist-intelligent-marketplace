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
| `fichas/` | Fichas visuais dos agentes, duas páginas cada: caso de uso, prompt e exemplo real (HTML, PDF e PNG) |
| `prompts/*.md` | Prompt de cada agente, versão 3, pronto para copiar |
| `scripts/gerar_fichas.py` | Monta as fichas a partir dos prompts e do resultado do teste |
| `scripts/teste_prompts_entradas.py` | Sorteia pedidos reais e monta as entradas do teste dos prompts |
| `scripts/teste_prompts_conferencia.py` | Compara as respostas com o gabarito calculado e grava `dados/teste_prompts.json` |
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
python fase-2-casos-de-uso/scripts/gerar_fichas.py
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

## Resultado do teste dos prompts

Primeira rodada, com pedidos reais sorteados e só com o que se sabia na data da
análise. Serve para achar falhas nos prompts, e não para medir acerto.

| Agente | Casos | O que bateu com o cálculo | Falhas encontradas |
|---|---|---|---|
| Monitoramento Logístico | 16 | Risco, dias e ordem da fila em todos | Dois pedidos de risco baixo não chegaram antes da data prometida; falta rastreamento |
| Análise de Reviews | 20 | Trecho literal em todos e datas nas 11 conferíveis | Dois motivos errados na versão 2, corrigidos na 3; falta categoria para frete |
| Recuperação de Clientes | 8 | Aprovação do gestor e mensagem sem promessa em todos | 7 dos 8 com prioridade alta: o critério separa pouco |

- Quem executou o teste conhecia os prompts. O ideal é repetir com outras
  pessoas e mais casos.
- A escolha do motivo de cada comentário é interpretação e ainda precisa ser
  conferida por duas pessoas.
- As políticas de atendimento e o limite de valor usados na Recuperação são
  fictícios, criados só para o teste.
- As entradas e as respostas têm comentários de clientes e ficam fora do repositório.

Os gráficos precisam de `matplotlib`, além de `pandas` e `pyarrow`. Os fluxogramas e as
fichas usam o Google Chrome ou o Microsoft Edge, e as imagens das fichas, `pypdfium2`.

## Cuidados

- Base histórica (set/2016 a out/2018): os números descrevem o passado.
- Os achados são associações, não causas.
- Os agentes recomendam e classificam; contato com clientes, compensações e
  decisões comerciais ficam com pessoas.
