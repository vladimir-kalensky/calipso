from enum import Enum

from pydantic import BaseModel, Field


class SkillScope(str, Enum):
    SYSTEM = "system"
    COMPANY = "company"
    TEAM = "team"
    PERSONAL = "personal"


class SkillTool(str, Enum):
    RAG_SEARCH = "rag_search"
    WEB_SEARCH = "web_search"
    CODE_EXEC = "code_exec"
    FILE_EXPORT = "file_export"
    API_CALL = "api_call"


class Skill(BaseModel):
    id: str | None = None
    name: str
    description: str = ""
    triggers: list[str] = Field(default_factory=list)
    tools: list[SkillTool] = Field(default_factory=list)
    prompt: str
    scope: SkillScope = SkillScope.PERSONAL
    permissions: list[str] = Field(default_factory=list)
    variables: dict[str, str] = Field(default_factory=dict)
    version: int = 1
    is_active: bool = True
