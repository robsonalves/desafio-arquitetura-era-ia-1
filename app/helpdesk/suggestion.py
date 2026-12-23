from . import config
from .ports import Gateway
from .schemas import ReplySuggestion, TicketInput


def suggest(ticket: TicketInput, gateway: Gateway) -> ReplySuggestion:
    text = gateway.complete(config.SUGGEST, ticket.text)
    return ReplySuggestion(ticket_id=ticket.ticket_id, suggestion=text)
