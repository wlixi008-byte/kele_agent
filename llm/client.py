"""
统一 LLM 客户端
提供统一的接口调用各种模型提供商
"""

from typing import Any, Dict, List, Optional, AsyncIterator

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm.base import BaseLLMProvider, LLMResponse, ToolDefinition, ProviderType
from llm.providers.openai_provider import OpenAIProvider
from llm.providers.anthropic_provider import AnthropicProvider
from llm.providers.google_provider import GoogleProvider
from llm.providers.alibaba_provider import AlibabaProvider
from llm.providers.baidu_provider import BaiduProvider
from llm.providers.ollama_provider import OllamaProvider
import importlib

cfg_module = importlib.import_module(
    "config.settings"
)  # 正确导入模块以支持动态配置重载
from utils.logger import logger


class UnifiedLLMClient:
    """
    统一 LLM 客户端
    根据配置自动选择合适的模型提供商
    """

    # 提供商映射
    PROVIDER_MAP = {
        ProviderType.OPENAI: OpenAIProvider,
        ProviderType.ANTHROPIC: AnthropicProvider,
        ProviderType.GOOGLE: GoogleProvider,
        ProviderType.ALIBABA: AlibabaProvider,
        ProviderType.BAIDU: BaiduProvider,
        ProviderType.OLLAMA: OllamaProvider,
    }

    def __init__(self, provider_type: str = None):
        """
        初始化统一客户端

        Args:
            provider_type: 提供商类型，如不指定则从配置读取
        """
        self.provider_type = ProviderType(
            provider_type or cfg_module.settings.llm.provider
        )
        self.provider = self._create_provider()

        logger.info(f"Initialized LLM client with provider: {self.provider_type.value}")

    def _create_provider(self) -> BaseLLMProvider:
        """根据类型创建对应的 Provider"""
        provider_class = self.PROVIDER_MAP.get(self.provider_type)

        if not provider_class:
            raise ValueError(f"Unsupported provider type: {self.provider_type}")

        # 从配置中获取对应的参数
        config = self._get_provider_config()
        return provider_class(**config)

    def _get_provider_config(self) -> Dict[str, Any]:
        """获取当前提供商的配置"""
        settings = cfg_module.settings  # 动态获取最新配置
        configs = {
            ProviderType.OPENAI: {
                "api_key": settings.openai.api_key,
                "model": settings.openai.model,
                "base_url": settings.openai.base_url,
            },
            ProviderType.ANTHROPIC: {
                "api_key": settings.anthropic.api_key,
                "model": settings.anthropic.model,
            },
            ProviderType.GOOGLE: {
                "api_key": settings.google.api_key,
                "model": settings.google.model,
            },
            ProviderType.ALIBABA: {
                "api_key": settings.alibaba.api_key,
                "model": settings.alibaba.model,
            },
            ProviderType.BAIDU: {
                "api_key": settings.baidu.api_key,
                "model": settings.baidu.model,
                "secret_key": settings.baidu.secret_key,
            },
            ProviderType.OLLAMA: {
                "api_key": "",
                "model": settings.ollama.model,
                "base_url": settings.ollama.base_url,
            },
        }

        return configs.get(self.provider_type, {})

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """发送聊天请求"""
        return await self.provider.chat(messages, system_prompt, **kwargs)

    async def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: List[ToolDefinition],
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """发送带工具调用的聊天请求"""
        return await self.provider.chat_with_tools(
            messages, tools, system_prompt, **kwargs
        )

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        """流式聊天请求"""
        async for chunk in self.provider.stream_chat(messages, system_prompt, **kwargs):
            yield chunk

    def switch_provider(self, provider_type: str, **kwargs):
        """
        动态切换模型提供商

        Args:
            provider_type: 新的提供商类型
            **kwargs: 覆盖默认配置的参数
        """
        self.provider_type = ProviderType(provider_type)

        config = self._get_provider_config()
        config.update(kwargs)

        provider_class = self.PROVIDER_MAP.get(self.provider_type)
        self.provider = provider_class(**config)

        logger.info(f"Switched to provider: {self.provider_type.value}")

    @property
    def current_model(self) -> str:
        """获取当前使用的模型名称"""
        return self.provider.model

    @property
    def current_provider(self) -> str:
        """获取当前提供商名称"""
        return self.provider_type.value
