"""
浏览器会话管理
提供 Playwright 浏览器会话
"""

import os
from typing import Optional
from dataclasses import dataclass, field
from datetime import datetime

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logger import logger


@dataclass
class BrowserSession:
    """
    浏览器会话
    管理一个 Playwright 浏览器实例
    """

    id: str
    headless: bool = True
    created_at: datetime = field(default_factory=datetime.now)

    _playwright: Optional[object] = field(default=None, repr=False)
    _browser: Optional[object] = field(default=None, repr=False)
    _page: Optional[object] = field(default=None, repr=False)

    async def start(self):
        """启动浏览器会话"""
        if self._browser is not None:
            return

        try:
            from playwright.async_api import async_playwright

            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless
            )
            self._page = await self._browser.new_page()

            logger.info(f"Started browser session: {self.id}")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise

    async def goto(self, url: str, wait_until: str = "domcontentloaded") -> dict:
        """导航到指定 URL"""
        if not self._page:
            await self.start()

        response = await self._page.goto(url, wait_until=wait_until)
        title = await self._page.title()

        return {
            "url": url,
            "title": title,
            "status": response.status if response else None,
        }

    async def get_content(self) -> str:
        """获取页面内容"""
        if not self._page:
            return ""

        return await self._page.content()

    async def get_text(self) -> str:
        """获取页面纯文本"""
        if not self._page:
            return ""

        return await self._page.inner_text("body")

    async def screenshot(self, path: Optional[str] = None) -> bytes:
        """截取屏幕截图"""
        if not self._page:
            await self.start()

        screenshot_bytes = await self._page.screenshot(path=path)
        return screenshot_bytes

    async def click(self, selector: str):
        """点击元素"""
        if not self._page:
            await self.start()

        await self._page.click(selector)

    async def fill(self, selector: str, text: str):
        """填充输入框"""
        if not self._page:
            await self.start()

        await self._page.fill(selector, text)

    async def evaluate(self, expression: str) -> any:
        """执行 JavaScript"""
        if not self._page:
            await self.start()

        return await self._page.evaluate(expression)

    async def close(self):
        """关闭浏览器会话"""
        if self._browser:
            await self._browser.close()
            self._browser = None
            self._page = None

        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

        logger.info(f"Closed browser session: {self.id}")
