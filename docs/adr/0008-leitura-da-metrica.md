# 0008. Ler a métrica de acoplamento e declarar as exceções estáveis por natureza

- Status: aceita
- Data: 2026-12-23
- Nível: software

## Contexto

A refatoração usou a Main Sequence (A×I, régua do requisito 3) como critério de pronto, medida em `metrics/` nas três versões. A fórmula marca na zona de dor (A<0,5, I<0,5, D≥0,5) qualquer componente concreto e muito dependido, mesmo que seja estável por natureza e não um problema real.

## Opções consideradas

1. Tratar todo componente na zona de dor como defeito e refatorar até zerar.
2. Ler a métrica de forma crítica: refatorar o que é problema (o acoplamento ao provider) e declarar as exceções estáveis por natureza, com justificativa.

## Decisão

Adotar a opção 2. A refatoração atacou o acoplamento real: na `main`, `ports` é abstrato (A=1,0, D=0,0), o código que chama o gateway fica num único componente (`adapters.gateway`, D=0,33, fora da zona de dor) e nenhuma feature o importa; só `main` depende dele. Ficam na zona de dor, declarados estáveis por natureza:

- `config` (A=0, I=0, D=1,0): constantes de configuração, sem lógica; muda raramente.
- `schemas` (A=0, I=0, D=1,0): value types do domínio (pydantic), contrato das features.
- `jobs` (A=0, I=0, D=1,0): store de estado em memória com interface mínima (`create`/`get`/`update`); é um detalhe de infraestrutura estável.

Nenhuma dessas é o componente que chama o gateway nem uma feature. Não foi criado import algum só para mexer na fórmula.

## Consequências

- Melhora: a comparação v1 → v2 → main mostra a abstração nascendo (A=0 em tudo na v1; `ports` A=1,0 na v2/main) e o gateway num único ponto.
- Piora/necessário: as exceções precisam continuar verdadeiras; se `config`/`schemas`/`jobs` ganharem lógica, a exceção cai.

## Evidência

`metrics/results/main.csv` e o gráfico `main.png`. Reproduzível: `uv run --with matplotlib python metrics/measure.py app/helpdesk main`.
