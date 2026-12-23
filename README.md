# Helpdesk com IA: da integração frágil à arquitetura resiliente

> Enunciado original do desafio: <https://github.com/devfullcycle/desafio-arquitetura-era-ia-1>

## Visão geral

Um helpdesk com IA em quatro features (classificar, sugerir resposta, relatório de temas, extrair dados do pedido) que nasceu acoplado — cada feature chamava o SDK de um provider direto do código, de forma síncrona, com o nome do modelo e as chaves dentro da aplicação. Esta entrega leva o sistema a um estado em que **trocar de modelo ou de provider é mudar configuração, não código**: a aplicação pede uma *capacidade lógica* a um **AI Gateway** (LiteLLM self-hosted), que decide o modelo físico, guarda as credenciais, aplica orçamento e limite de requisições, e faz retry e fallback.

Quando um provider cai, o sistema não para: cada capacidade tem **fallback técnico** para o modelo `large` equivalente do outro provider, e um **fallback com modelo fraco** (`mini`) ligado só onde a evidência permite (classify e topics). Onde o modelo fraco pioraria o produto (suggest) ou o risco é alto (extract, que alimenta automação sem revisão), a feature **falha de forma explícita** em vez de entregar resposta pior. Cada decisão está registrada em `docs/adr/` e é comprovável pelo `/admin/calls` do provider simulado.

## Diagnóstico da v1

As quatro dores do cenário, reproduzidas pela borda (`localhost:8000`) e pelos modos de falha do provider simulado. Em cada uma, o comando, o que se observou e a causa no código.

### Dor 1 — o relatório do mês nunca chega (504 da borda; a app continua pagando)
```
curl -s -X POST localhost:8000/reports/topics -H 'content-type: application/json' \
  -d '{"start":"2026-08-01","end":"2026-08-31"}'
```
Observado: a F3 processa 5.000 tickets em 34 lotes sequenciais de ~16s. Passa de 30s e a borda devolve `504`; a aplicação segue chamando o provider depois disso (visível no `/admin/calls`). **Causa:** `app/helpdesk/report.py` (v1) faz o laço de lotes de forma síncrona, e `edge/nginx.conf` corta a conexão ociosa em 30s (`proxy_read_timeout`).

### Dor 2 — a sugestão deixa o atendente esperando sem ver nada
```
curl -s -o /dev/null -w "%{time_total}s\n" -X POST localhost:8000/tickets/reply-suggestion \
  -H 'content-type: application/json' -d '{"ticket_id":"T","text":"Meu pedido #481516 não chegou, urgente"}'
```
Observado: ~15,98s de tela parada; nada chega antes do fim. **Causa:** `app/helpdesk/suggestion.py` + `llm.call_anthropic` (v1) são síncronos e devolvem o texto inteiro no fim.

### Dor 3 — um provider fora do ar derruba metade do helpdesk
```
curl -s -X POST localhost:8090/admin/failures -d '{"provider":"openai","mode":"error_500"}'
curl -s -o /dev/null -w "F1 %{http_code}\n" -X POST localhost:8000/tickets/classification \
  -H 'content-type: application/json' -d '{"ticket_id":"T","text":"pedido #123456 atrasado"}'
```
Observado: F1 e F4 (openai) devolvem `HTTP 500`; F2 e F3 (anthropic) seguem. **Causa:** `app/helpdesk/config.py` amarra cada feature a um provider e `llm.py` não tem fallback.

### Dor 3b — os padrões dos SDKs não cabem no orçamento de latência
```
curl -s -X POST localhost:8090/admin/failures -d '{"provider":"openai","mode":"timeout"}'
curl -s -o /dev/null -w "F1 %{http_code} %{time_total}s\n" -X POST localhost:8000/tickets/classification \
  -H 'content-type: application/json' -d '{"ticket_id":"T","text":"pedido #123456"}'
```
Observado: `504` da borda aos ~30s, enquanto o SDK (sem timeout configurado) ainda segurava. **Causa:** `llm.py` (v1) não configura timeout nem retry.

### Dor 4 — trocar de modelo exige deploy
Observado: o nome do modelo físico está em `app/helpdesk/config.py` (v1); trocar por um mais barato exige editar código e reconstruir a imagem. (Demonstrada e revertida antes da tag `v1-coupled`.)

## Como rodar

Pré-requisitos: Docker e Docker Compose v2.

```
cp .env.example .env
docker compose up -d --build --wait
curl -s localhost:8000/health        # {"status":"ok"}
```
O compose sobe `provider-fake`, `edge`, `gateway-db`, `gateway`, o job `gateway-keys` (provisiona as virtual keys e sai) e `app`.

