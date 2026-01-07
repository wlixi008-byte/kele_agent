"""
文件操作工具
提供文件读写、列目录等功能
"""

import os
import aiofiles
from pathlib import Path
from typing import Optional

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import BaseTool, ToolResult


class ReadFileTool(BaseTool):
    """读取文件工具"""

    def __init__(self):
        super().__init__()
        self._name = "Read"
        self._description = "读取指定文件的内容。使用此工具查看文件内容。"
        self._parameters = {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "要读取的文件路径"},
                "start_line": {
                    "type": "integer",
                    "description": "起始行号（可选，1-indexed）",
                },
                "end_line": {
                    "type": "integer",
                    "description": "结束行号（可选，1-indexed）",
                },
            },
            "required": ["file_path"],
        }

    async def execute(
        self,
        file_path: str,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        **kwargs,
    ) -> ToolResult:
        try:
            path = Path(file_path)

            if not path.exists():
                return ToolResult(
                    success=False, output="", error=f"File not found: {file_path}"
                )

            if not path.is_file():
                return ToolResult(
                    success=False, output="", error=f"Not a file: {file_path}"
                )

            async with aiofiles.open(path, "r", encoding="utf-8") as f:
                content = await f.read()

            # 处理行号范围
            if start_line is not None or end_line is not None:
                lines = content.split("\n")
                start = (start_line - 1) if start_line else 0
                end = end_line if end_line else len(lines)
                content = "\n".join(lines[start:end])

            return ToolResult(
                success=True,
                output=content,
                metadata={"file_path": file_path, "size": len(content)},
            )

        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))


class WriteFileTool(BaseTool):
    """写入文件工具"""

    def __init__(self):
        super().__init__()
        self._name = "Write"
        self._description = "将内容写入指定文件。如果文件不存在则创建，存在则覆盖。"
        self._parameters = {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "要写入的文件路径"},
                "content": {"type": "string", "description": "要写入的内容"},
            },
            "required": ["file_path", "content"],
        }

    async def execute(self, file_path: str, content: str, **kwargs) -> ToolResult:
        try:
            path = Path(file_path)

            # 确保父目录存在
            path.parent.mkdir(parents=True, exist_ok=True)

            async with aiofiles.open(path, "w", encoding="utf-8") as f:
                await f.write(content)

            return ToolResult(
                success=True,
                output=f"Successfully wrote {len(content)} characters to {file_path}",
                metadata={"file_path": file_path, "size": len(content)},
            )

        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))


class ListDirTool(BaseTool):
    """列出目录内容工具"""

    def __init__(self):
        super().__init__()
        self._name = "Glob"
        self._description = "列出目录中的文件和子目录。"
        self._parameters = {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "要列出的目录路径"},
                "pattern": {
                    "type": "string",
                    "description": "文件匹配模式（可选，如 *.py）",
                },
            },
            "required": ["directory"],
        }

    async def execute(
        self, directory: str, pattern: Optional[str] = None, **kwargs
    ) -> ToolResult:
        try:
            path = Path(directory)

            if not path.exists():
                return ToolResult(
                    success=False, output="", error=f"Directory not found: {directory}"
                )

            if not path.is_dir():
                return ToolResult(
                    success=False, output="", error=f"Not a directory: {directory}"
                )

            if pattern:
                items = list(path.glob(pattern))
            else:
                items = list(path.iterdir())

            output_lines = []
            for item in sorted(items):
                prefix = "[D]" if item.is_dir() else "[F]"
                output_lines.append(f"{prefix} {item.name}")

            return ToolResult(
                success=True,
                output="\n".join(output_lines),
                metadata={"directory": directory, "count": len(items)},
            )

        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))


class GrepTool(BaseTool):
    """文件内容搜索工具"""

    def __init__(self):
        super().__init__()
        self._name = "Grep"
        self._description = "在文件或目录中搜索匹配的文本。"
        self._parameters = {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "要搜索的文本或正则表达式",
                },
                "path": {"type": "string", "description": "要搜索的文件或目录路径"},
                "include": {
                    "type": "string",
                    "description": "文件匹配模式（可选，如 *.py）",
                },
            },
            "required": ["pattern", "path"],
        }

    async def execute(
        self, pattern: str, path: str, include: Optional[str] = None, **kwargs
    ) -> ToolResult:
        try:
            import re

            search_path = Path(path)

            if not search_path.exists():
                return ToolResult(
                    success=False, output="", error=f"Path not found: {path}"
                )

            results = []
            files_to_search = []

            if search_path.is_file():
                files_to_search = [search_path]
            else:
                glob_pattern = include or "*"
                files_to_search = list(search_path.rglob(glob_pattern))
                files_to_search = [f for f in files_to_search if f.is_file()]

            regex = re.compile(pattern, re.IGNORECASE)

            for file_path in files_to_search[:100]:  # 限制搜索文件数量
                try:
                    async with aiofiles.open(
                        file_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        content = await f.read()
                        lines = content.split("\n")

                        for line_num, line in enumerate(lines, 1):
                            if regex.search(line):
                                results.append(
                                    f"{file_path}:{line_num}: {line.strip()}"
                                )
                except:
                    continue

            output = "\n".join(results[:50])  # 限制结果数量

            return ToolResult(
                success=True,
                output=output if output else "No matches found",
                metadata={"matches": len(results)},
            )

        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))
