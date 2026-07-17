import json
from typing import AsyncIterator

import httpx

from llm_router.base import (
    EmbeddingResponse,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    LLMStreamChunk,
)


class OllamaProvider(LLMProvider):
    name = "ollama"

    DEFAULT_MODELS = [
        "llama3.2",
        "mistral",
        "nomic-embed-text",
    ]

    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=120.0)

    def list_models(self) -> list[str]:
        return self.DEFAULT_MODELS

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        payload: dict = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": False,
            "options": {"temperature": temperature},
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        response = await self.client.post("/api/chat", json=payload)
        response.raise_for_status()
        data = response.json()

        return LLMResponse(
            content=data["message"]["content"],
            model=model,
            provider=self.name,
            prompt_tokens=data.get("prompt_eval_count", 0),
            completion_tokens=data.get("eval_count", 0),
            total_tokens=data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
        )

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        payload: dict = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "stream": True,
            "options": {"temperature": temperature},
        }
        if max_tokens:
            payload["options"]["num_predict"] = max_tokens

        async with self.client.stream("POST", "/api/chat", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                data = json.loads(line)
                content = data.get("message", {}).get("content", "")
                if content:
                    yield LLMStreamChunk(content=content)
                if data.get("done"):
                    break

        yield LLMStreamChunk(content="", done=True)

    async def embed(self, texts: list[str], model: str) -> EmbeddingResponse:
        embeddings = []
        for text in texts:
            response = await self.client.post(
                "/api/embeddings", json={"model": model, "prompt": text}
            )
            response.raise_for_status()
            embeddings.append(response.json()["embedding"])

        return EmbeddingResponse(
            embeddings=embeddings,
            model=model,
            provider=self.name,
        )
