# 0005. Definir a política de fallback técnico e com modelo fraco, por feature

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

Na v1, um provider fora do ar derruba metade do helpdesk (Dor 3): `openai` em `error_500` faz F1 e F4 responderem `500`. Com dois providers homologados (ADR 0001) e o gateway (ADR 0002), dá para contornar. Mas "cair para um modelo pior" é decisão de produto: antes de ligar, é preciso olhar o que o `mini` devolve em cada tarefa.

Evidência medida no provider simulado: em `classify`, `extract` e `topics` o `mini` dá a mesma saída do `large` (inclusive casos ambíguos e produto indireto). Em `suggest` o `mini` degrada: para o mesmo ticket, `claude-fake-large` devolve 2412 caracteres (resposta completa) e `claude-fake-mini` 1066 (menos da metade, mais rasa).

## Opções consideradas

1. Sem fallback (como a v1): o provider cai, a feature cai.
2. Só fallback técnico (outro provider, mesmo porte `large`).
3. Fallback técnico para todas + fallback com modelo fraco (`mini`) decidido feature a feature.

## Decisão

Adotar a opção 3. Toda capacidade tem fallback técnico para o modelo `large` equivalente no outro provider. O fallback com modelo fraco é ligado só onde a evidência sustenta:

- **F1 classify:** fraco LIGADO (`gpt-fake-mini`). O `mini` acerta a classificação e o cliente espera uma confirmação; uma resposta boa do mini é melhor que erro.
- **F2 suggest:** SEM fraco. O `mini` encurta a sugestão à metade; uma sugestão rasa enviada ao cliente é pior produto que pedir ao atendente para escrever. Sem `large`, falha explícita.
- **F3 topics:** fraco LIGADO (`claude-fake-mini`). O `mini` dá os mesmos temas e contagens, e o relatório é assíncrono (ninguém esperando).
- **F4 extract:** SEM fraco. Alimenta automação de troca sem revisão humana; um campo errado gera troca errada (frete, estoque, cliente). O risco não compensa, mesmo o `mini` acertando nos testes. Sem `large`, falha explícita.

O máximo de tentativas por destino é 2 (`num_retries: 1`).

## Consequências

- Melhora: F1/F3 sobrevivem à queda dos dois `large`; F2/F4 falham de forma explícita em vez de entregar resposta pior.
- Piora/necessário: a ordem de fallback e os limites ficam no gateway e precisam ser revisados se a qualidade dos modelos mudar.

## Evidência

Com os dois `large` em `error_500`: a F1 responde `200` e `/admin/calls` mostra `gpt-fake-large` 500×2 → `claude-fake-large` 500×2 → `gpt-fake-mini` 200; a F4 responde erro explícito; a F3 conclui pelo `claude-fake-mini`; a F2 falha. Com só o primário em `error_500`, a feature responde pelo `large` do outro provider.
