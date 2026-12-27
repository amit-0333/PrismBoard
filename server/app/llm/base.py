"""The one call the agent loop needs from a model, and the reply it expects."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Block:
    """A content block, shaped like the SDK's TextBlock / ToolUseBlock."""

    type: str
    text: str = ""
    id: str = ""
    name: str = ""
    input: dict = field(default_factory=dict)


@dataclass
class Turn:
    content: list[Any]  # Block objects
    stop_reason: str
    model: str = ""
    usage: dict = field(default_factory=dict)


class LLM(Protocol):
    name: str

    def create(self, *, system: str, tools: list[dict], messages: list[dict]) -> Turn:
        """One model turn for the conversation so far."""
        ...
