# Testes de caracterização

Fixam o comportamento observado da v1 do helpdesk (corpo das respostas das 4
features, pela borda), servindo de rede de segurança para a refatoração. A mesma
suíte passa em `v1-coupled` e `v2-decoupled`.

## Como rodar

Com o ambiente no ar (`docker compose up -d --build --wait`) e as dependências
instaladas (`pip install -r tests/requirements.txt`):

```
pytest tests/characterization/
```

Aponta para `http://localhost:8000` (a borda) por padrão; use `HELPDESK_URL`
para outro endereço. As respostas esperadas ficam em `expected/`, capturadas da
v1 (provider-fake determinístico).
