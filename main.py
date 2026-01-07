"""
KELE Agent 入口文件
"""

import asyncio
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.agent import KELEAgent
from api.server import run_server
from utils.logger import logger


async def interactive_mode():
    """交互式模式"""
    print("=" * 60)
    print("  KELE Agent - 智能助手")
    print("=" * 60)
    print()
    print("命令说明:")
    print("  - 输入任意消息与 Agent 对话")
    print("  - 使用 /skill 调用技能 (如 /commit)")
    print("  - 输入 'exit' 或 'quit' 退出")
    print("  - 输入 'reset' 重置对话")
    print("  - 输入 'status' 查看状态")
    print()

    try:
        agent = KELEAgent()
        print(f"[INFO] Agent 已启动，使用提供商: {agent.llm.current_provider}")
        print(f"[INFO] 当前模型: {agent.llm.current_model}")
        print()
    except Exception as e:
        print(f"[ERROR] 初始化失败: {e}")
        print("[TIP] 请检查 .env 文件中的 API Key 配置")
        return

    while True:
        try:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ["exit", "quit", "q"]:
                print("再见！")
                break

            if user_input.lower() == "reset":
                agent.reset()
                print("[INFO] 对话已重置")
                continue

            if user_input.lower() == "status":
                status = agent.get_status()
                print(f"[STATUS] Provider: {status['provider']}")
                print(f"[STATUS] Model: {status['model']}")
                print(f"[STATUS] Tools: {status['tools_count']}")
                print(f"[STATUS] Skills: {status['skills_count']}")
                continue

            # 发送消息给 Agent
            print("Agent: ", end="", flush=True)

            response = await agent.chat(user_input)

            if response.tool_used:
                print(f"[使用工具: {response.tool_used}]")
            if response.skill_used:
                print(f"[使用技能: {response.skill_used}]")

            print(response.content)
            print()

        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"[ERROR] {e}")
            print()


def main():
    """主入口函数"""
    import argparse

    parser = argparse.ArgumentParser(description="KELE Agent")
    parser.add_argument(
        "--mode",
        choices=["interactive", "server"],
        default="server",
        help="运行模式: interactive (交互式) 或 server (API服务)",
    )
    parser.add_argument(
        "--host", default="0.0.0.0", help="服务器主机地址 (默认: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="服务器端口 (默认: 8000)"
    )
    parser.add_argument(
        "--provider", default=None, help="LLM 提供商 (如: openai, anthropic, ollama)"
    )

    args = parser.parse_args()

    if args.mode == "interactive":
        asyncio.run(interactive_mode())
    else:
        print("=" * 60)
        print("  KELE Agent API Server")
        print("=" * 60)
        print()
        print(f"  启动服务器: http://{args.host}:{args.port}")
        print(f"  API 文档: http://{args.host}:{args.port}/docs")
        print()
        run_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
