"""
配置管理模块
支持多模型提供商配置
"""

import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class OpenAIConfig:
    """OpenAI 配置"""

    api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "OPENAI_BASE_URL", "https://api.openai.com/v1"
        )
    )
    model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o"))


@dataclass
class AnthropicConfig:
    """Anthropic Claude 配置"""

    api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    model: str = field(
        default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-opus-4-5-20251101")
    )


@dataclass
class GoogleConfig:
    """Google Gemini 配置"""

    api_key: str = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", ""))
    model: str = field(
        default_factory=lambda: os.getenv("GOOGLE_MODEL", "gemini-1.5-pro")
    )


@dataclass
class AlibabaConfig:
    """阿里云通义千问配置"""

    api_key: str = field(default_factory=lambda: os.getenv("ALIBABA_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("ALIBABA_MODEL", "qwen-max"))


@dataclass
class BaiduConfig:
    """百度文心一言配置"""

    api_key: str = field(default_factory=lambda: os.getenv("BAIDU_API_KEY", ""))
    secret_key: str = field(default_factory=lambda: os.getenv("BAIDU_SECRET_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("BAIDU_MODEL", "ernie-4.0"))


@dataclass
class OllamaConfig:
    """Ollama 本地模型配置"""

    base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3"))


@dataclass
class LLMConfig:
    """LLM 总配置"""

    provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "openai"))
    max_tokens: int = field(
        default_factory=lambda: int(os.getenv("LLM_MAX_TOKENS", "4096"))
    )
    temperature: float = field(
        default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0.7"))
    )


@dataclass
class AgentConfig:
    """Agent 配置"""

    max_iterations: int = field(
        default_factory=lambda: int(os.getenv("AGENT_MAX_ITERATIONS", "100"))
    )
    debug_mode: bool = field(
        default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true"
    )


@dataclass
class Settings:
    """全局配置"""

    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)

    # 各提供商配置
    openai: OpenAIConfig = field(default_factory=OpenAIConfig)
    anthropic: AnthropicConfig = field(default_factory=AnthropicConfig)
    google: GoogleConfig = field(default_factory=GoogleConfig)
    alibaba: AlibabaConfig = field(default_factory=AlibabaConfig)
    baidu: BaiduConfig = field(default_factory=BaiduConfig)
    ollama: OllamaConfig = field(default_factory=OllamaConfig)


# 全局配置实例
settings = Settings()


def reload_settings():
    """重新加载配置（从环境变量）"""
    global settings
    settings = Settings()
    return settings
