from typing import AsyncIterator

from anthropic import AsyncAnthropic

from llm_router.base import (
    EmbeddingResponse,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    LLMStreamChunk,
    LLMRole,
)


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    DEFAULT_MODELS = [
        "claude-sonnet-4-20250514",
        "claude-3-5-haiku-20241022",
    ]

    def __init__(self, api_key: str):
        self.client = AsyncAnthropic(api_key=api_key)

    def list_models(self) -> list[str]:
        return self.DEFAULT_MODELS

    def _split_messages(
        self, messages: list[LLMMessage]
    ) -> tuple[str | None, list[dict]]:
        system = None
        chat_messages = []
        for m in messages:
            if m.role == LLMRole.SYSTEM:
                system = m.content
            else:
                chat_messages.append({"role": m.role.value, "content": m.content})
        return system, chat_messages

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        system, chat_messages = self._split_messages(messages)
        kwargs: dict = {
            "model": model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 4096,
        }
        if system:
            kwargs["system"] = system

        response = await self.client.messages.create(**kwargs)
        content = "".join(
            block.text for block in response.content if hasattr(block, "text")
        )

        return LLMResponse(
            content=content,
            model=response.model,
            provider=self.name,
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
        )

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        system, chat_messages = self._split_messages(messages)
        kwargs: dict = {
            "model": model,
            "messages": chat_messages,
            "temperature": temperature,
            "max_tokens": max_tokens or 4096,
        }
        if system:
            kwargs["system"] = system

        async with self.client.messages.stream(**kwargs) as stream:
            async for text in stream.text_stream:
                yield LLMStreamChunk(content=text)

        yield LLMStreamChunk(content="", done=True)

    async def embed(self, texts: list[str], model: str) -> EmbeddingResponse:
        raise NotImplementedError("Anthropic does not provide embeddings; use OpenAI or Ollama")
