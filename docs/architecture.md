# Calipso — Architecture

## Overview

Calipso is an on-prem corporate AI platform combining multi-LLM chat, RAG over document storage, custom skills, and external storage connectors.

```mermaid
flowchart TB
    subgraph Client
        Web[Next.js Web UI]
    end

    subgraph API["FastAPI (apps/api)"]
        Auth[Auth / JWT]
        Chat[Chat + RAG]
        Docs[Documents]
        Skills[Skills CRUD]
        Conn[Connectors]
        LLM[LLM Router API]
    end

    subgraph Workers
        Celery[Celery Worker]
        IndexTask[index_document]
        SyncTask[sync_google_drive]
    end

    subgraph Packages
        LLMR[llm_router]
        RAG[rag_engine]
        STOR[storage]
        CONN[connectors]
        SKL[skills]
    end

    subgraph Infrastructure
        PG[(PostgreSQL + pgvector)]
        Redis[(Redis)]
        MinIO[(MinIO S3)]
    end

    Web --> API
    API --> Packages
    Celery --> Packages
    API --> PG
    API --> Redis
    API --> MinIO
    Celery --> PG
    Celery --> MinIO
    Conn --> GoogleDrive[Google Drive API]
```

## Data Flow: Document Upload → RAG

1. User uploads file via `POST /documents/upload`
2. File stored in MinIO (`storage_key = {workspace_id}/{uuid}/{filename}`)
3. Document record created with `index_status=pending`
4. Celery task `index_document` dispatched
5. Worker downloads file, parses (PDF/DOCX/TXT), chunks text
6. Embeddings generated via LLM Router (OpenAI/Ollama)
7. Chunks + vectors saved to `document_chunks` (pgvector)
8. Document status updated to `indexed`

## Data Flow: Chat with RAG

1. User sends message to chat
2. Query embedded via LLM Router
3. Vector similarity search in `document_chunks` (filtered by workspace_id)
4. Top-K chunks passed to Retriever for context assembly
5. LLM generates response with citations
6. Message saved with metadata (citations, tokens)

## Skills System

Skills are YAML definitions:

```yaml
name: Document Summary
triggers: ["/summarize"]
tools: [rag_search]
scope: system
prompt: |
  Analyze documents and produce structured summary...
```

**Scopes:** system → company → team → personal

**Runtime:** SkillParser loads YAML → SkillRuntime renders Jinja2 prompt → Chat applies skill system message and enables RAG if `rag_search` tool is listed.

## Google Drive Connector

1. OAuth flow: `/connectors/google-drive/auth` → Google consent → callback
2. Tokens stored encrypted in `connectors.credentials` (JSONB)
3. `sync_google_drive` task polls Drive Changes API
4. New/changed files downloaded, stored in MinIO, indexed
5. Manual import via `/connectors/google-drive/import/{file_id}`

Google Docs/Sheets/Slides exported to DOCX/XLSX/PPTX before indexing.

## Security Model

- JWT auth (access + refresh tokens)
- Workspace-level RBAC via `workspace_members.role`
- Document/chunk retrieval filtered by `workspace_id`
- On-prem: all data stays within Docker network
- Connector credentials stored in DB (encrypt at rest in production)

## Deployment (On-Prem)

```yaml
services:
  postgres:   # pgvector for embeddings
  redis:      # Celery broker + cache
  minio:      # Object storage
  api:        # FastAPI
  worker:     # Celery indexing/sync
  web:        # Next.js
```

Optional external:
- **Ollama** on host (`host.docker.internal:11434`) for local LLMs
- **Keycloak** for enterprise SSO (future)

## Package Responsibilities

| Package | Role |
|---------|------|
| `llm_router` | Provider adapters (OpenAI, Anthropic, Ollama), chat + embed |
| `storage` | MinIO backend, upload/download/presign |
| `rag_engine` | Parse, chunk, index orchestration, retrieval helpers |
| `connectors` | Google Drive OAuth, list, download, sync |
| `skills` | YAML parse/serialize, trigger matching, prompt rendering |

## Database Schema

Core entities:
- `users`, `workspaces`, `workspace_members`
- `documents`, `document_chunks` (with `vector(1536)`)
- `chats`, `chat_messages`
- `skills`, `connectors`

## Future Extensions

- SharePoint / OneDrive connectors
- Hybrid search (BM25 + vector)
- Keycloak/SAML SSO
- Audit log
- Fine-grained ACL per document
- Skill marketplace
