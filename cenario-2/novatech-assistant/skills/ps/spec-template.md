---
name: spec-template
description: Escreva os requisitos da funcionalidade usando o template de spec do projeto NovaTech
---

# Spec Template (PS Skill)

## Quando usar

Use esta skill ao preencher o `requirements.md` de qualquer spec em `specs/<funcionalidade>/`.
Ela garante que os requisitos fiquem no formato que o Tech Lead precisa para aprovar o `plan.md`
e que o QA Lead consiga derivar critérios de aceite verificáveis sem perguntar ao PS.

## Template de User Story

```markdown
## História

Como <papel do usuário>,
quero <ação ou funcionalidade>,
para que <valor de negócio>.

## Critérios de aceite

### CA-01 — <nome do critério>
**Dado** <contexto ou pré-condição>
**Quando** <ação do usuário ou evento>
**Então** <resultado esperado verificável>

### CA-02 — <nome do critério>
**Dado** ...
**Quando** ...
**Então** ...

## Fora do escopo

- <item explicitamente excluído para evitar scope creep>

## Perguntas em aberto

- [ ] <dúvida que precisa ser resolvida antes da implementação>
```

## Regras de qualidade de um critério de aceite

1. **Verificável por QA sem acesso ao PS** — o QA deve conseguir escrever um teste a partir do CA sem pedir esclarecimento.
2. **Uma condição por CA** — se precisar de "e" dentro do "Então", divida em dois CAs.
3. **Sem ambiguidade de valor** — em vez de "resposta rápida", escreva "resposta em até 2s para p95".
4. **Referencia o documento de negócio quando cita regra** — ex.: "prazo de 7 dias úteis (POL-001 §3.1)".

## Exemplo preenchido

```markdown
## História

Como atendente da NovaTech,
quero consultar o fator de peso para frete especial,
para que eu possa calcular o valor corretamente sem consultar a tabela manualmente.

## Critérios de aceite

### CA-01 — Resposta com fonte correta
**Dado** que o atendente pergunta "Qual o fator para carga acima de 3.000kg?"
**Quando** o assistente responde
**Então** a resposta cita PROC-042v2 e retorna o fator 1.4 (não 1.5 da v1)

### CA-02 — Aviso de versão desatualizada
**Dado** que o corpus contém chunks de PROC-042v1 e PROC-042v2
**Quando** ambas as versões são recuperadas
**Então** a resposta inclui aviso de contradição e indica que usou a fonte de maior score (ADR-0003)

## Fora do escopo

- Cálculo automático do valor total do frete (apenas o fator, não o valor final)

## Perguntas em aberto

- [ ] Confirmar se chamados anteriores a 01/12/2023 ainda em aberto devem usar v1 ou v2
```
