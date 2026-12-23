import json

from fastapi import HTTPException

from . import config, tickets
from .ports import Gateway
from .schemas import PeriodInput, Topic, TopicsReport


def _accumulate(totals: dict, answer: dict) -> None:
    for item in answer["topics"]:
        current = totals.setdefault(item["topic"], {"count": 0, "examples": []})
        current["count"] += item["count"]
        current["examples"] = (current["examples"] + item["examples"])[:3]


def compute_topics(start, end, gateway: Gateway) -> TopicsReport:
    """Processa o período em lotes (o mês inteiro não cabe na janela)."""
    selected = tickets.in_period(start, end)
    totals: dict[str, dict] = {}
    for first in range(0, len(selected), config.TICKETS_PER_CALL):
        batch = selected[first:first + config.TICKETS_PER_CALL]
        content = "\n".join(f"[{t['id']}] {t['text']}" for t in batch)
        answer = json.loads(gateway.complete(config.TOPICS, content))
        _accumulate(totals, answer)
    items = [Topic(topic=name, **data) for name, data in totals.items()]
    items.sort(key=lambda t: (-t.count, t.topic))
    return TopicsReport(start=start, end=end, total_tickets=len(selected), topics=items)


def topics(period: PeriodInput, gateway: Gateway) -> TopicsReport:
    if period.start > period.end:
        raise HTTPException(status_code=422, detail="A data inicial é posterior à data final")
    return compute_topics(period.start, period.end, gateway)


def run_job(job_id, start, end, gateway: Gateway) -> None:
    """Processa o relatório em background, atualizando o estado da tarefa.

    Uma falha de provider que o gateway não contorna vira estado `failed` com
    motivo, nunca uma tarefa presa em `running`."""
    from . import jobs

    jobs.update(job_id, state=jobs.RUNNING)
    try:
        selected = tickets.in_period(start, end)
        totals: dict[str, dict] = {}
        total = len(selected)
        done = 0
        for first in range(0, total, config.TICKETS_PER_CALL):
            batch = selected[first:first + config.TICKETS_PER_CALL]
            content = "\n".join(f"[{t['id']}] {t['text']}" for t in batch)
            _accumulate(totals, json.loads(gateway.complete(config.TOPICS, content)))
            done = min(done + len(batch), total)
            jobs.update(job_id, progress=f"{done}/{total}")
        items = [Topic(topic=name, **data) for name, data in totals.items()]
        items.sort(key=lambda t: (-t.count, t.topic))
        report = TopicsReport(start=start, end=end, total_tickets=total, topics=items)
        jobs.update(job_id, state=jobs.DONE, result=report.model_dump(mode="json"))
    except Exception as exc:  # noqa: BLE001 - qualquer falha vira estado failed visível
        jobs.update(job_id, state=jobs.FAILED, reason=f"Falha ao gerar o relatório: {exc}")
