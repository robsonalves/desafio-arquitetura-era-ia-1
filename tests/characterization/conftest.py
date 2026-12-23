"""Fixtures da suite de caracterizacao.

Exercita o helpdesk pela BORDA (o avaliador sempre usa a borda). As respostas
esperadas foram capturadas da v1 recebida (provider-fake e deterministico) e
ficam em `expected/`. A mesma suite passa em `v1-coupled` e `v2-decoupled`.
"""

import json
import os
from pathlib import Path

import pytest
import requests

BASE_URL = os.environ.get("HELPDESK_URL", "http://localhost:8000")
EXPECTED = Path(__file__).parent / "expected"
TIMEOUT = 120  # a F3 faz uma chamada ao modelo e leva alguns segundos


@pytest.fixture(scope="session")
def base_url() -> str:
    return BASE_URL


def esperado(nome: str) -> dict:
    return json.loads((EXPECTED / f"{nome}.json").read_text(encoding="utf-8"))


def post(path: str, body: dict):
    return requests.post(f"{BASE_URL}{path}", json=body, timeout=TIMEOUT)
