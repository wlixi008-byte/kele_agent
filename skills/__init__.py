"""
KELE Agent 技能系统模块
"""

from skills.base import Skill, SkillLocation
from skills.loader import SkillLoader
from skills.registry import SkillRegistry
from skills.executor import SkillExecutor

__all__ = [
    "Skill",
    "SkillLocation",
    "SkillLoader",
    "SkillRegistry",
    "SkillExecutor",
]
