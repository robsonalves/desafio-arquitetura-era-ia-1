"""Porta (abstração) do acesso a modelos de linguagem.

A aplicação pede uma CAPACIDADE lógica (classify, suggest, topics, extract) e
nunca um modelo físico. Quem implementa esta porta decide como falar com a
infraestrutura. É a inversão de dependência do módulo 02 aplicada à IA: as
features dependem desta abstração, não de um SDK concreto.
"""

from __future__ import annotations

from typing import Iterator, Protocol


class Gateway(Protocol):
    """Contrato que as features usam para chamar um modelo por capacidade."""

    def complete(self, capability: str, content: str) -> str:
        """Resposta completa (síncrona) da capacidade para o conteúdo."""
        ...

    def stream(self, capability: str, content: str) -> Iterator[str]:
        """Resposta em pedaços (streaming) da capacidade para o conteúdo."""
        ...
