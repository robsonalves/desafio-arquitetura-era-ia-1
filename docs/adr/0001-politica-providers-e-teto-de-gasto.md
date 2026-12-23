# 0001. Definir providers aceitos e um teto mensal de gasto com IA

- Status: aceita
- Data: 2026-12-23
- Nível: corporativa

## Contexto

A empresa colocou IA em quatro pontos do helpdesk sem política: uma feature usa OpenAI, outra Anthropic, "porque funcionou melhor no teste", com as chaves espalhadas na configuração da aplicação. Sem uma decisão corporativa sobre quais providers são aceitos e quanto se pode gastar, o custo é imprevisível e cada time escolhe modelo por conta própria.

## Opções consideradas

1. Nenhuma política: cada feature escolhe provider e modelo livremente.
2. Um único provider obrigatório para tudo.
3. Lista de providers homologados (OpenAI e Anthropic) + um teto de gasto mensal governado em um ponto só.

## Decisão

Adotar a opção 3. Os providers homologados são OpenAI e Anthropic (equivalentes para o nosso uso: os modelos `large` dos dois dão a mesma saída). O gasto com IA tem um teto mensal, aplicado por chave de orçamento no gateway (ADR 0007), e não por acordo informal. Manter dois providers é decisão de resiliência: é o que permite o fallback técnico cruzado (ADR 0005).

## Consequências

- Melhora: custo com teto observável; trocar/derrubar um provider não para o negócio.
- Piora/necessário: operar o gateway e o seu banco (ADR 0002, 0006); revisar a lista de providers quando contratos mudarem.

## Evidência

`gateway/config.yaml` lista apenas modelos de OpenAI e Anthropic. O teto se comprova pelo roteiro de governança (README): a chave `sk-budget-demo-0001` é recusada ao estourar o orçamento, sem chegar ao provider (`/admin/calls` não cresce).
