"""
Shell 工具
提供命令执行功能
"""

import asyncio
import os
import platform
from typing import Optional

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import BaseTool, ToolResult
from utils.logger import logger


class BashTool(BaseTool):
    """Bash/Shell 命令执行工具"""

    def __init__(self, timeout: int = 60, working_dir: Optional[str] = None):
        super().__init__()
        self._name = "Bash"
        self._description = (
            "执行 Shell 命令并返回结果。可以用来运行脚本、安装包、构建项目等。"
        )
        self._parameters = {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "要执行的 Shell 命令"},
                "timeout": {
                    "type": "integer",
                    "description": "命令超时时间（秒，可选）",
                },
                "working_dir": {"type": "string", "description": "工作目录（可选）"},
            },
            "required": ["command"],
        }
        self.default_timeout = timeout
        self.default_working_dir = working_dir

    async def execute(
        self,
        command: str,
        timeout: Optional[int] = None,
        working_dir: Optional[str] = None,
        **kwargs,
    ) -> ToolResult:
        try:
            timeout = timeout or self.default_timeout
            cwd = working_dir or self.default_working_dir or os.getcwd()

            logger.info(f"Executing command: {command}")

            # 根据操作系统选择 shell
            if platform.system() == "Windows":
                # Use cmd.exe on Windows to support && operator widely used by LLMs
                shell_cmd = ["cmd", "/c", command]
            else:
                shell_cmd = ["bash", "-c", command]

            process = await asyncio.create_subprocess_exec(
                *shell_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Command timed out after {timeout} seconds",
                )

            stdout_str = stdout.decode("utf-8", errors="replace")
            stderr_str = stderr.decode("utf-8", errors="replace")

            if process.returncode == 0:
                return ToolResult(
                    success=True,
                    output=stdout_str,
                    metadata={
                        "return_code": process.returncode,
                        "stderr": stderr_str if stderr_str else None,
                    },
                )
            else:
                return ToolResult(
                    success=False,
                    output=stdout_str,
                    error=stderr_str
                    or f"Command exited with code {process.returncode}",
                    metadata={"return_code": process.returncode},
                )

        except Exception as e:
            logger.error(f"Command execution failed: {e}")
            return ToolResult(success=False, output="", error=str(e))


class PythonTool(BaseTool):
    """Python 代码执行工具"""

    def __init__(self, timeout: int = 30):
        super().__init__()
        self._name = "Python"
        self._description = "执行 Python 代码片段。使用 print() 输出结果。"
        self._parameters = {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "要执行的 Python 代码"}
            },
            "required": ["code"],
        }
        self.timeout = timeout

    async def execute(self, code: str, **kwargs) -> ToolResult:
        try:
            # 创建临时文件执行代码
            import tempfile
            import aiofiles

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".py", delete=False, encoding="utf-8"
            ) as f:
                f.write(code)
                temp_file = f.name

            try:
                process = await asyncio.create_subprocess_exec(
                    sys.executable,
                    temp_file,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )

                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=self.timeout
                )

                stdout_str = stdout.decode("utf-8", errors="replace")
                stderr_str = stderr.decode("utf-8", errors="replace")

                if process.returncode == 0:
                    return ToolResult(
                        success=True,
                        output=stdout_str,
                        metadata={"return_code": process.returncode},
                    )
                else:
                    return ToolResult(
                        success=False,
                        output=stdout_str,
                        error=stderr_str,
                        metadata={"return_code": process.returncode},
                    )

            finally:
                os.unlink(temp_file)

        except asyncio.TimeoutError:
            return ToolResult(
                success=False,
                output="",
                error=f"Python execution timed out after {self.timeout} seconds",
            )
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
