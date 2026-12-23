"""Estado em memória das tarefas assíncronas (F3).

O relatório do mês não tem ninguém esperando e demora: vira uma tarefa de fundo.
Este módulo guarda o estado de cada tarefa (pending/running/done/failed) com
progresso e resultado. Sobreviver a reinício está fora de escopo (requisito).
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass
from typing import Any

PENDING, RUNNING, DONE, FAILED = "pending", "running", "done", "failed"


@dataclass
class Job:
    state: str = PENDING
    progress: str = ""
    result: Any = None
    reason: str = ""


_jobs: dict[str, Job] = {}
_lock = threading.Lock()


def create() -> str:
    job_id = uuid.uuid4().hex[:8]
    with _lock:
        _jobs[job_id] = Job()
    return job_id


def get(job_id: str) -> Job | None:
    with _lock:
        return _jobs.get(job_id)


def update(job_id: str, **changes: Any) -> None:
    with _lock:
        job = _jobs.get(job_id)
        if job is not None:
            for key, value in changes.items():
                setattr(job, key, value)
