# 0004. Decidir o modo de execução de cada feature

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

Uma chamada a LLM demora segundos, custa por token, chega aos poucos e prende conexões. A v1 responde tudo de forma síncrona, e isso gera as Dores 1 e 2 (relatório que estoura o 504 da borda; sugestão que deixa o atendente 16s no vazio). O modo de execução não é "qual adotar", é "qual para cada caso de uso". A árvore de decisão: "alguém está esperando agora?", "cabe no orçamento de latência?", "é consumível aos poucos?".

## Opções consideradas

Para cada feature, entre síncrono, streaming e assíncrono (request-reply).

## Decisão

### F1 Classificar — síncrono
Alguém espera agora? Sim (o cliente aguarda a confirmação). Cabe no orçamento (≤3s)? Sim (saída curta, ~1s). É consumível aos poucos? Não (valores fixos). → síncrono.

### F2 Sugerir — streaming
Alguém espera agora? Sim (o atendente). Cabe no orçamento síncrono? Não: a resposta inteira leva ~16s. É consumível aos poucos? Sim (o atendente lê e edita assim que o texto começa). → streaming (SSE). O primeiro trecho chega em ~0,9s.

### F3 Relatório — assíncrono (request-reply)
Alguém espera agora? Não (painel interno, sem callback). Cabe no orçamento síncrono? Não: 5.000 tickets em 34 lotes sequenciais estouram o 504 da borda. É consumível aos poucos? Não (só o relatório completo serve). → assíncrono: `202` imediato, status e resultado depois.

### F4 Extrair — síncrono
Alguém espera agora? Não há humano, mas a automação consome a resposta na hora. Cabe no orçamento (≤15s)? Sim (saída curta). É consumível aos poucos? Não. → síncrono, com timeout explícito.

## Consequências

- Melhora: nenhuma requisição termina em 504 da borda; o atendente vê a sugestão começar em ~1s; o relatório do mês inteiro deixa de bloquear.
- Piora/necessário: o assíncrono cobra estado (o store `jobs`, ADR 0008) e mais rotas (status, resultado).

## Evidência

Pela borda (`localhost:8000`): F1 responde ~1s; `curl -N` na F2 mostra o primeiro `data:` em ~0,9s; a F3 responde `202` em ~0,01s com `Location`/`Retry-After` e o resultado sai depois pelo `303`. Nenhuma produz `504`.
