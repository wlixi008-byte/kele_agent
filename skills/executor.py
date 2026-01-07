"""
技能执行器
负责执行技能并返回结果
"""

from typing import Any, Dict, Optional

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills.base import Skill
from skills.registry import SkillRegistry
from llm.client import UnifiedLLMClient
from tools.registry import ToolRegistry
from utils.logger import logger


class SkillExecutor:
    """
    技能执行器
    将技能的 prompt 发送给 LLM 并协调工具调用
    """

    def __init__(
        self,
        llm_client: UnifiedLLMClient,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
    ):
        self.llm = llm_client
        self.tools = tool_registry
        self.skills = skill_registry

    async def execute(
        self, skill_name: str, args: str = "", context: Dict[str, Any] = None
    ) -> str:
        """
        执行技能

        Args:
            skill_name: 技能名称
            args: 可选的参数字符串
            context: 上下文信息

        Returns:
            执行结果字符串
        """
        skill = self.skills.get(skill_name)

        if not skill:
            return f"错误: 未找到技能 '{skill_name}'"

        logger.info(f"Executing skill: {skill_name}")

        # 构建执行提示词
        execution_prompt = self._build_execution_prompt(skill, args, context)

        # 获取技能可用的工具
        available_tools = self._get_skill_tools(skill)

        # 如果技能指定了特定模型，临时切换
        original_provider = None
        if skill.model:
            original_provider = self.llm.current_provider
            # 这里可以根据模型名称推断提供商并切换

        try:
            # 调用 LLM 执行技能
            if available_tools:
                response = await self.llm.chat_with_tools(
                    messages=[{"role": "user", "content": execution_prompt}],
                    tools=available_tools,
                    temperature=skill.temperature,
                    max_tokens=skill.max_tokens,
                )
            else:
                response = await self.llm.chat(
                    messages=[{"role": "user", "content": execution_prompt}],
                    temperature=skill.temperature,
                    max_tokens=skill.max_tokens,
                )

            return response.content

        finally:
            # 恢复原提供商
            if original_provider:
                self.llm.switch_provider(original_provider)

    def _build_execution_prompt(
        self, skill: Skill, args: str, context: Dict[str, Any] = None
    ) -> str:
        """构建执行提示词"""
        prompt_parts = [skill.prompt]

        if args:
            prompt_parts.append(f"\n## 用户参数\n{args}")

        if context:
            prompt_parts.append(f"\n## 上下文\n{context}")

        return "\n".join(prompt_parts)

    def _get_skill_tools(self, skill: Skill):
        """获取技能可用的工具列表"""
        if not skill.tools:
            return None

        available_tools = []
        for tool_name in skill.tools:
            tool = self.tools.get(tool_name)
            if tool:
                available_tools.append(tool.to_definition())

        return available_tools if available_tools else None
