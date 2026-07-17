import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from llm_router import LLMMessage, LLMRole
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Chat, ChatMessage, SkillRecord, User, WorkspaceMember
from app.schemas import ChatCreate, ChatMessageCreate, ChatMessageResponse, ChatResponse
from app.services.rag import embed_query, get_llm_router, search_chunks
from rag_engine import Retriever
from skills import SkillParser, SkillRuntime

router = APIRouter(prefix="/chats", tags=["chats"])


async def _check_workspace_access(db: AsyncSession, user_id, workspace_id) -> None:
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.user_id == user_id,
            WorkspaceMember.workspace_id == workspace_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


@router.post("", response_model=ChatResponse, status_code=201)
async def create_chat(
    data: ChatCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_workspace_access(db, current_user.id, data.workspace_id)

    chat = Chat(
        workspace_id=data.workspace_id,
        owner_id=current_user.id,
        title=data.title,
        skill_id=data.skill_id,
        llm_provider=data.llm_provider or settings.default_llm_provider,
        llm_model=data.llm_model or settings.default_llm_model,
        use_rag=data.use_rag,
    )
    db.add(chat)
    await db.flush()
    return chat


@router.get("", response_model=list[ChatResponse])
async def list_chats(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_workspace_access(db, current_user.id, workspace_id)

    result = await db.execute(
        select(Chat)
        .where(Chat.workspace_id == workspace_id, Chat.owner_id == current_user.id)
        .order_by(Chat.updated_at.desc())
    )
    return result.scalars().all()


@router.get("/{chat_id}", response_model=ChatResponse)
async def get_chat(
    chat_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Chat)
        .options(selectinload(Chat.messages))
        .where(Chat.id == chat_id, Chat.owner_id == current_user.id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.post("/{chat_id}/messages", response_model=ChatMessageResponse)
async def send_message(
    chat_id: uuid.UUID,
    data: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Chat)
        .options(selectinload(Chat.messages))
        .where(Chat.id == chat_id, Chat.owner_id == current_user.id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    user_msg = ChatMessage(chat_id=chat.id, role="user", content=data.content)
    db.add(user_msg)
    await db.flush()

    system_prompt = None
    use_rag = chat.use_rag

    if chat.skill_id:
        skill_result = await db.execute(select(SkillRecord).where(SkillRecord.id == chat.skill_id))
        skill_record = skill_result.scalar_one_or_none()
        if skill_record:
            skill = SkillParser.parse_yaml(skill_record.definition)
            runtime = SkillRuntime(skill)
            system_prompt = runtime.get_system_message()
            if runtime.requires_rag():
                use_rag = True

    llm_messages: list[LLMMessage] = []
    if system_prompt:
        llm_messages.append(LLMMessage(role=LLMRole.SYSTEM, content=system_prompt))

    citations = []
    if use_rag:
        query_embedding = await embed_query(data.content)
        chunks = await search_chunks(db, query_embedding, chat.workspace_id)
        retriever = Retriever(top_k=settings.rag_top_k)
        rag_msgs = retriever.build_rag_messages(data.content, chunks, system_prompt)
        for msg in rag_msgs:
            llm_messages.append(LLMMessage(role=LLMRole(msg["role"]), content=msg["content"]))
        citations = [
            {"chunk_id": c.chunk_id, "document_id": c.document_id, "score": c.score}
            for c in chunks
        ]
    else:
        for msg in chat.messages:
            llm_messages.append(LLMMessage(role=LLMRole(msg.role), content=msg.content))
        llm_messages.append(LLMMessage(role=LLMRole.USER, content=data.content))

    router = get_llm_router()
    response = await router.chat(llm_messages, chat.llm_provider, chat.llm_model)

    assistant_msg = ChatMessage(
        chat_id=chat.id,
        role="assistant",
        content=response.content,
        metadata_={"citations": citations, "model": response.model, "tokens": response.total_tokens},
    )
    db.add(assistant_msg)
    await db.flush()
    return assistant_msg


@router.post("/{chat_id}/messages/stream")
async def send_message_stream(
    chat_id: uuid.UUID,
    data: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Chat)
        .options(selectinload(Chat.messages))
        .where(Chat.id == chat_id, Chat.owner_id == current_user.id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    user_msg = ChatMessage(chat_id=chat.id, role="user", content=data.content)
    db.add(user_msg)
    await db.flush()

    llm_messages: list[LLMMessage] = []
    if chat.use_rag:
        query_embedding = await embed_query(data.content)
        chunks = await search_chunks(db, query_embedding, chat.workspace_id)
        retriever = Retriever(top_k=settings.rag_top_k)
        rag_msgs = retriever.build_rag_messages(data.content, chunks)
        for msg in rag_msgs:
            llm_messages.append(LLMMessage(role=LLMRole(msg["role"]), content=msg["content"]))
    else:
        for msg in chat.messages:
            llm_messages.append(LLMMessage(role=LLMRole(msg.role), content=msg.content))
        llm_messages.append(LLMMessage(role=LLMRole.USER, content=data.content))

    llm_router = get_llm_router()

    async def event_generator():
        full_content = ""
        async for chunk in llm_router.chat_stream(llm_messages, chat.llm_provider, chat.llm_model):
            if chunk.content:
                full_content += chunk.content
                yield {"event": "message", "data": json.dumps({"content": chunk.content})}
            if chunk.done:
                assistant_msg = ChatMessage(
                    chat_id=chat.id, role="assistant", content=full_content
                )
                db.add(assistant_msg)
                await db.flush()
                yield {"event": "done", "data": json.dumps({"message_id": str(assistant_msg.id)})}

    return EventSourceResponse(event_generator())
