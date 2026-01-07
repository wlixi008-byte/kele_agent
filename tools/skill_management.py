"""
技能管理工具
提供技能的创建、更新和删除功能
"""

import os
from pathlib import Path
from typing import Optional

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import BaseTool, ToolResult
from utils.logger import logger


class CreateSkillTool(BaseTool):
    """创建新技能工具"""

    def __init__(self, skills_dir: str = "skills/user"):
        super().__init__()
        self._name = "CreateSkill"
        self._description = "创建一个新的自定义技能。技能以 Markdown 文件格式存储。"
        self._parameters = {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "技能名称（用于 /name 调用）",
                },
                "description": {
                    "type": "string",
                    "description": "技能描述（说明何时使用此技能）",
                },
                "prompt": {"type": "string", "description": "技能的执行提示词"},
                "tools": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "技能可使用的工具列表（可选）",
                },
            },
            "required": ["name", "description", "prompt"],
        }
        self.skills_dir = skills_dir

    async def execute(
        self,
        name: str,
        description: str,
        prompt: str,
        tools: Optional[list] = None,
        **kwargs,
    ) -> ToolResult:
        try:
            # 确保目录存在
            skills_path = Path(self.skills_dir)
            skills_path.mkdir(parents=True, exist_ok=True)

            # 生成技能文件内容
            tools_str = (
                "\n".join([f"  - {t}" for t in (tools or [])])
                if tools
                else "  - Bash\n  - Read"
            )

            content = f"""---
name: {name}
description: |
  {description}
location: user
tools:
{tools_str}
author: User
version: 1.0.0
---

{prompt}
"""

            # 写入文件
            file_path = skills_path / f"{name}.md"
            file_path.write_text(content, encoding="utf-8")

            logger.info(f"Created skill: {name}")

            return ToolResult(
                success=True,
                output=f"技能 '{name}' 已创建: {file_path}",
                metadata={"name": name, "path": str(file_path)},
            )

        except Exception as e:
            logger.error(f"Failed to create skill: {e}")
            return ToolResult(success=False, output="", error=str(e))


class ListSkillsTool(BaseTool):
    """列出可用技能工具"""

    def __init__(self, skills_dirs: list = None):
        super().__init__()
        self._name = "ListSkills"
        self._description = "列出所有可用的技能。"
        self._parameters = {"type": "object", "properties": {}, "required": []}
        self.skills_dirs = skills_dirs or ["skills/builtin", "skills/user"]

    async def execute(self, **kwargs) -> ToolResult:
        try:
            skills = []

            for skills_dir in self.skills_dirs:
                path = Path(skills_dir)
                if not path.exists():
                    continue

                for file_path in path.glob("**/*.md"):
                    skill_name = file_path.stem
                    location = "builtin" if "builtin" in str(file_path) else "user"
                    skills.append(f"/{skill_name} ({location})")

                for file_path in path.glob("**/*.yaml"):
                    skill_name = file_path.stem
                    location = "builtin" if "builtin" in str(file_path) else "user"
                    skills.append(f"/{skill_name} ({location})")

            if not skills:
                return ToolResult(
                    success=True, output="暂无可用技能", metadata={"count": 0}
                )

            return ToolResult(
                success=True,
                output="可用技能:\n" + "\n".join(sorted(skills)),
                metadata={"count": len(skills)},
            )

        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
