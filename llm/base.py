"""
LLM Provider 抽象基类
定义所有模型提供商必须实现的接口
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, AsyncIterator
from dataclasses import dataclass, field
from enum import Enum


class ProviderType(Enum):
    """模型提供商类型"""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    ALIBABA = "alibaba"
    BAIDU = "baidu"
    OLLAMA = "ollama"
    AZURE_OPENAI = "azure_openai"


@dataclass
class LLMResponse:
    """统一的LLM响应格式"""

    content: str
    tool_calls: Optional[List[Dict[str, Any]]] = None
    usage: Optional[Dict[str, int]] = None
    model: str = ""
    finish_reason: str = ""

    def has_tool_calls(self) -> bool:
        return self.tool_calls is not None and len(self.tool_calls) > 0


@dataclass
class ToolDefinition:
    """统一的工具定义格式"""

    name: str
    description: str
    parameters: Dict[str, Any]  # JSON Schema 格式


class BaseLLMProvider(ABC):
    """
    LLM Provider 抽象基类
    所有模型提供商必须继承此类并实现抽象方法
    """

    def __init__(self, api_key: str, model: str, **kwargs):
        self.api_key = api_key
        self.model = model
        self.base_url = kwargs.get("base_url")
        self.timeout = kwargs.get("timeout", 120)
        self.max_retries = kwargs.get("max_retries", 3)

    @property
    @abstractmethod
    def provider_type(self) -> ProviderType:
        """返回提供商类型"""
        pass

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> LLMResponse:
        """
        发送聊天请求

        Args:
            messages: 消息列表 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大生成token数

        Returns:
            LLMResponse: 统一格式的响应
        """
        pass

    @abstractmethod
    async def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[ToolDefinition],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> LLMResponse:
        """
        发送带工具调用的聊天请求

        Args:
            messages: 消息列表
            tools: 工具定义列表
            system_prompt: 系统提示词

        Returns:
            LLMResponse: 包含工具调用的响应
        """
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs
    ) -> AsyncIterator[str]:
        """
        流式聊天请求

        Yields:
            str: 流式输出的文本片段
        """
        pass

    def _convert_tools_to_provider_format(
        self, tools: List[ToolDefinition]
    ) -> List[Dict[str, Any]]:
        """
        将统一工具格式转换为特定提供商的格式
        子类可重写此方法
        """
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            }
            for tool in tools
        ]
