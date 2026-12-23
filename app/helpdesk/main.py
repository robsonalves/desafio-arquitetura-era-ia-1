"""Ponto de composição e rotas HTTP.

É o único lugar que conhece o adapter concreto (LiteLLMGateway). O modo de
execução de cada feature (requisito 6) é decidido aqui, a partir das
características do contrato:
- F1 classificar: síncrono (o cliente espera a confirmação; saída curta).
- F2 sugerir: streaming (o atendente lê e edita assim que o texto começa).
- F3 relatório: assíncrono request-reply (ninguém espera; 5.000 tickets, longo).
- F4 extrair: síncrono (alimenta automação; sem gente olhando, mas rápido).
"""

import json
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from . import classification, config, extraction, jobs, report, suggestion
from .adapters.gateway import LiteLLMGateway
from .ports import Gateway
from .schemas import Classification, OrderData, PeriodInput, TicketInput

_gateway: Gateway = LiteLLMGateway(
    base_url=config.GATEWAY_BASE_URL,
    api_key=config.GATEWAY_KEY,
    timeout=config.GATEWAY_CLIENT_TIMEOUT,
)

app = FastAPI(title="Helpdesk")


@app.get("/health")
def health():
    return {"status": "ok"}


# --- F1: síncrono ------------------------------------------------------------

@app.post("/tickets/classification")
def classify_ticket(ticket: TicketInput) -> Classification:
    return classification.classify(ticket, _gateway)


# --- F4: síncrono ------------------------------------------------------------

@app.post("/tickets/extraction")
def extract_order_data(ticket: TicketInput) -> OrderData:
    return extraction.extract(ticket, _gateway)


# --- F2: streaming (SSE) -----------------------------------------------------

def _sse(event: str | None, data: dict) -> str:
    prefix = f"event: {event}\n" if event else ""
    return f"{prefix}data: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/tickets/reply-suggestion")
def suggest_reply(ticket: TicketInput):
    def stream():
        try:
            for piece in suggestion.suggest_stream(ticket, _gateway):
                yield _sse(None, {"chunk": piece})
            yield _sse("end", {"ticket_id": ticket.ticket_id})
        except Exception:  # noqa: BLE001 - erro no meio do stream vira evento error
            # O status 200 já foi enviado; o erro chega como evento no stream.
            yield _sse("error", {"ticket_id": ticket.ticket_id,
                                 "message": "A geração foi interrompida"})

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


# --- F3: assíncrono request-reply --------------------------------------------

@app.post("/reports/topics")
def topics_report(period: PeriodInput):
    if period.start > period.end:
        raise HTTPException(status_code=422, detail="A data inicial é posterior à data final")
    job_id = jobs.create()
    thread = threading.Thread(
        target=report.run_job,
        args=(job_id, period.start, period.end, _gateway),
        daemon=True,
    )
    thread.start()
    return JSONResponse(
        status_code=202,
        content={"job_id": job_id, "state": jobs.PENDING},
        headers={"Location": f"/reports/topics/status/{job_id}", "Retry-After": "5"},
    )


@app.get("/reports/topics/status/{job_id}")
def topics_status(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    if job.state == jobs.DONE:
        return JSONResponse(
            status_code=303,
            content={"state": jobs.DONE},
            headers={"Location": f"/reports/topics/{job_id}"},
        )
    if job.state == jobs.FAILED:
        return {"state": jobs.FAILED, "reason": job.reason}
    return {"state": job.state, "progress": job.progress}


@app.get("/reports/topics/{job_id}")
def topics_result(job_id: str):
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    if job.state != jobs.DONE:
        raise HTTPException(status_code=409, detail="O relatório ainda não está pronto")
    return job.result
