"""
阿里云通义千问模型提供商
支持 Qwen-Max, Qwen-Plus, Qwen-Turbo
"""

from typing import Any, Dict, List, Optional, AsyncIterator
from dashscope import Generation
import dashscope

import sys
import os

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from llm.base import BaseLLMProvider, LLMResponse, ToolDefinition, ProviderType
from utils.logger import logger
from utils.helpers import retry_async


class AlibabaProvider(BaseLLMProvider):
    """阿里云通义千问 API Provider"""

    SUPPORTED_MODELS = [
        "qwen-max",
        "qwen-max-longcontext",
        "qwen-plus",
        "qwen-turbo",
    ]

    def __init__(self, api_key: str, model: str, **kwargs):
        super().__init__(api_key, model, **kwargs)
        dashscope.api_key = api_key

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.ALIBABA

    @retry_async(max_retries=3, delay=1.0)
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        full_messages = []

        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        response = Generation.call(
            model=self.model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            result_format="message",
        )

        if response.status_code == 200:
            output = response.output
            return LLMResponse(
                content=output.choices[0].message.content,
                tool_calls=None,
                usage={
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
                model=self.model,
                finish_reason=output.choices[0].finish_reason,
            )
        else:
            raise Exception(
                f"DashScope API Error: {response.code} - {response.message}"
            )

    @retry_async(max_retries=3, delay=1.0)
    async def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[ToolDefinition],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        full_messages = []

        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        # 转换工具格式
        dashscope_tools = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters,
                },
            }
            for tool in tools
        ]

        response = Generation.call(
            model=self.model,
            messages=full_messages,
            tools=dashscope_tools,
            temperature=temperature,
            max_tokens=max_tokens,
            result_format="message",
        )

        if response.status_code == 200:
            output = response.output
            message = output.choices[0].message

            tool_calls = None
            if hasattr(message, "tool_calls") and message.tool_calls:
                tool_calls = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                    for tc in message.tool_calls
                ]

            return LLMResponse(
                content=message.content or "",
                tool_calls=tool_calls,
                usage={
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
                model=self.model,
                finish_reason=output.choices[0].finish_reason,
            )
        else:
            raise Exception(
                f"DashScope API Error: {response.code} - {response.message}"
            )

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        full_messages = []

        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        responses = Generation.call(
            model=self.model,
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            result_format="message",
            stream=True,
            incremental_output=True,
        )

        for response in responses:
            if response.status_code == 200:
                content = response.output.choices[0].message.content
                if content:
                    yield content
