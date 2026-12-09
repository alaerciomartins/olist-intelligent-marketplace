# Fase 3 — Protótipos e Validação

> **Status:** não iniciada. Esta pasta existe para tornar explícito o que as
> fases anteriores entregam como fundação e o que esta fase precisa construir
> sobre elas.

## Objetivo

Levar os três agentes (Monitoramento Logístico, Análise de Reviews e
Recuperação de Clientes) do desenho para um protótipo que se possa operar, e
comparar o desempenho deles contra o processo atual, sob as mesmas condições.

## O que herda das fases anteriores

- Os casos de uso, as jornadas e os fluxos especificados na Fase 2
  (`../fase-2-casos-de-uso/`)
- A camada analítica de dados da Fase 1 (`../00-dataset/pipeline/`)
- As métricas de aceitação definidas, que viram critério de aprovação do piloto

## Escopo previsto

| Frente | O que precisa existir ao final |
|---|---|
| **Interface operável** | A saída de cada agente deixa de ser tabela e vira uma tela de trabalho para quem decide |
| **Protótipo dos três agentes** | Cada agente rodando sobre dados reais, com recomendação e justificativa visíveis |
| **Validação com usuários** | Operação e atendimento usando o protótipo por um período definido |
| **Comparação contra o processo atual** | Mesmo período, mesmos casos, com e sem o agente |

## Pendências em aberto

- Definir o grupo de controle antes de começar a validação. Sem ele, qualquer
  melhora observada pode vir da atenção extra e não do agente.
- Definir a plataforma de implementação. A Fase 2 desenha o funcionamento e não
  escolhe a plataforma.
- Os agentes recomendam e classificam. Contato com clientes e compensações
  continuam sendo decisão de pessoas.

---

Referência da fundação: [`../fase-1-visao-estrategica/`](../fase-1-visao-estrategica/)
· Dados: [`../00-dataset/`](../00-dataset/)
