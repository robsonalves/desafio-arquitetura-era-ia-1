"""Configuração da aplicação.

Só nomes LÓGICOS e o endereço/chave do gateway. Nenhum nome de modelo físico e
nenhuma chave de provider moram aqui: isso é responsabilidade do gateway
(ver gateway/config.yaml e o ADR do gateway).
"""

import os

GATEWAY_BASE_URL = os.environ["GATEWAY_BASE_URL"]
GATEWAY_KEY = os.environ["GATEWAY_KEY"]

# Capacidades lógicas expostas pelo gateway, uma por feature.
CLASSIFY = "classify"
SUGGEST = "suggest"
TOPICS = "topics"
EXTRACT = "extract"

MAX_OUTPUT_TOKENS = 2000

TICKETS_FILE = os.environ.get("TICKETS_FILE", "/data/tickets.jsonl")
TICKETS_PER_CALL = 150

# Timeout do cliente HTTP para o gateway. É só a borda de segurança final: o
# bound real por capacidade (curto p/ F1/F4, longo p/ sugestão/relatório) é
# aplicado no gateway (gateway/config.yaml).
GATEWAY_CLIENT_TIMEOUT = 60.0
