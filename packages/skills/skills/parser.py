import yaml

from skills.models import Skill, SkillScope, SkillTool


class SkillParser:
    """Parse skill definitions from YAML/Markdown files."""

    @staticmethod
    def parse_yaml(content: str) -> Skill:
        data = yaml.safe_load(content)
        if not isinstance(data, dict):
            raise ValueError("Skill YAML must be a mapping")

        tools = [SkillTool(t) for t in data.get("tools", [])]
        scope = SkillScope(data.get("scope", "personal"))

        return Skill(
            name=data["name"],
            description=data.get("description", ""),
            triggers=data.get("triggers", []),
            tools=tools,
            prompt=data["prompt"],
            scope=scope,
            permissions=data.get("permissions", []),
            variables=data.get("variables", {}),
            version=data.get("version", 1),
            is_active=data.get("is_active", True),
        )

    @staticmethod
    def to_yaml(skill: Skill) -> str:
        data = {
            "name": skill.name,
            "description": skill.description,
            "triggers": skill.triggers,
            "tools": [t.value for t in skill.tools],
            "prompt": skill.prompt,
            "scope": skill.scope.value,
            "permissions": skill.permissions,
            "variables": skill.variables,
            "version": skill.version,
            "is_active": skill.is_active,
        }
        return yaml.dump(data, allow_unicode=True, default_flow_style=False)

    @staticmethod
    def matches_trigger(skill: Skill, message: str) -> bool:
        msg_lower = message.lower().strip()
        for trigger in skill.triggers:
            if trigger.startswith("/"):
                if msg_lower.startswith(trigger.lower()):
                    return True
            elif trigger.lower() in msg_lower:
                return True
        return False