Testes de caracterização (com o ambiente no ar):
```
uv run --with pytest --with requests pytest tests/characterization/
# ou: pip install -r tests/requirements.txt && pytest tests/characterization/
```

Script de métrica (gera CSV + gráfico A×I com a Main Sequence):
```
uv run --with matplotlib python metrics/measure.py app/helpdesk main
# para uma tag: git worktree add ../v1 v1-coupled && (rode o script desta branch sobre ../v1/app/helpdesk)
```

## Métrica

A régua é a do requisito 3 (Ca, Ce, I, A, D por módulo `.py` de `app/helpdesk/`). Os três CSVs e gráficos estão em `metrics/results/`.

- **v1-coupled:** A=0 em todos os componentes (nenhuma abstração). `config` e `schemas` com D=1,0, `llm` com D=0,8, as features com D≈0,25. O acoplamento ao provider está concentrado em `config` e `llm`.
- **v2-decoupled:** nasce a abstração `ports` (A=1,0, I=0,0, D=0,0) e o código que fala com o gateway vira um único componente, `adapters.gateway` (D=0,33, **fora** da zona de dor). As features passam a depender da porta abstrata.
- **main:** igual à v2 mais o `jobs` (store da F3 assíncrona). `adapters.gateway` segue em D=0,33 e nenhuma feature o importa; só `main` depende dele.

Exceções declaradas **estáveis por natureza** (na zona de dor pela fórmula, mas não um problema real): `config` (constantes), `schemas` (value types pydantic) e `jobs` (store de estado com interface mínima). Nenhuma é o componente do gateway nem uma feature. Detalhe no ADR 0008.

## Tabela de capacidades

| Capacidade (lógica) | Feature | Modelo primário | Fallback técnico | Fallback com modelo fraco | Máx. tentativas por destino |
|---|---|---|---|---|---|
| `classify` | F1 | `gpt-fake-large` (openai) | `claude-fake-large` (anthropic) | `gpt-fake-mini` (**ligado**) | 2 |
| `suggest` | F2 | `claude-fake-large` | `gpt-fake-large` | **não** (o `mini` degrada) | 2 |
| `topics` | F3 | `claude-fake-large` | `gpt-fake-large` | `claude-fake-mini` (**ligado**) | 2 |
| `extract` | F4 | `gpt-fake-large` | `claude-fake-large` | **não** (automação sem revisão) | 2 |

Timeouts por capacidade no gateway: `classify`/`extract` 4s, `suggest` 25s, `topics` 30s. O cliente HTTP da aplicação tem timeout de 60s como borda final. Configuração em `gateway/config.yaml`.

## Tabela de fallback (sem nenhum modelo `large` disponível)

| Feature | Comportamento | Resposta |
|---|---|---|
| F1 classify | cai para o modelo fraco (`gpt-fake-mini`) | `200` com a classificação |
| F2 suggest | falha explícita (sugestão rasa é pior que nenhuma) | erro (sem sucesso) |
| F3 topics | cai para o modelo fraco (`claude-fake-mini`), assíncrono | tarefa conclui `done` |
| F4 extract | falha explícita (um campo errado gera troca errada) | erro (sem sucesso) |

Evidência ao vivo (F1, dois `large` em `error_500`): `/admin/calls` mostra `gpt-fake-large` 500×2 → `claude-fake-large` 500×2 → `gpt-fake-mini` 200.

## Fluxos

### F1 Classificar — síncrono (≤3s)
```
curl -s -X POST localhost:8000/tickets/classification -H 'content-type: application/json' \
  -d '{"ticket_id":"TK-00042","text":"Meu pedido #481516 não chegou, urgente"}'
# 200 {"ticket_id":"TK-00042","category":"delivery","priority":"high"}
```

### F2 Sugerir — streaming SSE (1º trecho ≤1,5s)
```
curl -N -X POST localhost:8000/tickets/reply-suggestion -H 'content-type: application/json' \
  -d '{"ticket_id":"TK-00042","text":"Meu pedido #481516 não chegou, urgente"}'
# 200 Content-Type: text/event-stream
# data: {"chunk":"Olá! Sinto muito..."}  ...  event: end \n data: {"ticket_id":"TK-00042"}
```
Um erro no meio do stream (modo `midstream_error` do provider) chega como `event: error` dentro do próprio stream, depois do `200`.

### F3 Relatório — assíncrono request-reply
```
curl -i -X POST localhost:8000/reports/topics -H 'content-type: application/json' \
  -d '{"start":"2026-08-01","end":"2026-08-31"}'
# 202 Accepted  Location: /reports/topics/status/<id>  Retry-After: 5

curl -i localhost:8000/reports/topics/status/<id>
# 200 {"state":"running","progress":"1800/5000"}  ... até ...
# 303 See Other  Location: /reports/topics/<id>   (ou {"state":"failed","reason":...})

curl -s localhost:8000/reports/topics/<id>
# 200 {"start":...,"end":...,"total_tickets":5000,"topics":[...]}
```
Com os dois providers em `error_500`, a tarefa chega a `failed` (com motivo) em até 60s, nunca presa em `running`.

