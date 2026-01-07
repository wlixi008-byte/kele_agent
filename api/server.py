"""
KELE Agent FastAPI 服务器
提供 REST API 接口
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 静态文件目录
STATIC_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static"
)

from core.agent import KELEAgent
from config.settings import reload_settings
from utils.logger import logger

# 创建 FastAPI 应用
app = FastAPI(
    title="KELE Agent API", description="KELE Agent 智能助手 API 服务", version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局 Agent 实例
_agent: Optional[KELEAgent] = None


def get_agent() -> KELEAgent:
    """获取 Agent 实例"""
    global _agent
    if _agent is None:
        _agent = KELEAgent()
    return _agent


# ============================================
# 请求/响应模型
# ============================================


class ChatRequest(BaseModel):
    """聊天请求"""

    message: str
    stream: bool = False


class ChatResponse(BaseModel):
    """聊天响应"""

    content: str
    tool_used: Optional[str] = None
    skill_used: Optional[str] = None
    iterations: int = 0


class SkillInfo(BaseModel):
    """技能信息"""

    name: str
    description: str
    location: str


class ToolInfo(BaseModel):
    """工具信息"""

    name: str
    description: str


class StatusResponse(BaseModel):
    """状态响应"""

    provider: str
    model: str
    tools_count: int
    skills_count: int


class ConfigRequest(BaseModel):
    """配置请求"""

    provider: str
    api_key: Optional[str] = None
    secret_key: Optional[str] = None  # For Baidu
    base_url: Optional[str] = None
    model: Optional[str] = None


# ============================================
# API 路由
# ============================================


@app.get("/")
async def root():
    """根路由 - 返回聊天界面"""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api")
async def api_info():
    """API 信息"""
    return {"name": "KELE Agent", "version": "1.0.0", "status": "running"}


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    聊天接口

    Args:
        request: 聊天请求

    Returns:
        ChatResponse: 聊天响应
    """
    try:
        agent = get_agent()

        if request.stream:
            # 流式响应
            async def generate():
                async for chunk in agent.stream_chat(request.message):
                    yield f"data: {chunk}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(generate(), media_type="text/event-stream")
        else:
            # 普通响应
            response = await agent.chat(request.message)
            return ChatResponse(
                content=response.content,
                tool_used=response.tool_used,
                skill_used=response.skill_used,
                iterations=response.iterations,
            )

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chat/stream")
async def chat_stream(message: str):
    """
    流式聊天接口 (GET)

    Args:
        message: 用户消息

    Returns:
        StreamingResponse: 流式响应
    """
    agent = get_agent()

    async def generate():
        async for chunk in agent.stream_chat(message):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/skills", response_model=List[SkillInfo])
async def list_skills():
    """获取技能列表"""
    agent = get_agent()
    skills = []

    for skill in agent.skills.list_all():
        skills.append(
            SkillInfo(
                name=skill.name,
                description=skill.description,
                location=skill.location.value,
            )
        )

    return skills


@app.get("/tools", response_model=List[ToolInfo])
async def list_tools():
    """获取工具列表"""
    agent = get_agent()
    tools = []

    for tool in agent.tools.list_all():
        tools.append(ToolInfo(name=tool.name, description=tool.description))

    return tools


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """获取 Agent 状态"""
    agent = get_agent()
    status = agent.get_status()

    return StatusResponse(
        provider=status["provider"],
        model=status["model"],
        tools_count=status["tools_count"],
        skills_count=status["skills_count"],
    )


@app.post("/reset")
async def reset_agent():
    """重置 Agent"""
    agent = get_agent()
    agent.reset()
    return {"message": "Agent reset successfully"}


@app.post("/provider")
async def switch_provider(provider: str, model: Optional[str] = None):
    """
    切换模型提供商

    Args:
        provider: 提供商类型
        model: 模型名称（可选）
    """
    try:
        agent = get_agent()
        kwargs = {"model": model} if model else {}
        agent.llm.switch_provider(provider, **kwargs)
        return {
            "message": f"Switched to {provider}",
            "provider": agent.llm.current_provider,
            "model": agent.llm.current_model,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/config")
async def update_config(config: ConfigRequest):
    """
    更新配置并切换提供商

    Args:
        config: 配置请求，包含提供商、API Key、模型等
    """
    global _agent

    try:
        # 更新环境变量
        provider = config.provider.lower()

        if provider == "openai":
            if config.api_key:
                os.environ["OPENAI_API_KEY"] = config.api_key
            if config.base_url:
                os.environ["OPENAI_BASE_URL"] = config.base_url
            if config.model:
                os.environ["OPENAI_MODEL"] = config.model

        elif provider == "anthropic":
            if config.api_key:
                os.environ["ANTHROPIC_API_KEY"] = config.api_key
            if config.model:
                os.environ["ANTHROPIC_MODEL"] = config.model

        elif provider == "google":
            if config.api_key:
                os.environ["GOOGLE_API_KEY"] = config.api_key
            if config.model:
                os.environ["GOOGLE_MODEL"] = config.model

        elif provider == "alibaba":
            if config.api_key:
                os.environ["ALIBABA_API_KEY"] = config.api_key
            if config.model:
                os.environ["ALIBABA_MODEL"] = config.model

        elif provider == "baidu":
            if config.api_key:
                os.environ["BAIDU_API_KEY"] = config.api_key
            if config.secret_key:
                os.environ["BAIDU_SECRET_KEY"] = config.secret_key
            if config.model:
                os.environ["BAIDU_MODEL"] = config.model

        elif provider == "ollama":
            if config.base_url:
                os.environ["OLLAMA_BASE_URL"] = config.base_url
            if config.model:
                os.environ["OLLAMA_MODEL"] = config.model

        # 更新默认提供商
        os.environ["LLM_PROVIDER"] = provider

        # 重新加载配置
        reload_settings()

        # 重新创建 Agent 实例以应用新配置
        _agent = None
        agent = get_agent()

        return {
            "message": f"Configuration updated successfully",
            "provider": agent.llm.current_provider,
            "model": agent.llm.current_model,
        }

    except Exception as e:
        logger.error(f"Config update error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ============================================
# 启动服务器
# ============================================


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """运行服务器"""
    import uvicorn

    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
