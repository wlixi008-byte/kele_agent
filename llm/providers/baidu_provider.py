"""
百度文心一言模型提供商
支持 ERNIE-4.0, ERNIE-3.5
"""

from typing import Any, Dict, List, Optional, AsyncIterator
import aiohttp
import json

import sys
import os

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from llm.base import BaseLLMProvider, LLMResponse, ToolDefinition, ProviderType
from utils.logger import logger
from utils.helpers import retry_async


class BaiduProvider(BaseLLMProvider):
    """百度文心一言 API Provider"""

    SUPPORTED_MODELS = {
        "ernie-4.0": "completions_pro",
        "ernie-3.5": "completions",
        "ernie-speed": "ernie_speed",
    }

    TOKEN_URL = "https://aip.baidubce.com/oauth/2.0/token"
    API_BASE = "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat"

    def __init__(self, api_key: str, model: str, **kwargs):
        super().__init__(api_key, model, **kwargs)
        self.secret_key = kwargs.get("secret_key", "")
        self._access_token = None

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.BAIDU

    async def _get_access_token(self) -> str:
        """获取百度API访问令牌"""
        if self._access_token:
            return self._access_token

        async with aiohttp.ClientSession() as session:
            params = {
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.secret_key,
            }
            async with session.post(self.TOKEN_URL, params=params) as resp:
                result = await resp.json()
                self._access_token = result.get("access_token")
                return self._access_token

    def _get_api_url(self) -> str:
        """获取模型对应的API URL"""
        endpoint = self.SUPPORTED_MODELS.get(self.model, "completions")
        return f"{self.API_BASE}/{endpoint}"

    @retry_async(max_retries=3, delay=1.0)
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        access_token = await self._get_access_token()
        url = f"{self._get_api_url()}?access_token={access_token}"

        payload = {
            "messages": messages,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }

        if system_prompt:
            payload["system"] = system_prompt

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                result = await resp.json()

                if "error_code" in result:
                    raise Exception(
                        f"ERNIE API Error: {result['error_code']} - {result['error_msg']}"
                    )

                return LLMResponse(
                    content=result.get("result", ""),
                    tool_calls=None,
                    usage={
                        "prompt_tokens": result.get("usage", {}).get(
                            "prompt_tokens", 0
                        ),
                        "completion_tokens": result.get("usage", {}).get(
                            "completion_tokens", 0
                        ),
                        "total_tokens": result.get("usage", {}).get("total_tokens", 0),
                    },
                    model=self.model,
                    finish_reason="stop",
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
        access_token = await self._get_access_token()
        url = f"{self._get_api_url()}?access_token={access_token}"

        # 转换工具格式
        ernie_functions = [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            }
            for tool in tools
        ]

        payload = {
            "messages": messages,
            "functions": ernie_functions,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
        }

        if system_prompt:
            payload["system"] = system_prompt

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                result = await resp.json()

                if "error_code" in result:
                    raise Exception(
                        f"ERNIE API Error: {result['error_code']} - {result['error_msg']}"
                    )

                tool_calls = None
                if "function_call" in result:
                    fc = result["function_call"]
                    tool_calls = [
                        {
                            "id": f"call_{fc['name']}",
                            "name": fc["name"],
                            "arguments": fc.get("arguments", "{}"),
                        }
                    ]

                return LLMResponse(
                    content=result.get("result", ""),
                    tool_calls=tool_calls,
                    usage={
                        "prompt_tokens": result.get("usage", {}).get(
                            "prompt_tokens", 0
                        ),
                        "completion_tokens": result.get("usage", {}).get(
                            "completion_tokens", 0
                        ),
                        "total_tokens": result.get("usage", {}).get("total_tokens", 0),
                    },
                    model=self.model,
                    finish_reason="stop",
                )

    async def stream_chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> AsyncIterator[str]:
        access_token = await self._get_access_token()
        url = f"{self._get_api_url()}?access_token={access_token}"

        payload = {
            "messages": messages,
            "temperature": temperature,
            "max_output_tokens": max_tokens,
            "stream": True,
        }

        if system_prompt:
            payload["system"] = system_prompt

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                async for line in resp.content:
                    line = line.decode("utf-8").strip()
                    if line.startswith("data:"):
                        data = json.loads(line[5:])
                        if "result" in data:
                            yield data["result"]
