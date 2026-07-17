import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models import SkillRecord, User, WorkspaceMember
from app.schemas import SkillCreate, SkillResponse
from skills import SkillParser

router = APIRouter(prefix="/skills", tags=["skills"])


@router.post("", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
async def create_skill(
    data: SkillCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        parsed = SkillParser.parse_yaml(data.definition)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid skill definition: {e}")

    if data.workspace_id:
        result = await db.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == current_user.id,
                WorkspaceMember.workspace_id == data.workspace_id,
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Access denied")

    skill = SkillRecord(
        name=data.name or parsed.name,
        description=data.description or parsed.description,
        definition=data.definition,
        scope=data.scope,
        workspace_id=data.workspace_id,
        owner_id=current_user.id,
    )
    db.add(skill)
    await db.flush()
    return skill


@router.get("", response_model=list[SkillResponse])
async def list_skills(
    workspace_id: uuid.UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(SkillRecord).where(SkillRecord.is_active.is_(True))

    if workspace_id:
        query = query.where(
            (SkillRecord.workspace_id == workspace_id) | (SkillRecord.scope == "system")
        )
    else:
        query = query.where(
            (SkillRecord.owner_id == current_user.id) | (SkillRecord.scope == "system")
        )

    result = await db.execute(query.order_by(SkillRecord.created_at.desc()))
    return result.scalars().all()


@router.get("/{skill_id}", response_model=SkillResponse)
async def get_skill(
    skill_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SkillRecord).where(SkillRecord.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill


@router.put("/{skill_id}", response_model=SkillResponse)
async def update_skill(
    skill_id: uuid.UUID,
    data: SkillCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SkillRecord).where(SkillRecord.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    if skill.owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        SkillParser.parse_yaml(data.definition)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid skill definition: {e}")

    skill.name = data.name
    skill.description = data.description
    skill.definition = data.definition
    skill.scope = data.scope
    skill.version += 1
    await db.flush()
    return skill


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill(
    skill_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(SkillRecord).where(SkillRecord.id == skill_id))
    skill = result.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    if skill.owner_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Access denied")

    skill.is_active = False
