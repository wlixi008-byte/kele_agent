"""
上下文管理器
管理对话历史和Agent状态
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger


class MessageRole(Enum):
    """消息角色"""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


@dataclass
class Message:
    """消息"""

    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, str]:
        """转换为 LLM 消息格式"""
        return {"role": self.role.value, "content": self.content}


@dataclass
class ToolCall:
    """工具调用记录"""

    tool_name: str
    arguments: Dict[str, Any]
    result: str
    success: bool
    timestamp: datetime = field(default_factory=datetime.now)


class ContextManager:
    """
    上下文管理器
    管理对话历史、工具调用记录和Agent状态
    """

    def __init__(self, max_messages: int = 100, max_tokens: int = 100000):
        """
        初始化上下文管理器

        Args:
            max_messages: 最大消息数量
            max_tokens: 最大 token 数量（用于截断）
        """
        self.max_messages = max_messages
        self.max_tokens = max_tokens

        self._messages: List[Message] = []
        self._tool_calls: List[ToolCall] = []
        self._system_prompt: Optional[str] = None
        self._metadata: Dict[str, Any] = {}

    def set_system_prompt(self, prompt: str):
        """设置系统提示词"""
        self._system_prompt = prompt

    @property
    def system_prompt(self) -> Optional[str]:
        """获取系统提示词"""
        return self._system_prompt

    def add_user_message(self, content: str, **metadata):
        """添加用户消息"""
        message = Message(role=MessageRole.USER, content=content, metadata=metadata)
        self._messages.append(message)
        self._trim_messages()
        logger.debug(f"Added user message: {content[:50]}...")

    def add_assistant_message(self, content: str, **metadata):
        """添加助手消息"""
        message = Message(
            role=MessageRole.ASSISTANT, content=content, metadata=metadata
        )
        self._messages.append(message)
        self._trim_messages()

    def add_tool_result(
        self, tool_name: str, arguments: Dict[str, Any], result: str, success: bool
    ):
        """添加工具调用结果"""
        tool_call = ToolCall(
            tool_name=tool_name, arguments=arguments, result=result, success=success
        )
        self._tool_calls.append(tool_call)

        # 同时添加到消息历史
        message = Message(
            role=MessageRole.TOOL,
            content=f"[Tool: {tool_name}]\n{result}",
            metadata={"tool_call": tool_call},
        )
        self._messages.append(message)

    def get_messages(self, include_system: bool = False) -> List[Dict[str, str]]:
        """
        获取消息列表（用于 LLM 调用）

        Args:
            include_system: 是否包含系统消息

        Returns:
            消息列表
        """
        messages = []

        if include_system and self._system_prompt:
            messages.append({"role": "system", "content": self._system_prompt})

        for msg in self._messages:
            if msg.role == MessageRole.TOOL:
                # 将工具结果转换为助手消息
                messages.append({"role": "assistant", "content": msg.content})
            else:
                messages.append(msg.to_dict())

        return messages

    def get_recent_messages(self, count: int = 10) -> List[Message]:
        """获取最近的消息"""
        return self._messages[-count:]

    def get_tool_history(self, limit: int = 20) -> List[ToolCall]:
        """获取工具调用历史"""
        return self._tool_calls[-limit:]

    def set_metadata(self, key: str, value: Any):
        """设置元数据"""
        self._metadata[key] = value

    def get_metadata(self, key: str, default: Any = None) -> Any:
        """获取元数据"""
        return self._metadata.get(key, default)

    def clear(self):
        """清空上下文"""
        self._messages.clear()
        self._tool_calls.clear()
        self._metadata.clear()
        logger.info("Context cleared")

    def _trim_messages(self):
        """修剪消息列表"""
        if len(self._messages) > self.max_messages:
            # 保留最近的消息
            self._messages = self._messages[-self.max_messages :]
            logger.debug(f"Trimmed messages to {self.max_messages}")

    def get_summary(self) -> Dict[str, Any]:
        """获取上下文摘要"""
        return {
            "message_count": len(self._messages),
            "tool_call_count": len(self._tool_calls),
            "has_system_prompt": self._system_prompt is not None,
            "metadata_keys": list(self._metadata.keys()),
        }

    def __len__(self) -> int:
        return len(self._messages)
