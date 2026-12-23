from typing import Iterator

from . import config
from .ports import Gateway
from .schemas import ReplySuggestion, TicketInput


def suggest(ticket: TicketInput, gateway: Gateway) -> ReplySuggestion:
    """Sugestão completa (síncrona). Usada nas tags; na main a rota é streaming."""
    text = gateway.complete(config.SUGGEST, ticket.text)
    return ReplySuggestion(ticket_id=ticket.ticket_id, suggestion=text)


def suggest_stream(ticket: TicketInput, gateway: Gateway) -> Iterator[str]:
    """Sugestão em pedaços para o atendente ler e editar enquanto chega."""
    return gateway.stream(config.SUGGEST, ticket.text)
