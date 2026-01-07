# KELE Agent

一个功能强大的智能 Agent 系统，支持多模型 LLM 提供商，提供丰富的工具和技能扩展能力。

## ✨ 特性

- 🤖 **多模型支持**: 支持 OpenAI、Anthropic Claude、Google Gemini、阿里云通义千问、百度文心一言、Ollama 等多种 LLM 提供商
- 🛠️ **丰富工具集**: 内置浏览器工具、文件管理、Shell 执行等工具
- 🎯 **技能系统**: 支持多种内置技能，包括文档处理、PPT 生成、PDF 操作等
- 🌐 **Web API**: 提供 FastAPI 接口，支持 HTTP 调用
- 💬 **交互式模式**: 支持命令行交互式对话
- 🐳 **Docker 支持**: 提供 Dockerfile 和 docker-compose.yml

## 📋 系统要求

- Python 3.8+
- 至少一个 LLM 提供商的 API Key

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件并配置你的 API Key：

```env
# 选择使用的 LLM 提供商 (openai, anthropic, google, alibaba, baidu, ollama)
LLM_PROVIDER=openai

# OpenAI 配置
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o

# Anthropic 配置
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_MODEL=claude-opus-4-5-20251101

# Google 配置
GOOGLE_API_KEY=your_google_api_key
GOOGLE_MODEL=gemini-1.5-pro

# 阿里云配置
ALIBABA_API_KEY=your_alibaba_api_key
ALIBABA_MODEL=qwen-max

# 百度配置
BAIDU_API_KEY=your_baidu_api_key
BAIDU_SECRET_KEY=your_baidu_secret_key
BAIDU_MODEL=ernie-4.0

# Ollama 配置（本地模型）
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Agent 配置
AGENT_MAX_ITERATIONS=100
DEBUG=false
```

### 3. 运行

#### 交互式模式

```bash
python main.py --mode interactive
```

#### API 服务器模式

```bash
python main.py --mode server --host 0.0.0.0 --port 8000
```

访问 API 文档: http://localhost:8000/docs

### 4. Docker 运行

```bash
docker-compose up -d
```

## 📁 项目结构

```
kele_agent/
├── api/              # API 服务器
├── config/           # 配置管理
├── core/             # 核心 Agent 逻辑
├── llm/              # LLM 提供商实现
├── tools/            # 工具集
├── skills/           # 技能系统
├── sandbox/          # 沙箱环境
├── planner/          # 任务规划
├── utils/            # 工具函数
├── data/             # 数据存储
├── static/           # 静态文件
├── main.py           # 入口文件
└── requirements.txt  # 依赖列表
```

## 🛠️ 工具

- **浏览器工具**: 网页浏览、截图、交互
- **文件工具**: 文件读写、搜索、管理
- **Shell 工具**: 命令执行、脚本运行
- **技能管理**: 技能加载、调用、管理

## 🎯 技能

内置多种技能，包括：
- 文档处理 (docx, pdf, pptx)
- 代码审查和提交
- 前端设计
- 品牌指南生成
- 算法艺术生成
- 等等...

## 📝 使用示例

### 交互式对话

```bash
python main.py --mode interactive
```

```
You: 帮我写一个 Python 函数来计算斐波那契数列
Agent: [响应内容]
```

### API 调用

```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "你好", "conversation_id": null}'
```

## 🔧 开发

### 代码格式化

```bash
black .
```

### 类型检查

```bash
mypy .
```

### 运行测试

```bash
pytest
```

## 📄 许可证

本项目采用 MIT 许可证。

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题或建议，请提交 Issue。

