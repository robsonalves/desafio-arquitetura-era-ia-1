#!/bin/sh
# Cria as virtual keys do gateway sem passo manual. Roda uma vez na subida.
# best-effort: re-runs não falham se a chave já existe
GW="http://gateway:4000"
gen() {
  curl -sS -X POST "$GW/key/generate" \
    -H "Authorization: Bearer $MASTER_KEY" \
    -H "Content-Type: application/json" \
    -d "$1"
  echo || true
}
# Chave da aplicação: acesso a todas as capacidades, orçamento folgado.
gen "{\"key\":\"$APP_KEY\",\"models\":[\"classify\",\"classify-fallback\",\"suggest\",\"suggest-fallback\",\"classify-weak\",\"topics-weak\",\"topics\",\"topics-fallback\",\"extract\",\"extract-fallback\"],\"max_budget\":1000}"
# Chave de demonstração de ORÇAMENTO: teto mínimo, estoura na primeira chamada.
gen "{\"key\":\"$BUDGET_DEMO_KEY\",\"models\":[\"classify\"],\"max_budget\":0.000000001}"
# Chave de demonstração de LIMITE DE REQUISIÇÕES: 1 req/min.
gen "{\"key\":\"$RATELIMIT_DEMO_KEY\",\"models\":[\"classify\"],\"rpm_limit\":1}"
echo "virtual keys provisionadas"
