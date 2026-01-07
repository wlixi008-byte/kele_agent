"""
Anthropic Claude 模型提供商
支持 Claude Opus 4.5, Claude Sonnet 4, Claude Haiku
"""

from typing import Any, Dict, List, Optional, AsyncIterator
import anthropic

import sys
import os

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from llm.base import BaseLLMProvider, LLMResponse, ToolDefinition, ProviderType
from utils.logger import logger
from utils.helpers import retry_async


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude API Provider"""

    # 支持的模型列表
    SUPPORTED_MODELS = [
        "claude-opus-4-5-20251101",  # Claude Opus 4.5
        "claude-sonnet-4-20250514",  # Claude Sonnet 4
        "claude-haiku-3-5-20241022",  # Claude Haiku 3.5
    ]

    def __init__(self, api_key: str, model: str, **kwargs):
        super().__init__(api_key, model, **kwargs)
        self.client = anthropic.AsyncAnthropic(api_key=api_key, timeout=self.timeout)

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.ANTHROPIC

    @retry_async(max_retries=3, delay=1.0)
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> LLMResponse:
        # Anthropic 的消息格式
        anthropic_messages = [
            {"role": msg["role"], "content": msg["content"]} for msg in messages
        ]

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt or "",
            messages=anthropic_messages,
            temperature=temperature,
            **kwargs
        )

        # 提取文本内容
        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        return LLMResponse(
            content=content,
            tool_calls=None,
            usage={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens
                + response.usage.output_tokens,
            },
            model=response.model,
            finish_reason=response.stop_reason,
        )

    @retry_async(max_retries=3, delay=1.0)
    async def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[ToolDefinition],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> LLMResponse:
        anthropic_messages = [
            {"role": msg["role"], "content": msg["content"]} for msg in messages
        ]

        # 转换工具格式为 Anthropic 格式
        anthropic_tools = [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.parameters,
            }
            for tool in tools
        ]

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt or "",
            messages=anthropic_messages,
            tools=anthropic_tools,
            temperature=temperature,
            **kwargs
        )

        # 解析响应
        content = ""
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append(
                    {"id": block.id, "name": block.name, "arguments": block.input}
                )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls if tool_calls else None,
            usage={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
                "total_tokens": response.usage.input_tokens
                + response.usage.output_tokens,
            },
            model=response.model,
            finish_reason=response.stop_reason,
        )

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> AsyncIterator[str]:
        anthropic_messages = [
            {"role": msg["role"], "content": msg["content"]} for msg in messages
        ]

        async with self.client.messages.stream(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt or "",
            messages=anthropic_messages,
            temperature=temperature,
            **kwargs
        ) as stream:
            async for text in stream.text_stream:
                yield text
