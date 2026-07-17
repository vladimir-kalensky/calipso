from typing import AsyncIterator

from openai import AsyncOpenAI

from llm_router.base import (
    EmbeddingResponse,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    LLMStreamChunk,
)


class DeepSeekProvider(LLMProvider):
    """DeepSeek API (OpenAI-compatible). https://api.deepseek.com"""

    name = "deepseek"

    DEFAULT_MODELS = [
        "deepseek-chat",
        "deepseek-reasoner",
    ]

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com"):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    def list_models(self) -> list[str]:
        return self.DEFAULT_MODELS

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        kwargs: dict = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "temperature": temperature,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        response = await self.client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        usage = response.usage

        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            provider=self.name,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
        )

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        kwargs: dict = {
            "model": model,
            "messages": [{"role": m.role.value, "content": m.content} for m in messages],
            "temperature": temperature,
            "stream": True,
        }
        if max_tokens:
            kwargs["max_tokens"] = max_tokens

        stream = await self.client.chat.completions.create(**kwargs)
        async for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield LLMStreamChunk(content=delta)

        yield LLMStreamChunk(content="", done=True)

    async def embed(self, texts: list[str], model: str) -> EmbeddingResponse:
        raise NotImplementedError(
            "DeepSeek does not provide embeddings; set DEFAULT_EMBEDDING_PROVIDER to openai or ollama"
        )
