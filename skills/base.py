"""
技能基础模块 (对齐 Claude Code 标准)
定义 Skill 的数据结构和元数据
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class SkillLocation(Enum):
    """技能位置/来源"""

    SYSTEM = "system"  # 系统内置技能
    USER = "user"  # 用户全局技能
    PROJECT = "project"  # 项目级技能


@dataclass
class Skill:
    """
    技能数据类 (Claude Code 标准)

    Attributes:
        name: 技能名称，用于 /<name> 调用
        description: 技能描述，说明何时使用此技能
        location: 技能位置 (system/user/project)
        prompt: 完整的技能提示词
        tools: 技能可使用的工具列表
    """

    name: str
    description: str
    location: SkillLocation = SkillLocation.USER
    prompt: str = ""
    tools: List[str] = field(default_factory=list)

    # 元数据
    version: str = "1.0.0"
    author: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # 可选配置
    model: Optional[str] = None  # 指定使用的模型
    temperature: float = 0.7
    max_tokens: int = 4096

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "name": self.name,
            "description": self.description,
            "location": self.location.value,
            "prompt": self.prompt,
            "tools": self.tools,
            "version": self.version,
            "author": self.author,
            "model": self.model,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Skill":
        """从字典创建技能"""
        location = data.get("location", "user")
        if isinstance(location, str):
            location = SkillLocation(location)

        return cls(
            name=data["name"],
            description=data["description"],
            location=location,
            prompt=data.get("prompt", ""),
            tools=data.get("tools", []),
            version=data.get("version", "1.0.0"),
            author=data.get("author", ""),
            model=data.get("model"),
            temperature=data.get("temperature", 0.7),
            max_tokens=data.get("max_tokens", 4096),
        )
