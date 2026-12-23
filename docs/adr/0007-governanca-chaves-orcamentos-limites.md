# 0007. Governar acesso por chaves virtuais, com orçamento e limite de requisições

- Status: aceita
- Data: 2026-12-23
- Nível: software

## Contexto

Na v1 as chaves dos providers vivem na configuração da aplicação, sem teto de gasto nem limite de uso. O ADR 0001 pede um teto mensal governado em um ponto só; o ADR 0002 trouxe o gateway como esse ponto.

## Opções consideradas

1. A aplicação usa a master key do gateway (sem granularidade).
2. A aplicação usa uma virtual key própria, com orçamento e limites, e as chaves dos providers ficam só no gateway.

## Decisão

Adotar a opção 2. As chaves `FAKE_OPENAI_KEY`/`FAKE_ANTHROPIC_KEY` existem só no serviço `gateway`. A aplicação usa a virtual key `GATEWAY_KEY` (`sk-app-local-0001`), com orçamento. As chaves são provisionadas sem passo manual por `gateway/provision-keys.sh`, que roda uma vez na subida (serviço `gateway-keys`) e cria também duas chaves de demonstração: uma com orçamento mínimo e uma com `rpm_limit` 1. Uma requisição fora do orçamento ou do limite é recusada pelo gateway antes de chegar ao provider.

## Consequências

- Melhora: credencial de provider fora da aplicação; gasto e uso com teto observável; dá para cortar uma chave sem mexer na aplicação.
- Piora/necessário: provisionar as chaves na subida (feito pelo `gateway-keys`); o estado de orçamento vive no banco (ADR 0006).

## Evidência

`docker compose exec app env` não contém chaves de provider. Roteiro de governança (README): a chave `sk-budget-demo-0001` é recusada ao estourar o orçamento e a `sk-ratelimit-demo-0001` recebe `429` na 2ª requisição no minuto; em ambos, `/admin/calls` não cresce (a recusada não chega ao provider).
