"""
Google Gemini 模型提供商
支持 Gemini 3.0 Pro, Gemini 3.0 Flash, Gemini 3.0 Ultra
"""

from typing import Any, Dict, List, Optional, AsyncIterator
import google.generativeai as genai

import sys
import os

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from llm.base import BaseLLMProvider, LLMResponse, ToolDefinition, ProviderType
from utils.logger import logger
from utils.helpers import retry_async


class GoogleProvider(BaseLLMProvider):
    """Google Gemini API Provider"""

    # 支持的模型列表
    SUPPORTED_MODELS = [
        "gemini-3-flash-preview",  # Gemini 3.0 Flash Preview
        "gemini-2.0-flash-exp",  # Gemini 2.0 Flash (Experimental)
        "gemini-1.5-pro",  # Gemini 1.5 Pro
        "gemini-1.5-flash",  # Gemini 1.5 Flash
    ]

    def __init__(self, api_key: str, model: str, **kwargs):
        super().__init__(api_key, model, **kwargs)
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel(model)

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.GOOGLE

    def _convert_messages_to_gemini_format(
        self, messages: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """转换消息格式为 Gemini 格式"""
        gemini_messages = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            gemini_messages.append({"role": role, "parts": [{"text": msg["content"]}]})
        return gemini_messages

    @retry_async(max_retries=3, delay=1.0)
    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        **kwargs,
    ) -> LLMResponse:
        # 配置生成参数
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        # 如果有系统提示词，创建带系统指令的模型
        if system_prompt:
            model = genai.GenerativeModel(self.model, system_instruction=system_prompt)
        else:
            model = self.client

        # 转换消息格式
        gemini_messages = self._convert_messages_to_gemini_format(messages)

        # 创建聊天会话
        chat = model.start_chat(
            history=gemini_messages[:-1] if len(gemini_messages) > 1 else []
        )

        # 发送最后一条消息
        last_message = (
            gemini_messages[-1]["parts"][0]["text"] if gemini_messages else ""
        )
        response = await chat.send_message_async(
            last_message, generation_config=generation_config
        )

        return LLMResponse(
            content=response.text,
            tool_calls=None,
            usage=(
                {
                    "prompt_tokens": response.usage_metadata.prompt_token_count,
                    "completion_tokens": response.usage_metadata.candidates_token_count,
                    "total_tokens": response.usage_metadata.total_token_count,
                }
                if response.usage_metadata
                else None
            ),
            model=self.model,
            finish_reason="stop",
        )

    def _get_gemini_type(self, json_type: str) -> genai.protos.Type:
        """映射 JSON Schema 类型到 Gemini 类型"""
        type_map = {
            "string": genai.protos.Type.STRING,
            "number": genai.protos.Type.NUMBER,
            "integer": genai.protos.Type.INTEGER,
            "boolean": genai.protos.Type.BOOLEAN,
            "array": genai.protos.Type.ARRAY,
            "object": genai.protos.Type.OBJECT,
        }
        return type_map.get(json_type, genai.protos.Type.STRING)

    def _convert_schema_to_gemini(self, schema: Dict[str, Any]) -> genai.protos.Schema:
        """递归转换 JSON Schema 到 Gemini Schema"""
        schema_type = self._get_gemini_type(schema.get("type", "string"))

        gemini_schema = genai.protos.Schema(
            type=schema_type,
            description=schema.get("description"),
        )

        if "enum" in schema:
            gemini_schema.enum = schema["enum"]

        if schema_type == genai.protos.Type.OBJECT and "properties" in schema:
            gemini_schema.properties = {
                k: self._convert_schema_to_gemini(v)
                for k, v in schema["properties"].items()
            }
            if "required" in schema:
                gemini_schema.required = schema["required"]

        elif schema_type == genai.protos.Type.ARRAY and "items" in schema:
            gemini_schema.items = self._convert_schema_to_gemini(schema["items"])

        return gemini_schema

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
        # 转换工具格式为 Gemini 格式
        gemini_tools = []
        for tool in tools:
            # 构建参数 Schema
            parameters = genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    k: self._convert_schema_to_gemini(v)
                    for k, v in tool.parameters.get("properties", {}).items()
                },
                required=tool.parameters.get("required", []),
            )

            gemini_tools.append(
                genai.protos.Tool(
                    function_declarations=[
                        genai.protos.FunctionDeclaration(
                            name=tool.name,
                            description=tool.description,
                            parameters=parameters,
                        )
                    ]
                )
            )

        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        if system_prompt:
            model = genai.GenerativeModel(
                self.model, system_instruction=system_prompt, tools=gemini_tools
            )
        else:
            model = genai.GenerativeModel(self.model, tools=gemini_tools)

        gemini_messages = self._convert_messages_to_gemini_format(messages)
        chat = model.start_chat(
            history=gemini_messages[:-1] if len(gemini_messages) > 1 else []
        )

        last_message = (
            gemini_messages[-1]["parts"][0]["text"] if gemini_messages else ""
        )
        response = await chat.send_message_async(
            last_message, generation_config=generation_config
        )

        # 解析工具调用
        content = ""
        tool_calls = []

        # 添加调试日志
        logger.debug(f"Gemini raw response: {response.candidates[0].content.parts}")

        for part in response.candidates[0].content.parts:
            # 检查文本部分
            if part.text:
                content += part.text

            # 检查工具调用部分
            if part.function_call:
                fc = part.function_call
                tool_calls.append(
                    {
                        "id": f"call_{fc.name}",
                        "name": fc.name,
                        "arguments": dict(fc.args),
                    }
                )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls if tool_calls else None,
            usage=None,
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
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        if system_prompt:
            model = genai.GenerativeModel(self.model, system_instruction=system_prompt)
        else:
            model = self.client

        gemini_messages = self._convert_messages_to_gemini_format(messages)
        chat = model.start_chat(
            history=gemini_messages[:-1] if len(gemini_messages) > 1 else []
        )

        last_message = (
            gemini_messages[-1]["parts"][0]["text"] if gemini_messages else ""
        )
        response = await chat.send_message_async(
            last_message, generation_config=generation_config, stream=True
        )

        async for chunk in response:
            if chunk.text:
                yield chunk.text
