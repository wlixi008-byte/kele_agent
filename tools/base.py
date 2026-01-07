"""
工具基类
定义所有工具必须实现的接口
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from dataclasses import dataclass, field

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm.base import ToolDefinition


@dataclass
class ToolResult:
    """工具执行结果"""

    success: bool
    output: str
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseTool(ABC):
    """
    工具基类
    所有工具必须继承此类并实现抽象方法
    """

    def __init__(self):
        self._name: str = ""
        self._description: str = ""
        self._parameters: Dict[str, Any] = {}

    @property
    def name(self) -> str:
        """工具名称"""
        return self._name

    @property
    def description(self) -> str:
        """工具描述"""
        return self._description

    @property
    def parameters(self) -> Dict[str, Any]:
        """工具参数（JSON Schema格式）"""
        return self._parameters

    def to_definition(self) -> ToolDefinition:
        """转换为 ToolDefinition 格式"""
        return ToolDefinition(
            name=self.name, description=self.description, parameters=self.parameters
        )

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """
        执行工具

        Args:
            **kwargs: 工具参数

        Returns:
            ToolResult: 执行结果
        """
        pass

    def validate_parameters(self, **kwargs) -> bool:
        """
        验证参数是否符合要求

        Args:
            **kwargs: 工具参数

        Returns:
            bool: 参数是否有效
        """
        required = self.parameters.get("required", [])
        for param in required:
            if param not in kwargs:
                return False
        return True


class ToolError(Exception):
    """工具执行错误"""

    pass
