from enum import Enum
from typing import AsyncIterator

from pydantic import BaseModel, Field


class LLMRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class LLMMessage(BaseModel):
    role: LLMRole
    content: str


class LLMResponse(BaseModel):
    content: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMStreamChunk(BaseModel):
    content: str
    done: bool = False


class EmbeddingResponse(BaseModel):
    embeddings: list[list[float]]
    model: str
    provider: str
    total_tokens: int = 0


class LLMProvider:
    """Base class for LLM provider adapters."""

    name: str = "base"

    async def chat(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        raise NotImplementedError

    async def chat_stream(
        self,
        messages: list[LLMMessage],
        model: str,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        raise NotImplementedError
        yield  # pragma: no cover

    async def embed(self, texts: list[str], model: str) -> EmbeddingResponse:
        raise NotImplementedError

    def list_models(self) -> list[str]:
        return []
