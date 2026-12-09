# Fase 5 — Governança, Liderança e Escala Corporativa

> **Status:** não iniciada. Esta pasta existe para tornar explícito o que a
> Fase 1 entrega como fundação e o que esta fase precisa construir sobre ela.

## Objetivo

Fechar o ciclo: política de autonomia, auditoria, monitoramento de desvio, modelo de custo e o desenho organizacional de quem responde por um agente em produção.

## O que herda das fases anteriores

- O sistema multiagente orquestrado da Fase 4
- A matriz de autonomia por tipo de ação, esboçada na camada 04 da arquitetura da Fase 1
- A tabela de riscos e mitigações da Fase 1, que vira política formal aqui

## Escopo previsto

| Frente | O que precisa existir ao final |
|---|---|
| **Política de autonomia** | Formalizar o que roda sozinho, o que é sugerido e o que exige aprovação — e quem muda essa classificação |
| **Trilha de auditoria** | Toda recomendação rastreável até os dados que a originaram, por quanto tempo e para quem |
| **Monitoramento de desvio** | Como detectar que o classificador piorou antes que alguém reclame |
| **Modelo de custo** | Custo por agente, por caso tratado, e o ponto em que deixa de compensar |
| **Desenho organizacional** | Quem é o dono de um agente em produção, quem aprova mudança de prompt, quem desliga |
| **Escala corporativa** | O que é preciso para o próximo agente custar menos que o primeiro |

## Pendências que a Fase 1 deixou em aberto

- Tratamento de dado pessoal em comentários de avaliação: o dataset é anonimizado, produção não é. Definir a remoção de identificadores antes de qualquer chamada externa.
- Decidir a retenção da trilha de auditoria — ela é a prova em caso de contestação de um vendedor penalizado.

---

Referência da fundação: [`../fase-1-visao-estrategica/`](../fase-1-visao-estrategica/)
· Dados e agentes: [`../00-dataset/`](../00-dataset/)
