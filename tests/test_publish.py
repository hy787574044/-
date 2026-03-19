import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from auto_poster import AutoPoster
from utils.xiaohongshu_bot import XiaohongshuBot
from utils.content_generator import ContentGenerator
from utils.logger import logger


@pytest.fixture
def mock_page():
    """模拟Page对象"""
    page = Mock()
    page.goto = AsyncMock()
    page.wait_for_selector = AsyncMock()
    page.query_selector = AsyncMock()
    page.fill = AsyncMock()
    page.click = AsyncMock()
    page.keyboard = Mock()
    page.keyboard.press = Mock()
    page.screenshot = AsyncMock()
    page.url = "https://www.xiaohongshu.com"
    return page


@pytest.fixture
def mock_browser_context(mock_page):
    """模拟BrowserContext对象"""
    context = Mock()
    context.new_page = AsyncMock(return_value=mock_page)
    return context


@pytest.fixture
def mock_browser(mock_browser_context):
    """模拟Browser对象"""
    browser = Mock()
    browser.new_context = AsyncMock(return_value=mock_browser_context)
    return browser


@pytest.fixture
def mock_playwright(mock_browser):
    """模拟Playwright对象"""
    playwright = Mock()
    playwright.chromium = Mock()
    playwright.chromium.launch = AsyncMock(return_value=mock_browser)
    return playwright


@pytest.fixture
def mock_xhs_bot(mock_playwright, mock_page):
    """模拟XiaohongshuBot对象"""
    bot = XiaohongshuBot()
    bot.playwright = mock_playwright
    bot.browser = mock_browser
    bot.context = mock_browser_context
    bot.page = mock_page
    bot.is_logged_in = False
    return bot


@pytest.fixture
def mock_content_generator():
    """模拟ContentGenerator对象"""
    generator = Mock()
    generator.generate_post = Mock(return_value={
        "title": "测试标题",
        "content": "测试内容",
        "tags": ["测试", "标签"],
        "image": "test_image.jpg"
    })
    return generator


@pytest.fixture
def auto_poster(mock_xhs_bot, mock_content_generator):
    """模拟AutoPoster对象"""
    poster = AutoPoster()
    poster.xhs_bot = mock_xhs_bot
    poster.content_generator = mock_content_generator
    return poster


class TestXiaohongshuBot:
    """XiaohongshuBot测试类"""

    async def test_start_browser(self, mock_playwright, mock_browser, mock_browser_context, mock_page):
        """测试浏览器启动"""
        bot = XiaohongshuBot()
        await bot.start()

        # 验证方法调用
        mock_playwright.chromium.launch.assert_called_once()
        mock_browser.new_context.assert_called_once()
        mock_browser_context.new_page.assert_called_once()

    async def test_login_check(self, mock_xhs_bot):
        """测试登录状态检查"""
        # 模拟已登录状态
        mock_xhs_bot.is_logged_in = True
        result = await mock_xhs_bot._check_login_status()
        assert result is True

        # 模拟未登录状态
        mock_xhs_bot.is_logged_in = False
        result = await mock_xhs_bot._check_login_status()
        assert result is False

    async def test_upload_media(self, mock_xhs_bot):
        """测试媒体上传"""
        # 模拟成功上传
        mock_xhs_bot.page.wait_for_selector = AsyncMock(return_value=Mock())
        mock_xhs_bot.page.query_selector = AsyncMock(return_value=Mock())
        mock_xhs_bot.page.wait_for_selector = AsyncMock(return_value=Mock())

        result = await mock_xhs_bot.upload_media("test.jpg", "image")
        assert result is True

    async def test_publish_post(self, mock_xhs_bot):
        """测试发布笔记"""
        # 模拟成功发布
        mock_xhs_bot.is_logged_in = True
        mock_xhs_bot.page.goto = AsyncMock()
        mock_xhs_bot.page.wait_for_selector = AsyncMock(return_value=Mock())
        mock_xhs_bot.page.click = AsyncMock()
        mock_xhs_bot.page.wait_for_selector = AsyncMock(return_value=Mock())
        mock_xhs_bot.page.fill = AsyncMock()
        mock_xhs_bot.page.query_selector = AsyncMock(return_value=Mock())
        mock_xhs_bot.page.keyboard = Mock()
        mock_xhs_bot.page.keyboard.press = Mock()
        mock_xhs_bot.page.scroll_into_view_if_needed = AsyncMock()
        mock_xhs_bot.page.click = AsyncMock()

        post_data = {
            "title": "测试标题",
            "content": "测试内容",
            "tags": ["测试", "标签"],
            "image": "test_image.jpg"
        }

        result = await mock_xhs_bot.publish_post(post_data)
        assert result is True


class TestAutoPoster:
    """AutoPoster测试类"""

    async def test_generate_and_post(self, auto_poster):
        """测试生成并发布"""
        # 模拟登录成功
        auto_poster.xhs_bot.is_logged_in = True
        auto_poster.xhs_bot.login = AsyncMock(return_value=True)

        # 模拟发布成功
        auto_poster.xhs_bot.publish_post = AsyncMock(return_value=True)

        result = await auto_poster.generate_and_post()
        assert result is True

    async def test_post_once(self, auto_poster):
        """测试单次发布"""
        # 模拟登录成功
        auto_poster.xhs_bot.is_logged_in = True
        auto_poster.xhs_bot.login = AsyncMock(return_value=True)

        # 模拟发布成功
        auto_poster.xhs_bot.publish_post = AsyncMock(return_value=True)
        auto_poster.xhs_bot.close = AsyncMock()

        result = await auto_poster.post_once()
        assert result is True


if __name__ == "__main__":
    pytest.main([__file__])