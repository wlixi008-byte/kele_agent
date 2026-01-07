"""
日志工具模块
提供统一的日志记录功能
"""

import logging
import sys
from typing import Optional


def setup_logger(
    name: str = "kele_agent",
    level: int = logging.INFO,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    设置并返回日志记录器

    Args:
        name: 日志记录器名称
        level: 日志级别
        format_string: 日志格式字符串

    Returns:
        配置好的日志记录器
    """
    if format_string is None:
        format_string = (
            "[%(asctime)s] %(levelname)s [%(name)s.%(funcName)s:%(lineno)d] %(message)s"
        )

    logger = logging.getLogger(name)

    # 避免重复添加处理器
    if not logger.handlers:
        logger.setLevel(level)

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # 格式化器
        formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M:%S")
        console_handler.setFormatter(formatter)

        logger.addHandler(console_handler)

    return logger


# 全局日志记录器实例
logger = setup_logger()


class LoggerAdapter:
    """日志适配器，提供更便捷的日志方法"""

    def __init__(self, logger_instance: logging.Logger):
        self._logger = logger_instance

    def debug(self, message: str, *args, **kwargs):
        self._logger.debug(message, *args, **kwargs)

    def info(self, message: str, *args, **kwargs):
        self._logger.info(message, *args, **kwargs)

    def warning(self, message: str, *args, **kwargs):
        self._logger.warning(message, *args, **kwargs)

    def error(self, message: str, *args, **kwargs):
        self._logger.error(message, *args, **kwargs)

    def critical(self, message: str, *args, **kwargs):
        self._logger.critical(message, *args, **kwargs)

    def exception(self, message: str, *args, **kwargs):
        self._logger.exception(message, *args, **kwargs)


# 导出适配器实例
log = LoggerAdapter(logger)
