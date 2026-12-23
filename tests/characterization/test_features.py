"""Testes das 4 features na `main`, pela borda.

F1 e F4 continuam síncronas e fixam o corpo completo (os mesmos valores das
tags v1/v2). F2 e F3 mudaram de modo na `main` (requisito 6): F2 é streaming e
F3 é assíncrona, então estes testes verificam o contrato NOVO e reconstroem o
resultado para comparar com o comportamento fixado. Cada feature tem um caso de
erro de entrada. (Nas tags v1-coupled/v2-decoupled esta suíte fixava as quatro
como síncronas; o histórico do comportamento antigo está lá.)
"""

import json
import time

import requests
from conftest import BASE_URL, TIMEOUT, esperado, post

TICKET = {
    "ticket_id": "TK-00042",
    "text": "Meu pedido #481516 não chegou e já passou do prazo, urgente",
}
TICKET_TROCA = {
    "ticket_id": "TK-00099",
    "text": "Quero trocar o tênis Nike do pedido #605065 que veio com defeito",
}


# --- F1 Classificar (síncrono) ------------------------------------------------

def test_f1_classificacao_corpo_completo():
    r = post("/tickets/classification", TICKET)
    assert r.status_code == 200
    assert r.json() == esperado("f1")


def test_f1_classificacao_sem_texto_erro():
    r = post("/tickets/classification", {"ticket_id": "TK-1"})
    assert r.status_code == 422


# --- F2 Sugerir resposta (streaming SSE) --------------------------------------

def test_f2_sugestao_streaming():
    with requests.post(f"{BASE_URL}/tickets/reply-suggestion", json=TICKET,
                       stream=True, timeout=TIMEOUT) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        chunks, encerrou = [], False
        for raw in r.iter_lines():
            if not raw:
                continue
            line = raw.decode("utf-8")
            if line.startswith("event: end"):
                encerrou = True
            elif line.startswith("data:"):
                payload = json.loads(line[len("data:"):].strip())
                if "chunk" in payload:
                    chunks.append(payload["chunk"])
    # O texto reconstruído do stream é o mesmo comportamento fixado da sugestão.
    assert encerrou
    assert "".join(chunks) == esperado("f2")["suggestion"]


def test_f2_sugestao_sem_texto_erro():
    r = post("/tickets/reply-suggestion", {"ticket_id": "TK-1"})
    assert r.status_code == 422


# --- F3 Relatório de temas (assíncrono request-reply) -------------------------

def test_f3_relatorio_assincrono():
    r = post("/reports/topics", {"start": "2026-08-01", "end": "2026-08-01"})
    assert r.status_code == 202
    assert r.headers["Location"]
    assert r.headers["Retry-After"]
    status_url = BASE_URL + r.headers["Location"]
    resultado = None
    for _ in range(60):
        s = requests.get(status_url, allow_redirects=False, timeout=TIMEOUT)
        if s.status_code == 303:
            resultado = requests.get(BASE_URL + s.headers["Location"], timeout=TIMEOUT).json()
            break
        assert s.status_code == 200 and s.json()["state"] in ("pending", "running")
        time.sleep(1)
    assert resultado == esperado("f3")


def test_f3_relatorio_inicio_depois_do_fim_erro():
    r = post("/reports/topics", {"start": "2026-08-31", "end": "2026-08-01"})
    assert r.status_code == 422


# --- F4 Extrair dados do pedido (síncrono) ------------------------------------

def test_f4_extracao_corpo_completo():
    r = post("/tickets/extraction", TICKET_TROCA)
    assert r.status_code == 200
    assert r.json() == esperado("f4")


def test_f4_extracao_sem_texto_erro():
    r = post("/tickets/extraction", {"ticket_id": "TK-1"})
    assert r.status_code == 422
