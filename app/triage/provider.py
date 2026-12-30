"""Text providers for triage: Protocol, MockLLM, optional Ollama adapter."""
from __future__ import annotations

from collections import deque
from typing import Protocol


class TextProvider(Protocol):
    """Minimal provider interface: prompt -> raw text."""

    def generate(self, prompt: str) -> str:  # pragma: no cover - protocol
        ...


class MockLLM:
    """Queue-based test double: each call pops the next response or raises it."""

    def __init__(self, *responses):
        self.responses: deque = deque(responses)
        self.prompts: list[str] = []
        self.calls: int = 0

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        self.calls += 1
        if not self.responses:
            raise AssertionError("Незапланований виклик провайдера")
        response = self.responses.popleft()
        if isinstance(response, Exception):
            raise response
        return response


class OllamaProvider:
    """Optional adapter for local Ollama /api/generate (provider=llm)."""

    def __init__(self, model: str = "llama3.1",
                 base_url: str = "http://localhost:11434",
                 timeout: float = 8.0):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.calls = 0

    def generate(self, prompt: str) -> str:
        import json
        import urllib.request

        self.calls += 1
        payload = json.dumps({
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            body = resp.read().decode("utf-8")
        data = json.loads(body)
        return data["response"]
