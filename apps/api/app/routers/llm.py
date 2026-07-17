from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.models import User
from app.schemas import LLMProvidersResponse
from app.services.rag import get_llm_router

router = APIRouter(prefix="/llm", tags=["llm"])


@router.get("/providers", response_model=LLMProvidersResponse)
async def list_providers(current_user: User = Depends(get_current_user)):
    router = get_llm_router()
    return LLMProvidersResponse(providers=router.list_all_models())
