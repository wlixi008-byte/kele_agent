"""
工具注册表
管理所有可用的工具
"""

from typing import Dict, List, Optional, Type

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import BaseTool, ToolResult
from llm.base import ToolDefinition
from utils.logger import logger


class ToolRegistry:
    """
    工具注册表
    用于注册、检索和管理工具
    """

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        """
        注册一个工具

        Args:
            tool: 工具实例
        """
        if tool.name in self._tools:
            logger.warning(f"Tool '{tool.name}' already exists, overwriting")

        self._tools[tool.name] = tool
        logger.debug(f"Registered tool: {tool.name}")

    def register_class(self, tool_class: Type[BaseTool]):
        """
        注册一个工具类（自动实例化）

        Args:
            tool_class: 工具类
        """
        tool = tool_class()
        self.register(tool)

    def unregister(self, name: str) -> bool:
        """
        注销一个工具

        Args:
            name: 工具名称

        Returns:
            bool: 是否成功注销
        """
        if name in self._tools:
            del self._tools[name]
            logger.debug(f"Unregistered tool: {name}")
            return True
        return False

    def get(self, name: str) -> Optional[BaseTool]:
        """
        根据名称获取工具

        Args:
            name: 工具名称

        Returns:
            BaseTool 或 None
        """
        return self._tools.get(name)

    def list_all(self) -> List[BaseTool]:
        """
        列出所有已注册的工具

        Returns:
            工具列表
        """
        return list(self._tools.values())

    def list_names(self) -> List[str]:
        """
        列出所有工具名称

        Returns:
            工具名称列表
        """
        return list(self._tools.keys())

    def get_definitions(self) -> List[ToolDefinition]:
        """
        获取所有工具的定义

        Returns:
            ToolDefinition 列表
        """
        return [tool.to_definition() for tool in self._tools.values()]

    async def execute(self, name: str, **kwargs) -> ToolResult:
        """
        执行指定的工具

        Args:
            name: 工具名称
            **kwargs: 工具参数

        Returns:
            ToolResult: 执行结果
        """
        tool = self.get(name)

        if not tool:
            return ToolResult(
                success=False, output="", error=f"Tool '{name}' not found"
            )

        if not tool.validate_parameters(**kwargs):
            return ToolResult(
                success=False, output="", error=f"Invalid parameters for tool '{name}'"
            )

        try:
            logger.info(f"Executing tool: {name}")
            result = await tool.execute(**kwargs)
            return result
        except Exception as e:
            logger.error(f"Tool execution failed: {name} - {e}")
            return ToolResult(success=False, output="", error=str(e))

    def get_tool_descriptions(self) -> str:
        """
        获取所有工具的描述摘要
        用于在系统提示词中展示可用工具

        Returns:
            工具描述字符串
        """
        lines = ["<available_tools>"]

        for tool in self._tools.values():
            lines.append(
                f"""<tool>
<name>{tool.name}</name>
<description>{tool.description}</description>
</tool>"""
            )

        lines.append("</available_tools>")

        return "\n".join(lines)

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools
