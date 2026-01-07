"""
技能注册表
管理所有已加载的技能
"""

from typing import Dict, List, Optional

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.base import Skill, SkillLocation
from skills.loader import SkillLoader
from utils.logger import logger


class SkillRegistry:
    """
    技能注册表
    提供技能的注册、检索和管理功能
    """

    def __init__(self):
        self._skills: Dict[str, Skill] = {}
        self._loader = SkillLoader()

    def load_skills(self):
        """加载所有技能到注册表"""
        skills = self._loader.load_all()

        for skill in skills:
            self.register(skill)

        logger.info(f"Loaded {len(self._skills)} skills")

    def register(self, skill: Skill):
        """注册一个技能"""
        if skill.name in self._skills:
            logger.warning(f"Skill '{skill.name}' already exists, overwriting")

        self._skills[skill.name] = skill

    def get(self, name: str) -> Optional[Skill]:
        """根据名称获取技能"""
        return self._skills.get(name)

    def list_all(self) -> List[Skill]:
        """列出所有技能"""
        return list(self._skills.values())

    def list_by_location(self, location: SkillLocation) -> List[Skill]:
        """按位置筛选技能"""
        return [s for s in self._skills.values() if s.location == location]

    def search(self, query: str) -> List[Skill]:
        """搜索技能"""
        query = query.lower()
        results = []

        for skill in self._skills.values():
            if query in skill.name.lower() or query in skill.description.lower():
                results.append(skill)

        return results

    def get_skill_descriptions(self) -> str:
        """
        获取所有技能的描述摘要
        用于在系统提示词中展示可用技能
        """
        lines = ["<available_skills>"]

        for skill in self._skills.values():
            lines.append(
                f"""<skill>
<name>{skill.name}</name>
<description>{skill.description} ({skill.location.value})</description>
</skill>"""
            )

        lines.append("</available_skills>")

        return "\n".join(lines)

    def __len__(self) -> int:
        return len(self._skills)

    def __contains__(self, name: str) -> bool:
        return name in self._skills
