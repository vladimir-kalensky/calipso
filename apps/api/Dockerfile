FROM python:3.11-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml /app/
COPY packages/ /app/packages/
COPY apps/api/ /app/apps/api/

WORKDIR /app/apps/api

RUN uv pip install --system -e . \
    -e /app/packages/llm_router \
    -e /app/packages/storage \
    -e /app/packages/rag_engine \
    -e /app/packages/connectors \
    -e /app/packages/skills

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
