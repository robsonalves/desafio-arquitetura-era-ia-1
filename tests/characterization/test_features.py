"""Testes de caracterizacao (Feathers): fixam o COMPORTAMENTO observado da v1.

Cada teste fixa o corpo completo da resposta (campos e valores), nao so o
status, para que uma refatoracao que mude o comportamento seja detectada. Ha
pelo menos um caso de erro de entrada por feature.
"""

from conftest import esperado, post

TICKET = {
    "ticket_id": "TK-00042",
    "text": "Meu pedido #481516 não chegou e já passou do prazo, urgente",
}
TICKET_TROCA = {
    "ticket_id": "TK-00099",
    "text": "Quero trocar o tênis Nike do pedido #605065 que veio com defeito",
}


# --- F1 Classificar -----------------------------------------------------------

def test_f1_classificacao_corpo_completo():
    r = post("/tickets/classification", TICKET)
    assert r.status_code == 200
    assert r.json() == esperado("f1")  # {ticket_id, category, priority}


def test_f1_classificacao_sem_texto_erro():
    r = post("/tickets/classification", {"ticket_id": "TK-1"})
    assert r.status_code == 422


# --- F2 Sugerir resposta ------------------------------------------------------

def test_f2_sugestao_corpo_completo():
    r = post("/tickets/reply-suggestion", TICKET)
    assert r.status_code == 200
    assert r.json() == esperado("f2")  # {ticket_id, suggestion: <texto longo fixo>}


def test_f2_sugestao_sem_texto_erro():
    r = post("/tickets/reply-suggestion", {"ticket_id": "TK-1"})
    assert r.status_code == 422


# --- F3 Relatorio de temas ----------------------------------------------------

def test_f3_relatorio_dia_curto_corpo_completo():
    # 2026-08-01 tem 137 tickets (um unico lote), entao a resposta e estavel.
    r = post("/reports/topics", {"start": "2026-08-01", "end": "2026-08-01"})
    assert r.status_code == 200
    assert r.json() == esperado("f3")  # {start, end, total_tickets, topics}


def test_f3_relatorio_inicio_depois_do_fim_erro():
    r = post("/reports/topics", {"start": "2026-08-31", "end": "2026-08-01"})
    assert r.status_code == 422


# --- F4 Extrair dados do pedido ----------------------------------------------

def test_f4_extracao_corpo_completo():
    r = post("/tickets/extraction", TICKET_TROCA)
    assert r.status_code == 200
    assert r.json() == esperado("f4")  # {ticket_id, order_number, product}


def test_f4_extracao_sem_texto_erro():
    r = post("/tickets/extraction", {"ticket_id": "TK-1"})
    assert r.status_code == 422
