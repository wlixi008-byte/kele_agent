"""
文件管理器
提供安全的文件操作管理
"""

import os
import shutil
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger


@dataclass
class FileInfo:
    """文件信息"""

    path: str
    name: str
    is_dir: bool
    size: int
    modified_time: float


class FileManager:
    """
    文件管理器
    提供安全的文件操作，支持沙箱限制
    """

    def __init__(
        self,
        root_dir: Optional[str] = None,
        allowed_extensions: Optional[List[str]] = None,
    ):
        """
        初始化文件管理器

        Args:
            root_dir: 根目录限制（如果设置，只能操作此目录下的文件）
            allowed_extensions: 允许的文件扩展名列表
        """
        self.root_dir = Path(root_dir).resolve() if root_dir else None
        self.allowed_extensions = allowed_extensions

    def _validate_path(self, path: str) -> Path:
        """验证路径是否在允许范围内"""
        resolved = Path(path).resolve()

        if self.root_dir:
            try:
                resolved.relative_to(self.root_dir)
            except ValueError:
                raise PermissionError(f"Access denied: {path} is outside sandbox")

        return resolved

    def _validate_extension(self, path: Path):
        """验证文件扩展名"""
        if self.allowed_extensions:
            if path.suffix.lower() not in self.allowed_extensions:
                raise PermissionError(f"File type not allowed: {path.suffix}")

    def read_file(self, path: str) -> str:
        """读取文件内容"""
        file_path = self._validate_path(path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if not file_path.is_file():
            raise IsADirectoryError(f"Not a file: {path}")

        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    def write_file(self, path: str, content: str, create_dirs: bool = True):
        """写入文件内容"""
        file_path = self._validate_path(path)
        self._validate_extension(file_path)

        if create_dirs:
            file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        logger.debug(f"Wrote file: {path}")

    def append_file(self, path: str, content: str):
        """追加文件内容"""
        file_path = self._validate_path(path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        with open(file_path, "a", encoding="utf-8") as f:
            f.write(content)

    def delete_file(self, path: str):
        """删除文件"""
        file_path = self._validate_path(path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if file_path.is_dir():
            shutil.rmtree(file_path)
        else:
            file_path.unlink()

        logger.debug(f"Deleted: {path}")

    def list_directory(self, path: str, pattern: str = "*") -> List[FileInfo]:
        """列出目录内容"""
        dir_path = self._validate_path(path)

        if not dir_path.exists():
            raise FileNotFoundError(f"Directory not found: {path}")

        if not dir_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")

        results = []
        for item in dir_path.glob(pattern):
            stat = item.stat()
            results.append(
                FileInfo(
                    path=str(item),
                    name=item.name,
                    is_dir=item.is_dir(),
                    size=stat.st_size,
                    modified_time=stat.st_mtime,
                )
            )

        return results

    def exists(self, path: str) -> bool:
        """检查路径是否存在"""
        try:
            file_path = self._validate_path(path)
            return file_path.exists()
        except PermissionError:
            return False

    def is_file(self, path: str) -> bool:
        """检查是否为文件"""
        try:
            file_path = self._validate_path(path)
            return file_path.is_file()
        except PermissionError:
            return False

    def is_directory(self, path: str) -> bool:
        """检查是否为目录"""
        try:
            file_path = self._validate_path(path)
            return file_path.is_dir()
        except PermissionError:
            return False

    def create_directory(self, path: str):
        """创建目录"""
        dir_path = self._validate_path(path)
        dir_path.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Created directory: {path}")

    def copy(self, src: str, dst: str):
        """复制文件或目录"""
        src_path = self._validate_path(src)
        dst_path = self._validate_path(dst)

        if src_path.is_dir():
            shutil.copytree(src_path, dst_path)
        else:
            shutil.copy2(src_path, dst_path)

        logger.debug(f"Copied {src} to {dst}")

    def move(self, src: str, dst: str):
        """移动文件或目录"""
        src_path = self._validate_path(src)
        dst_path = self._validate_path(dst)

        shutil.move(str(src_path), str(dst_path))
        logger.debug(f"Moved {src} to {dst}")
