"""
Shell 会话管理
提供持久化的 Shell 会话
"""

import asyncio
import os
import platform
from typing import Optional, Dict
from dataclasses import dataclass, field
from datetime import datetime

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger


@dataclass
class CommandResult:
    """命令执行结果"""

    stdout: str
    stderr: str
    return_code: int
    duration: float


@dataclass
class ShellSession:
    """
    Shell 会话
    管理一个持久化的 Shell 进程
    """

    id: str
    working_dir: str = field(default_factory=os.getcwd)
    env: Dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    _process: Optional[asyncio.subprocess.Process] = field(default=None, repr=False)
    _history: list = field(default_factory=list, repr=False)

    async def start(self):
        """启动 Shell 会话"""
        if self._process is not None:
            return

        # 合并环境变量
        full_env = os.environ.copy()
        full_env.update(self.env)

        # 根据系统选择 shell
        if platform.system() == "Windows":
            shell = ["powershell", "-NoProfile", "-NonInteractive"]
        else:
            shell = ["bash", "--norc", "--noprofile"]

        self._process = await asyncio.create_subprocess_exec(
            *shell,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=self.working_dir,
            env=full_env,
        )

        logger.info(f"Started shell session: {self.id}")

    async def execute(self, command: str, timeout: int = 60) -> CommandResult:
        """
        执行命令

        Args:
            command: 要执行的命令
            timeout: 超时时间（秒）

        Returns:
            CommandResult: 执行结果
        """
        start_time = datetime.now()

        # 使用新进程执行命令（更可靠）
        if platform.system() == "Windows":
            shell_cmd = ["powershell", "-Command", command]
        else:
            shell_cmd = ["bash", "-c", command]

        try:
            process = await asyncio.create_subprocess_exec(
                *shell_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_dir,
                env={**os.environ, **self.env},
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )

            duration = (datetime.now() - start_time).total_seconds()

            result = CommandResult(
                stdout=stdout.decode("utf-8", errors="replace"),
                stderr=stderr.decode("utf-8", errors="replace"),
                return_code=process.returncode,
                duration=duration,
            )

            # 记录历史
            self._history.append(
                {
                    "command": command,
                    "result": result,
                    "timestamp": start_time.isoformat(),
                }
            )

            return result

        except asyncio.TimeoutError:
            duration = (datetime.now() - start_time).total_seconds()
            return CommandResult(
                stdout="",
                stderr=f"Command timed out after {timeout} seconds",
                return_code=-1,
                duration=duration,
            )
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            return CommandResult(
                stdout="", stderr=str(e), return_code=-1, duration=duration
            )

    def get_history(self, limit: int = 10) -> list:
        """获取命令历史"""
        return self._history[-limit:]

    async def close(self):
        """关闭 Shell 会话"""
        if self._process:
            self._process.terminate()
            await self._process.wait()
            self._process = None
            logger.info(f"Closed shell session: {self.id}")


class ShellSessionManager:
    """Shell 会话管理器"""

    def __init__(self):
        self._sessions: Dict[str, ShellSession] = {}
        self._default_session_id = "default"

    async def get_or_create(
        self, session_id: Optional[str] = None, working_dir: Optional[str] = None
    ) -> ShellSession:
        """获取或创建会话"""
        session_id = session_id or self._default_session_id

        if session_id not in self._sessions:
            session = ShellSession(
                id=session_id, working_dir=working_dir or os.getcwd()
            )
            await session.start()
            self._sessions[session_id] = session

        return self._sessions[session_id]

    def get(self, session_id: str) -> Optional[ShellSession]:
        """获取指定会话"""
        return self._sessions.get(session_id)

    def list_sessions(self) -> list:
        """列出所有会话"""
        return list(self._sessions.keys())

    async def close_session(self, session_id: str):
        """关闭指定会话"""
        if session_id in self._sessions:
            await self._sessions[session_id].close()
            del self._sessions[session_id]

    async def close_all(self):
        """关闭所有会话"""
        for session_id in list(self._sessions.keys()):
            await self.close_session(session_id)
