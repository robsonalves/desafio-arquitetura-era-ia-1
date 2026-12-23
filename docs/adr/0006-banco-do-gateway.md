# 0006. Usar Postgres como banco do gateway

- Status: aceita
- Data: 2026-12-23
- Nível: software

## Contexto

A governança do requisito 5 (chaves virtuais, orçamentos, limites de requisição — ADR 0007) exige que o gateway guarde estado por chave: quanto cada uma já gastou e quantas requisições fez. O LiteLLM mantém isso num banco relacional; sem banco, não há virtual key nem orçamento.

## Opções consideradas

1. Sem banco: usar só a master key do gateway, sem orçamento nem limite.
2. SQLite embutido no container do gateway.
3. Um Postgres dedicado como serviço do compose.

## Decisão

Adotar a opção 3: um serviço `gateway-db` (Postgres) no compose, usado só pelo gateway. É o caminho suportado pelo LiteLLM para virtual keys e orçamentos, e é o único serviço extra além de `app` e `gateway` (mais o `gateway-keys`, que é um job efêmero de provisão, não um serviço de runtime).

## Consequências

- Melhora: habilita toda a governança do ADR 0007.
- Piora/necessário: mais um container a subir. Sobreviver a reinício do banco não é cobrado (estado de orçamento é aceitável recomeçar); por isso o `gateway-db` não tem volume, e um clone limpo nasce com os orçamentos zerados.

## Evidência

`gateway/config.yaml` tem `general_settings.database_url`, e o serviço `gateway` recebe `DATABASE_URL` apontando para `gateway-db`. As virtual keys são criadas por `gateway/provision-keys.sh` via `POST /key/generate` (precisa do banco).
