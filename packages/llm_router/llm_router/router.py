from typing import AsyncIterator

from llm_router.base import (
    EmbeddingResponse,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    LLMStreamChunk,
)
from llm_router.providers.anthropic import AnthropicProvider
from llm_router.providers.deepseek import DeepSeekProvider
from llm_router.providers.ollama import OllamaProvider
from llm_router.providers.openai import OpenAIProvider


class LLMRouter:
    """Routes requests to configured LLM providers."""

    def __init__(
        self,
        openai_api_key: str | None = None,
        anthropic_api_key: str | None = None,
        deepseek_api_key: str | None = None,
        deepseek_base_url: str = "https://api.deepseek.com",
        ollama_base_url: str = "http://localhost:11434",
    ):
        self._providers: dict[str, LLMProvider] = {}

        if openai_api_key:
            self._providers["openai"] = OpenAIProvider(api_key=openai_api_key)
        if anthropic_api_key:
            self._providers["anthropic"] = AnthropicProvider(api_key=anthropic_api_key)
        if deepseek_api_key:
            self._providers["deepseek"] = DeepSeekProvider(
                api_key=deepseek_api_key, base_url=deepseek_base_url
            )

        self._providers["ollama"] = OllamaProvider(base_url=ollama_base_url)

    def get_provider(self, provider: str) -> LLMProvider:
        if provider not in self._providers:
            raise ValueError(f"Provider '{provider}' is not configured")
        return self._providers[provider]

    def list_providers(self) -> list[str]:
        return list(self._providers.keys())

    def list_all_models(self) -> dict[str, list[str]]:
        return {name: p.list_models() for name, p in self._providers.items()}

    async def chat(
        self,
        messages: list[LLMMessage],
        provider: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        return await self.get_provider(provider).chat(
            messages, model, temperature, max_tokens
        )

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        provider: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        async for chunk in self.get_provider(provider).chat_stream(
            messages, model, temperature, max_tokens
        ):
            yield chunk

    async def embed(
        self, texts: list[str], provider: str, model: str
    ) -> EmbeddingResponse:
        return await self.get_provider(provider).embed(texts, model)
