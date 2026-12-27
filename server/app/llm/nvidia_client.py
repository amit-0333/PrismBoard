"""NVIDIA's free endpoint (OpenAI-compatible) behind the same interface as Claude.

The agent loop uses its own text and tool_use blocks; this translates both ways.
"""

from __future__ import annotations

import json
import re
import time

import httpx

from app.core.errors import LLMError
from app.llm.base import Block, Turn

THINK = re.compile(r"<think>.*?</think>", re.S)


def to_openai(system: str, messages: list[dict]) -> list[dict]:
    out: list[dict] = [{"role": "system", "content": system}]
    for message in messages:
        content = message["content"]
        if isinstance(content, str):
            out.append({"role": message["role"], "content": content})
        elif message["role"] == "assistant":
            entry: dict = {
                "role": "assistant",
                "content": "".join(b.text for b in content if b.type == "text"),
            }
            calls = [
                {
                    "id": b.id,
                    "type": "function",
                    "function": {"name": b.name, "arguments": json.dumps(b.input)},
                }
                for b in content
                if b.type == "tool_use"
            ]
            if calls:
                entry["tool_calls"] = calls
            out.append(entry)
        else:
            for block in content:
                if block["type"] == "tool_result":
                    out.append(
                        {
                            "role": "tool",
                            "tool_call_id": block["tool_use_id"],
                            "content": block["content"],
                        }
                    )
                else:
                    out.append({"role": "user", "content": block["text"]})
    return out


def _arguments(raw: str | None) -> dict:
    """Parse tool arguments. Some models send nested objects as JSON strings."""
    try:
        args = json.loads(raw or "{}")
        for key in ("query", "dashboard", "ops"):
            if isinstance(args.get(key), str):
                args[key] = json.loads(args[key])
        return args
    except (json.JSONDecodeError, AttributeError):
        return {}  # the tool rejects it and the model can try again


class NvidiaLLM:
    name = "nvidia"

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        base_url: str,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise LLMError("No NVIDIA key. Set NVIDIA_API_KEY in server/.env.")
        self.model = model
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = client or httpx.Client(timeout=180)

    def create(self, *, system: str, tools: list[dict], messages: list[dict]) -> Turn:
        body = {
            "model": self.model,
            "messages": to_openai(system, messages),
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t["description"],
                        "parameters": t["input_schema"],
                    },
                }
                for t in tools
            ],
            "temperature": 0.2,
            "max_tokens": 8000,
        }
        response = self._post(body)
        try:
            choice = response.json()["choices"][0]
            message = choice["message"]
        except (ValueError, KeyError, IndexError) as exc:
            raise LLMError("NVIDIA returned an unexpected reply.") from exc

        blocks = []
        text = THINK.sub("", message.get("content") or "").strip()
        if text:
            blocks.append(Block(type="text", text=text))
        for i, call in enumerate(message.get("tool_calls") or []):
            blocks.append(
                Block(
                    type="tool_use",
                    id=call.get("id") or f"call_{len(messages)}_{i}",
                    name=call["function"]["name"],
                    input=_arguments(call["function"].get("arguments")),
                )
            )
        if any(b.type == "tool_use" for b in blocks):
            stop = "tool_use"
        else:
            stop = "max_tokens" if choice.get("finish_reason") == "length" else "end_turn"
        return Turn(content=blocks, stop_reason=stop, model=self.model)

    def _post(self, body: dict) -> httpx.Response:
        for attempt in range(3):
            try:
                response = self._client.post(self._url, json=body, headers=self._headers)
            except httpx.HTTPError as exc:
                raise LLMError(f"Could not reach NVIDIA ({type(exc).__name__}).") from exc
            if response.status_code == 429 and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            if response.status_code >= 400:
                raise LLMError(f"NVIDIA error {response.status_code}: {response.text[:300]}")
            return response
        raise LLMError("NVIDIA request failed.")
