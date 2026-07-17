# Calipso

Корпоративная AI-платформа для индивидуальной и совместной работы: мультимодельный чат, RAG на корпоративных документах, собственные навыки и on-prem развёртывание.

## Возможности

- **Multi-LLM** — OpenAI, Anthropic, Ollama (локально) через единый роутер
- **Собственное хранилище** — MinIO (S3-compatible) с автоматической индексацией
- **Google Drive** — OAuth-подключение, синхронизация и импорт файлов
- **RAG** — парсинг, чанкинг, embeddings, vector search (pgvector)
- **Skills** — пользовательские навыки в YAML (триггеры, tools, prompts)
- **Workspaces** — командные пространства с RBAC
- **On-prem** — полный стек в Docker Compose

## Быстрый старт

### 1. Настройка окружения

```bash
cp .env.example .env
# Заполните OPENAI_API_KEY, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
```

### 2. Запуск (Docker)

```bash
docker compose up -d
```

Сервисы:
| Сервис | URL |
|--------|-----|
| Web UI | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |
| MinIO Console | http://localhost:9001 |

### 3. Локальная разработка (без Docker)

**Backend:**

```bash
cd apps/api
pip install -e . -e ../../packages/llm_router -e ../../packages/storage \
  -e ../../packages/rag_engine -e ../../packages/connectors -e ../../packages/skills
alembic upgrade head
uvicorn app.main:app --reload
```

**Worker:**

```bash
celery -A app.worker.celery_app worker --loglevel=info
```

**Frontend:**

```bash
cd apps/web
npm install
npm run dev
```

## Структура проекта

```
calipso/
├── apps/
│   ├── api/          # FastAPI backend
│   └── web/          # Next.js frontend
├── packages/
│   ├── llm_router/   # Multi-LLM adapters
│   ├── storage/      # MinIO/S3 abstraction
│   ├── rag_engine/   # Parse, chunk, embed, retrieve
│   ├── connectors/   # Google Drive, ...
│   └── skills/       # Skills parser & runtime
├── docker/
├── docker-compose.yml
└── docs/
```

## Google Drive

1. Создайте проект в [Google Cloud Console](https://console.cloud.google.com/)
2. Включите Google Drive API
3. Создайте OAuth 2.0 credentials (Web application)
4. Redirect URI: `http://localhost:8000/api/v1/connectors/google-drive/callback`
5. Укажите `GOOGLE_CLIENT_ID` и `GOOGLE_CLIENT_SECRET` в `.env`

## API

Основные эндпоинты:

- `POST /api/v1/auth/register` — регистрация
- `POST /api/v1/auth/login` — авторизация
- `POST /api/v1/documents/upload` — загрузка + автоиндексация
- `POST /api/v1/chats/{id}/messages` — чат с RAG
- `GET /api/v1/connectors/google-drive/auth` — OAuth Google Drive
- `POST /api/v1/skills` — создание навыка

Полная документация: http://localhost:8000/docs

## Лицензия

Proprietary
