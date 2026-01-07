"""
KELE Agent 主类
实现思考-行动-观察循环
"""

import asyncio
from typing import Optional, Dict, Any, AsyncIterator
from dataclasses import dataclass

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context import ContextManager
from core.decision import DecisionEngine, ActionType
from llm.client import UnifiedLLMClient
from tools.registry import ToolRegistry
from tools.file_tools import ReadFileTool, WriteFileTool, ListDirTool, GrepTool
from tools.shell_tools import BashTool, PythonTool
from tools.browser_tools import WebSearchTool, FetchURLTool
from skills.registry import SkillRegistry
from skills.executor import SkillExecutor
from planner.task_planner import TaskPlanner
from config.settings import settings
from utils.logger import logger


@dataclass
class AgentResponse:
    """Agent 响应"""

    content: str
    tool_used: Optional[str] = None
    skill_used: Optional[str] = None
    thinking: str = ""
    iterations: int = 0


class KELEAgent:
    """
    KELE Agent 主类
    实现完整的思考-行动-观察循环
    """

    def __init__(self, provider: Optional[str] = None, max_iterations: int = 20):
        """
        初始化 Agent

        Args:
            provider: LLM 提供商类型
            max_iterations: 最大迭代次数
        """
        # 初始化 LLM 客户端
        self.llm = UnifiedLLMClient(provider)

        # 初始化组件
        self.context = ContextManager()
        self.tools = ToolRegistry()
        self.skills = SkillRegistry()
        self.planner = TaskPlanner()

        # 初始化决策引擎
        self.decision_engine = DecisionEngine(
            llm_client=self.llm,
            tool_registry=self.tools,
            skill_registry=self.skills,
            context=self.context,
        )

        # 初始化技能执行器
        self.skill_executor = SkillExecutor(
            llm_client=self.llm, tool_registry=self.tools, skill_registry=self.skills
        )

        self.max_iterations = max_iterations

        # 注册默认工具
        self._register_default_tools()

        # 加载技能
        self.skills.load_skills()

        # 设置系统提示词
        self._setup_system_prompt()

        logger.info(
            f"KELE Agent initialized with provider: {self.llm.current_provider}"
        )

    def _register_default_tools(self):
        """注册默认工具"""
        # 文件工具
        self.tools.register(ReadFileTool())
        self.tools.register(WriteFileTool())
        self.tools.register(ListDirTool())
        self.tools.register(GrepTool())

        # Shell 工具
        self.tools.register(BashTool())
        self.tools.register(PythonTool())

        # 浏览器工具
        self.tools.register(WebSearchTool())
        self.tools.register(FetchURLTool())

        logger.info(f"Registered {len(self.tools)} tools")

    def _setup_system_prompt(self):
        """设置系统提示词"""
        prompt = """你是 KELE Agent，一个强大的 AI 助手，能够帮助用户完成各种任务。

## 能力

你拥有以下能力：
1. **文件操作**: 读取、写入、搜索文件和目录
2. **命令执行**: 运行 Shell 命令和 Python 代码
3. **网络访问**: 搜索网页、获取 URL 内容
4. **技能系统**: 通过 /命令 调用预定义的技能

## 工作方式

1. 分析用户请求，理解其意图
2. 如需执行操作，选择合适的工具
3. 观察工具执行结果
4. 根据结果决定下一步行动或回复用户

## 注意事项

- 始终保持专业、友好的态度
- 在执行可能有风险的操作前，先确认用户意图
- 清晰地说明你正在做什么以及为什么
- 如果遇到错误，尝试解决或向用户说明原因
"""
        self.context.set_system_prompt(prompt)

    async def chat(self, message: str) -> AgentResponse:
        """
        处理用户消息

        Args:
            message: 用户消息

        Returns:
            AgentResponse: Agent 响应
        """
        logger.info(f"Processing message: {message[:50]}...")

        # 添加用户消息到上下文
        self.context.add_user_message(message)

        iterations = 0
        final_response = ""
        tool_used = None
        skill_used = None

        while iterations < self.max_iterations:
            iterations += 1

            # 1. 决策
            decision = await self.decision_engine.decide(message)
            logger.debug(f"Decision: {decision.action_type.value}")

            # 2. 执行动作
            if decision.action_type == ActionType.SKILL_INVOKE:
                # 调用技能
                skill_used = decision.action_name
                result = await self.skill_executor.execute(
                    skill_name=decision.action_name,
                    args=decision.arguments.get("args", ""),
                )
                final_response = result
                break

            elif decision.action_type == ActionType.TOOL_CALL:
                # 调用工具
                tool_used = decision.action_name
                result = await self.tools.execute(
                    decision.action_name, **decision.arguments
                )

                # 添加工具结果到上下文
                self.context.add_tool_result(
                    tool_name=decision.action_name,
                    arguments=decision.arguments,
                    result=result.output if result.success else result.error,
                    success=result.success,
                )

                # 如果工具调用成功，继续循环让 LLM 处理结果
                if result.success:
                    # 让 LLM 基于工具结果生成回复
                    response = await self.llm.chat(
                        messages=self.context.get_messages(),
                        system_prompt=self.context.system_prompt,
                    )
                    final_response = response.content
                    break
                else:
                    # 工具调用失败，返回错误信息
                    final_response = f"工具执行失败: {result.error}"
                    break

            elif decision.action_type == ActionType.DIRECT_RESPONSE:
                # 直接回复
                response = await self.llm.chat(
                    messages=self.context.get_messages(),
                    system_prompt=self.context.system_prompt,
                )
                final_response = response.content
                break

            elif decision.action_type == ActionType.CLARIFICATION:
                # 需要澄清
                final_response = decision.reasoning
                break

        # 添加助手回复到上下文
        self.context.add_assistant_message(final_response)

        return AgentResponse(
            content=final_response,
            tool_used=tool_used,
            skill_used=skill_used,
            iterations=iterations,
        )

    async def stream_chat(self, message: str) -> AsyncIterator[str]:
        """
        流式处理用户消息

        Args:
            message: 用户消息

        Yields:
            str: 响应片段
        """
        self.context.add_user_message(message)

        async for chunk in self.llm.stream_chat(
            messages=self.context.get_messages(),
            system_prompt=self.context.system_prompt,
        ):
            yield chunk

    def reset(self):
        """重置 Agent 状态"""
        self.context.clear()
        self._setup_system_prompt()
        logger.info("Agent reset")

    def get_status(self) -> Dict[str, Any]:
        """获取 Agent 状态"""
        return {
            "provider": self.llm.current_provider,
            "model": self.llm.current_model,
            "tools_count": len(self.tools),
            "skills_count": len(self.skills),
            "context_summary": self.context.get_summary(),
        }
