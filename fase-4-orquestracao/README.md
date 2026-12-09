# Fase 4 — Orquestração Multiagente e Automações

> **Status:** não iniciada. Esta pasta existe para tornar explícito o que a
> Fase 1 entrega como fundação e o que esta fase precisa construir sobre ela.

## Objetivo

Implementar o orquestrador: roteamento de eventos, encadeamento entre agentes, memória de caso e resolução de conflito quando dois agentes recomendam ações incompatíveis sobre o mesmo pedido.

## O que herda das fases anteriores

- Os três agentes (Monitoramento Logístico, Análise de Reviews e Recuperação de Clientes) validados em piloto na Fase 3
- As interações entre agentes mapeadas nos diagramas da Fase 2
- Os contratos de mensagem definidos na Fase 2

## Escopo previsto

| Frente | O que precisa existir ao final |
|---|---|
| **Roteamento de eventos** | Um pedido travado chega: qual agente trata, em que ordem, e quando para |
| **Encadeamento** | O Monitoramento Logístico detecta → a Análise de Reviews registra a causa → a Recuperação de Clientes avalia a retenção, como um caso só |
| **Memória de caso** | O terceiro contato do mesmo cliente sobre o mesmo pedido precisa saber dos dois anteriores |
| **Resolução de conflito** | Dois agentes recomendam ações incompatíveis sobre o mesmo pedido. Quem decide |
| **Automações de ponta a ponta** | Os fluxos que podem rodar sem parada humana, e os que nunca poderão |

## Pendências que a Fase 1 deixou em aberto

- Quando dois agentes recomendam ações incompatíveis sobre o mesmo pedido, não há resposta técnica: é decisão de negócio e precisa de política escrita antes do código.
- Definir o que acontece quando um agente falha no meio de uma cadeia: o caso fica aberto, volta ao início, ou escala para humano?

---

Referência da fundação: [`../fase-1-visao-estrategica/`](../fase-1-visao-estrategica/)
· Dados e agentes: [`../00-dataset/`](../00-dataset/)
