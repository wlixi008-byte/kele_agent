"""
浏览器工具
提供网页访问和自动化功能
"""

import os
from typing import Optional

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import BaseTool, ToolResult
from utils.logger import logger


class WebSearchTool(BaseTool):
    """网页搜索工具"""

    def __init__(self):
        super().__init__()
        self._name = "WebSearch"
        self._description = "在网络上搜索信息。返回搜索结果摘要。"
        self._parameters = {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索查询"},
                "time_limit": {
                    "type": "string",
                    "description": "时间限制 (可选): d (一天内), w (一周内), m (一月内), y (一年内)",
                    "enum": ["d", "w", "m", "y"],
                },
            },
            "required": ["query"],
        }

    async def execute(
        self, query: str, time_limit: Optional[str] = None, **kwargs
    ) -> ToolResult:
        try:
            import aiohttp
            from bs4 import BeautifulSoup

            # 使用 DuckDuckGo HTML 版本（无需 API）
            url = f"https://html.duckduckgo.com/html/?q={query}"

            # 添加时间限制参数
            if time_limit and time_limit in ["d", "w", "m", "y"]:
                url += f"&df={time_limit}"

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        return ToolResult(
                            success=False,
                            output="",
                            error=f"Search failed with status {response.status}",
                        )

                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    results = []
                    for result in soup.select(".result")[:5]:
                        title_elem = result.select_one(".result__title")
                        snippet_elem = result.select_one(".result__snippet")

                        if title_elem and snippet_elem:
                            title = title_elem.get_text(strip=True)
                            snippet = snippet_elem.get_text(strip=True)
                            results.append(f"**{title}**\n{snippet}\n")

                    if not results:
                        return ToolResult(
                            success=True,
                            output="No results found",
                            metadata={"query": query},
                        )

                    return ToolResult(
                        success=True,
                        output="\n".join(results),
                        metadata={"query": query, "count": len(results)},
                    )

        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return ToolResult(success=False, output="", error=str(e))


class FetchURLTool(BaseTool):
    """获取网页内容工具"""

    def __init__(self):
        super().__init__()
        self._name = "FetchURL"
        self._description = "获取指定 URL 的网页内容（文本格式）。"
        self._parameters = {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "要获取的 URL"},
                "max_length": {
                    "type": "integer",
                    "description": "返回内容的最大长度（可选）",
                },
            },
            "required": ["url"],
        }

    async def execute(
        self, url: str, max_length: Optional[int] = 10000, **kwargs
    ) -> ToolResult:
        try:
            import aiohttp
            from bs4 import BeautifulSoup

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=30) as response:
                    if response.status != 200:
                        return ToolResult(
                            success=False,
                            output="",
                            error=f"Request failed with status {response.status}",
                        )

                    html = await response.text()
                    soup = BeautifulSoup(html, "html.parser")

                    # 移除脚本和样式
                    for tag in soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()

                    # 获取文本内容
                    text = soup.get_text(separator="\n", strip=True)

                    # 限制长度
                    if max_length and len(text) > max_length:
                        text = text[:max_length] + "\n...[内容已截断]"

                    return ToolResult(
                        success=True,
                        output=text,
                        metadata={"url": url, "length": len(text)},
                    )

        except Exception as e:
            logger.error(f"URL fetch failed: {e}")
            return ToolResult(success=False, output="", error=str(e))


class BrowserTool(BaseTool):
    """浏览器自动化工具（使用 Playwright）"""

    def __init__(self):
        super().__init__()
        self._name = "Browser"
        self._description = "使用浏览器访问网页并执行操作。支持截图、点击、输入等。"
        self._parameters = {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "description": "操作类型: goto, screenshot, click, type, scroll",
                    "enum": ["goto", "screenshot", "click", "type", "scroll"],
                },
                "url": {
                    "type": "string",
                    "description": "要访问的 URL（goto 操作需要）",
                },
                "selector": {
                    "type": "string",
                    "description": "CSS 选择器（click/type 操作需要）",
                },
                "text": {
                    "type": "string",
                    "description": "要输入的文本（type 操作需要）",
                },
            },
            "required": ["action"],
        }
        self._browser = None
        self._page = None

    async def _ensure_browser(self):
        """确保浏览器已启动"""
        if self._browser is None:
            try:
                from playwright.async_api import async_playwright

                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(headless=True)
                self._page = await self._browser.new_page()
            except Exception as e:
                raise Exception(f"Failed to start browser: {e}")

    async def execute(
        self,
        action: str,
        url: Optional[str] = None,
        selector: Optional[str] = None,
        text: Optional[str] = None,
        **kwargs,
    ) -> ToolResult:
        try:
            await self._ensure_browser()

            if action == "goto":
                if not url:
                    return ToolResult(
                        success=False, output="", error="URL required for goto action"
                    )
                await self._page.goto(url, wait_until="domcontentloaded")
                title = await self._page.title()
                return ToolResult(
                    success=True,
                    output=f"Navigated to {url}\nTitle: {title}",
                    metadata={"url": url, "title": title},
                )

            elif action == "screenshot":
                screenshot = await self._page.screenshot()
                # 保存到临时文件
                import tempfile

                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                    f.write(screenshot)
                    path = f.name
                return ToolResult(
                    success=True,
                    output=f"Screenshot saved to {path}",
                    metadata={"path": path},
                )

            elif action == "click":
                if not selector:
                    return ToolResult(
                        success=False,
                        output="",
                        error="Selector required for click action",
                    )
                await self._page.click(selector)
                return ToolResult(success=True, output=f"Clicked on {selector}")

            elif action == "type":
                if not selector or not text:
                    return ToolResult(
                        success=False,
                        output="",
                        error="Selector and text required for type action",
                    )
                await self._page.fill(selector, text)
                return ToolResult(
                    success=True, output=f"Typed '{text}' into {selector}"
                )

            elif action == "scroll":
                await self._page.evaluate("window.scrollBy(0, 500)")
                return ToolResult(success=True, output="Scrolled down")

            else:
                return ToolResult(
                    success=False, output="", error=f"Unknown action: {action}"
                )

        except Exception as e:
            logger.error(f"Browser action failed: {e}")
            return ToolResult(success=False, output="", error=str(e))

    async def close(self):
        """关闭浏览器"""
        if self._browser:
            await self._browser.close()
            await self._playwright.stop()
            self._browser = None
            self._page = None