### F4 Extrair — síncrono (≤15s)
```
curl -s -X POST localhost:8000/tickets/extraction -H 'content-type: application/json' \
  -d '{"ticket_id":"TK-00042","text":"quero trocar o pedido #605065"}'
# 200 {"ticket_id":"TK-00042","order_number":"#605065","product":null}
```
Com o provider primário da F1 em `timeout`, a F1 responde (via fallback) em ~11s, sem `504` da borda.

## Troca de modelo

Para trocar o modelo físico de uma capacidade (ex.: baratear a `classify`):

1. Edite `gateway/config.yaml`, no bloco `model_name: classify`, o campo `litellm_params.model` (ex.: de `openai/gpt-fake-large` para `openai/gpt-fake-mini`).
2. Reinicie **só** o gateway: `docker compose restart gateway`.

A aplicação não é reconstruída nem reiniciada. A próxima chamada aparece em `/admin/calls` com o novo modelo.

## Roteiro de governança

As chaves de demonstração são provisionadas sem passo manual por `gateway/provision-keys.sh`. O gateway não expõe porta ao host; os comandos rodam na rede do compose:

```
NET=desafio-arquitetura-era-ia-1_default
cc(){ docker run --rm --network "$NET" curlimages/curl:8.11.1 -s -o /dev/null -w "%{http_code}\n" "$@"; }
curl -s -X POST localhost:8090/admin/reset   # zera o registro de chamadas

# Orçamento: a chave sk-budget-demo-0001 passa na 1ª chamada e é recusada a partir da 2ª
cc -X POST http://gateway:4000/v1/chat/completions -H "Authorization: Bearer sk-budget-demo-0001" \
   -H "Content-Type: application/json" -d '{"model":"classify","messages":[{"role":"user","content":"TASK: classify\nx"}],"max_tokens":200}'
cc -X POST http://gateway:4000/v1/chat/completions -H "Authorization: Bearer sk-budget-demo-0001" \
   -H "Content-Type: application/json" -d '{"model":"classify","messages":[{"role":"user","content":"TASK: classify\nx"}],"max_tokens":200}'
# a 2ª é recusada (orçamento estourado)

# Limite de requisições: a chave sk-ratelimit-demo-0001 (rpm 1) recebe 429 na 2ª no minuto
cc -X POST http://gateway:4000/v1/chat/completions -H "Authorization: Bearer sk-ratelimit-demo-0001" \
   -H "Content-Type: application/json" -d '{"model":"classify","messages":[{"role":"user","content":"TASK: classify\nx"}],"max_tokens":50}'
cc -X POST http://gateway:4000/v1/chat/completions -H "Authorization: Bearer sk-ratelimit-demo-0001" \
   -H "Content-Type: application/json" -d '{"model":"classify","messages":[{"role":"user","content":"TASK: classify\nx"}],"max_tokens":50}'
# a 2ª recebe 429
```
Em ambos os casos, a requisição recusada **não** aparece em `/admin/calls` (não chega ao provider).

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-politica-providers-e-teto-de-gasto.md) | corporativa | Providers homologados (OpenAI, Anthropic) e teto mensal de gasto com IA |
| [0002](docs/adr/0002-ai-gateway-litellm.md) | solução | AI Gateway (LiteLLM self-hosted) como ponto único à frente dos providers |
| [0003](docs/adr/0003-capacidades-logicas.md) | software | Capacidades lógicas e mapeamento para modelos físicos no gateway |
| [0004](docs/adr/0004-modo-de-execucao-por-feature.md) | solução | Modo de execução por feature (síncrono/streaming/assíncrono) |
| [0005](docs/adr/0005-politica-de-fallback.md) | solução | Política de fallback técnico e com modelo fraco, por feature |
| [0006](docs/adr/0006-banco-do-gateway.md) | software | Postgres como banco do gateway (virtual keys/orçamentos/limites) |
| [0007](docs/adr/0007-governanca-chaves-orcamentos-limites.md) | software | Chaves virtuais, orçamento e limite de requisições |
| [0008](docs/adr/0008-leitura-da-metrica.md) | software | Leitura crítica da métrica e exceções estáveis por natureza |

Marcos no git: tag `v1-coupled` (aplicação recebida + caracterização), tag `v2-decoupled` (refatorada atrás do gateway, mesmo comportamento), branch `main` (modos de execução decididos).
