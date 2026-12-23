# 0003. Expor capacidades lógicas e mapear para modelos físicos no gateway

- Status: aceita
- Data: 2026-12-23
- Nível: software

## Contexto

Com o gateway no lugar (ADR 0002), falta decidir o que a aplicação nomeia. Se ela ainda pedir `gpt-fake-large`, o acoplamento ao modelo físico só mudou de lugar.

## Opções consideradas

1. A aplicação pede o modelo físico ao gateway.
2. A aplicação pede uma capacidade lógica (classify, suggest, topics, extract) e o gateway resolve o modelo físico.

## Decisão

Adotar a opção 2. A aplicação só conhece quatro nomes lógicos, um por feature, definidos em `app/helpdesk/config.py` (`CLASSIFY`, `SUGGEST`, `TOPICS`, `EXTRACT`). O `model_list` de `gateway/config.yaml` mapeia cada capacidade (e suas variantes `-fallback`/`-weak`) para o modelo físico. Trocar o modelo de uma capacidade é editar o gateway e reiniciar só o gateway.

## Consequências

- Melhora: a aplicação fica estável a trocas de modelo e de provider; nenhum nome físico aparece em `app/`.
- Piora/necessário: a lista de capacidades e o mapeamento passam a ser versionados e revisados em `gateway/config.yaml`.

## Evidência

`app/helpdesk/config.py` só tem nomes lógicos. `gateway/config.yaml` tem o `model_list` com o mapeamento. Trocar o `model` em `classify` e `docker compose restart gateway` faz a próxima chamada aparecer em `/admin/calls` com o novo modelo, sem reiniciar `app`.
