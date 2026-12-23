# 0002. Pôr um AI Gateway (LiteLLM self-hosted) à frente dos providers

- Status: aceita
- Data: 2026-12-23
- Nível: solução

## Contexto

Na v1 a aplicação depende de detalhes concretos e voláteis: o provider, o nome do modelo físico, o formato da API e a credencial, tudo dentro de `app/helpdesk/` (`config.py`, `llm.py`). A métrica confirma o acoplamento: `config` e `schemas` com D=1.0, `llm` com D=0.8, e A=0 em todos os componentes (nenhuma abstração). Trocar um modelo exige editar código e reconstruir a aplicação (Dor 4).

## Opções consideradas

1. Uma camada de abstração só na aplicação (sem serviço), escondendo os SDKs.
2. Um gateway SaaS gerenciado.
3. Um AI Gateway self-hosted (LiteLLM Proxy) como serviço `gateway` no compose.

## Decisão

Adotar a opção 3. O LiteLLM roda como serviço `gateway`, e a aplicação passa a pedir uma capacidade lógica (ADR 0003) por uma única chave do gateway. Credencial, custo, limites e resiliência saem de cada feature e vão para um lugar só. O SaaS foi descartado porque o avaliador precisa subir tudo localmente. A camada só-na-aplicação foi descartada porque não centraliza credencial, orçamento e limites fora do processo da aplicação.

## Consequências

- Melhora: a aplicação deixa de conhecer provider/modelo/credencial; `ports.Gateway` passa a ser a abstração (A=1.0, D=0.0 na v2) e o código que fala com o gateway fica em um único componente (`adapters.gateway`, D=0.33).
- Piora/necessário: mais duas peças a operar (o gateway e o banco dele, ADR 0006).

## Evidência

`grep -rE "gpt-fake|claude-fake" app/` e `grep -rE "FAKE_OPENAI_KEY|FAKE_ANTHROPIC_KEY" app/` não retornam nada na `main`. `docker compose exec app env` mostra só `GATEWAY_BASE_URL` e `GATEWAY_KEY`. `metrics/results/v2-decoupled.csv` mostra `ports` A=1.0 e `adapters.gateway` D=0.33.
