from jinja2 import Template

from skills.models import Skill


class SkillRuntime:
    """Executes skills by rendering prompts and determining required tools."""

    def __init__(self, skill: Skill):
        self.skill = skill

    def render_prompt(self, context: dict | None = None) -> str:
        ctx = {**self.skill.variables, **(context or {})}
        template = Template(self.skill.prompt)
        return template.render(**ctx)

    def get_system_message(self, context: dict | None = None) -> str:
        return self.render_prompt(context)

    def requires_rag(self) -> bool:
        from skills.models import SkillTool

        return SkillTool.RAG_SEARCH in self.skill.tools

    def get_required_tools(self) -> list[str]:
        return [t.value for t in self.skill.tools]
