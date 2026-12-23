"""Adapter concreto da porta Gateway: fala com o AI Gateway (LiteLLM).

Este é o ÚNICO componente da aplicação que conhece o gateway (endereço, chave,
protocolo). As features não o importam; só o ponto de composição (main.py) o
instancia. Troca de provider/modelo é configuração do gateway, não toca aqui.
"""

from __future__ import annotations

from typing import Iterator

from openai import OpenAI

from .. import config
from ..ports import Gateway


class LiteLLMGateway(Gateway):
    def __init__(self, base_url: str, api_key: str, timeout: float) -> None:
        self._client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=0)

    def _messages(self, capability: str, content: str) -> list[dict]:
        # A primeira linha diz a tarefa ao provider simulado; o nome lógico da
        # capacidade coincide com o nome da tarefa.
        return [{"role": "user", "content": f"TASK: {capability}\n{content}"}]

    def complete(self, capability: str, content: str) -> str:
        response = self._client.chat.completions.create(
            model=capability,
            messages=self._messages(capability, content),
            max_tokens=config.MAX_OUTPUT_TOKENS,
        )
        return response.choices[0].message.content or ""

    def stream(self, capability: str, content: str) -> Iterator[str]:
        stream = self._client.chat.completions.create(
            model=capability,
            messages=self._messages(capability, content),
            max_tokens=config.MAX_OUTPUT_TOKENS,
            stream=True,
        )
        for chunk in stream:
            piece = chunk.choices[0].delta.content if chunk.choices else None
            if piece:
                yield piece

