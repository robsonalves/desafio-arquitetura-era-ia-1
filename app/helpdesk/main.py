"""Ponto de composição e rotas (v2-decoupled).

Único lugar que conhece o adapter concreto (LiteLLMGateway): aqui o gateway é
montado e injetado nas features, que dependem só da porta `Gateway`. Na
v2-decoupled as quatro features respondem de forma síncrona (mesmo contrato da
v1), agora pelo gateway. Os modos de execução mudam na `main` (requisito 6).
"""

from fastapi import FastAPI

from . import classification, config, extraction, report, suggestion
from .adapters.gateway import LiteLLMGateway
from .ports import Gateway
from .schemas import (Classification, OrderData, PeriodInput, ReplySuggestion,
                      TicketInput, TopicsReport)

_gateway: Gateway = LiteLLMGateway(
    base_url=config.GATEWAY_BASE_URL,
    api_key=config.GATEWAY_KEY,
    timeout=config.GATEWAY_CLIENT_TIMEOUT,
)

app = FastAPI(title="Helpdesk")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/tickets/classification")
def classify_ticket(ticket: TicketInput) -> Classification:
    return classification.classify(ticket, _gateway)


@app.post("/tickets/reply-suggestion")
def suggest_reply(ticket: TicketInput) -> ReplySuggestion:
    return suggestion.suggest(ticket, _gateway)


@app.post("/tickets/extraction")
def extract_order_data(ticket: TicketInput) -> OrderData:
    return extraction.extract(ticket, _gateway)


@app.post("/reports/topics")
def topics_report(period: PeriodInput) -> TopicsReport:
    return report.topics(period, _gateway)
