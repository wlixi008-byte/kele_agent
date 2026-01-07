"""
技能加载器
从文件系统加载技能定义
"""

import os
import yaml
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.base import Skill, SkillLocation
from utils.logger import logger


class SkillLoader:
    """技能加载器"""

    def __init__(self, skills_dirs: List[str] = None):
        """
        初始化加载器

        Args:
            skills_dirs: 技能目录列表
        """
        self.skills_dirs = skills_dirs or [
            "skills",  # Scan all subdirectories in skills
        ]

    def load_all(self) -> List[Skill]:
        """加载所有技能"""
        skills = []

        for skills_dir in self.skills_dirs:
            if not os.path.exists(skills_dir):
                continue

            for file_path in Path(skills_dir).glob("**/*"):
                if file_path.suffix in [".md", ".yaml", ".yml"]:
                    try:
                        skill = self.load_skill(str(file_path))
                        if skill:
                            skills.append(skill)
                            logger.debug(f"Loaded skill: {skill.name}")
                    except Exception as e:
                        logger.error(f"Failed to load skill from {file_path}: {e}")

        return skills

    def load_skill(self, file_path: str) -> Optional[Skill]:
        """
        从文件加载单个技能

        Args:
            file_path: 技能文件路径

        Returns:
            Skill 对象或 None
        """
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        if file_path.endswith(".md"):
            return self._parse_markdown_skill(content, file_path)
        elif file_path.endswith((".yaml", ".yml")):
            return self._parse_yaml_skill(content, file_path)

        return None

    def _parse_markdown_skill(self, content: str, file_path: str) -> Optional[Skill]:
        """解析 Markdown 格式的技能定义"""
        # 提取 YAML front matter
        pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
        match = re.match(pattern, content, re.DOTALL)

        if not match:
            logger.warning(f"No YAML front matter found in {file_path}")
            return None

        front_matter = yaml.safe_load(match.group(1))
        prompt = match.group(2).strip()

        front_matter["prompt"] = prompt

        return Skill.from_dict(front_matter)

    def _parse_yaml_skill(self, content: str, file_path: str) -> Optional[Skill]:
        """解析 YAML 格式的技能定义"""
        data = yaml.safe_load(content)
        return Skill.from_dict(data)
