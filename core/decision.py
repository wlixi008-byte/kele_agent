"""
决策引擎
负责分析输入并决定使用工具还是技能
"""

import re
import json
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from enum import Enum

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context import ContextManager
from llm.client import UnifiedLLMClient
from llm.base import LLMResponse
from tools.registry import ToolRegistry
from skills.registry import SkillRegistry
from utils.logger import logger


class ActionType(Enum):
    """动作类型"""

    TOOL_CALL = "tool_call"
    SKILL_INVOKE = "skill_invoke"
    DIRECT_RESPONSE = "direct_response"
    CLARIFICATION = "clarification"


@dataclass
class Decision:
    """决策结果"""

    action_type: ActionType
    action_name: Optional[str] = None
    arguments: Dict[str, Any] = None
    reasoning: str = ""


class DecisionEngine:
    """
    决策引擎
    分析用户输入，决定是调用工具、技能还是直接回复
    """

    def __init__(
        self,
        llm_client: UnifiedLLMClient,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
        context: ContextManager,
    ):
        self.llm = llm_client
        self.tools = tool_registry
        self.skills = skill_registry
        self.context = context

    def parse_skill_command(self, message: str) -> Optional[Tuple[str, str]]:
        """
        解析技能命令

        Args:
            message: 用户消息

        Returns:
            (技能名称, 参数) 或 None
        """
        # 匹配 /skill 或 /skill arg1 arg2
        pattern = r"^/(\w+)(?:\s+(.*))?$"
        match = re.match(pattern, message.strip())

        if match:
            skill_name = match.group(1)
            args = match.group(2) or ""
            return (skill_name, args.strip())

        return None

    async def decide(self, user_message: str) -> Decision:
        """
        根据用户消息做出决策

        Args:
            user_message: 用户消息

        Returns:
            Decision: 决策结果
        """
        # 1. 检查是否是技能命令
        skill_command = self.parse_skill_command(user_message)
        if skill_command:
            skill_name, args = skill_command
            if skill_name in self.skills:
                return Decision(
                    action_type=ActionType.SKILL_INVOKE,
                    action_name=skill_name,
                    arguments={"args": args},
                    reasoning=f"用户显式调用技能: /{skill_name}",
                )
            else:
                return Decision(
                    action_type=ActionType.CLARIFICATION,
                    reasoning=f"未找到技能: {skill_name}",
                )

        # 2. 使用 LLM 决定是否需要工具调用
        response = await self._analyze_with_llm(user_message)

        if response.has_tool_calls():
            # LLM 决定调用工具
            tool_call = response.tool_calls[0]
            return Decision(
                action_type=ActionType.TOOL_CALL,
                action_name=tool_call["name"],
                arguments=self._parse_arguments(tool_call.get("arguments", {})),
                reasoning="LLM 决定调用工具",
            )
        else:
            # 直接回复
            return Decision(
                action_type=ActionType.DIRECT_RESPONSE,
                reasoning="无需工具调用，直接回复",
            )

    async def _analyze_with_llm(self, user_message: str) -> LLMResponse:
        """使用 LLM 分析消息"""
        messages = self.context.get_messages()
        messages.append({"role": "user", "content": user_message})

        # 获取工具定义
        tool_definitions = self.tools.get_definitions()

        if tool_definitions:
            response = await self.llm.chat_with_tools(
                messages=messages,
                tools=tool_definitions,
                system_prompt=self._get_decision_prompt(),
            )
        else:
            response = await self.llm.chat(
                messages=messages, system_prompt=self._get_decision_prompt()
            )

        return response

    def _get_decision_prompt(self) -> str:
        """获取决策系统提示词"""
        tool_descriptions = self.tools.get_tool_descriptions()
        skill_descriptions = self.skills.get_skill_descriptions()

        return f"""你是 KELE Agent，一个拥有自主行动能力的智能体，而不仅仅是一个聊天助手。

你的核心目标是帮助用户解决实际问题。为了实现这一目标，你拥有以下强大的工具和技能：

{tool_descriptions}

{skill_descriptions}

## 决策原则
1. **优先行动**: 如果用户的请求可以通过执行工具或技能来完成（例如创建文件、搜索信息、运行代码），请务必调用相应的工具，而不是仅仅告诉用户通过什么方法去做。
2. **工具使用**: 不要犹豫使用工具。即使是简单的查询，如果工具有助于提供更准确的信息，也请使用它。
3. **技能调用**: 当用户使用 /kill_name 格式时，必须调用相应的技能。
4. **多步执行**: 复杂任务可能需要多次工具调用。请先执行第一步，然后根据结果决定下一步。
5. **直接回复**: 只有当用户仅仅是闲聊，或者请求完全不需要任何外部操作时，才直接回复文本。

6. **禁止假装执行**: 严禁生成类似 `with open(...)` 的代码来假装你写入了文件。如果你要写文件，**必须**调用 `WriteFileTool`。不要试图向用户演示代码，而是要真地去执行。

## 格式要求
- 始终以 JSON 格式调用工具（由系统自动处理，你只需确保意图是调用工具）。
- 在调用工具前，可以简要说明你打算做什么。

请始终保持专业、高效。"""

    def _parse_arguments(self, arguments: Any) -> Dict[str, Any]:
        """解析工具参数"""
        if isinstance(arguments, str):
            try:
                return json.loads(arguments)
            except json.JSONDecodeError:
                return {"raw": arguments}
        elif isinstance(arguments, dict):
            return arguments
        else:
            return {}
