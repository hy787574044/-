"""
增强版发布按钮查找功能
解决发布按钮查找失败的问题
"""
import asyncio
import logging
from typing import List, Optional
from playwright.async_api import Page, Locator

logger = logging.getLogger(__name__)

class EnhancedPublish:
    """增强版发布功能类"""

    def __init__(self, page: Page):
        self.page = page

    async def wait_and_find_publish_button(
        self,
        timeout: int = 30000,
        max_retries: int = 3,
        include_screenshot: bool = True
    ) -> Optional[Locator]:
        """
        查找并返回发布按钮

        Args:
            timeout: 单次查找超时时间（毫秒）
            max_retries: 最大重试次数
            include_screenshot: 是否在失败时保存截图

        Returns:
            发布按钮的Locator对象，如果未找到则返回None
        """
        # 发布按钮选择器的优先级顺序
        publish_selectors = [
            # 第一优先级：明确的发布按钮文本
            'button:has-text("发布")',
            'button:has-text("发布笔记")',
            'button:has-text("发布文章")',
            'button:has-text("发布内容")',

            # 第二优先级：导航按钮（通常发布流程会使用这些）
            'button:has-text("下一步")',
            'button:has-text("确定")',
            'button:has-text("完成")',
            'button:has-text("提交")',

            # 第三优先级：CSS类名
            '[class*="publish-btn"]',
            '[class*="submit-btn"]',
            '[class*="confirm-btn"]',
            '[class*="next-btn"]',
            '[class*="done-btn"]',
            '[class*="btn"] [class*="publish"]',
            '[class*="btn"] [class*="submit"]',
            '[class*="btn"] [class*="confirm"]',

            # 第四优先级：通用发布相关类名
            '[class*="publish"]',
            '[class*="submit"]',
            '[class*="confirm"]',
            '[class*="next"]',
            '[class*="done"]',

            # 第五优先级：data-testid
            '[data-testid*="publish"]',
            '[data-testid*="submit"]',
            '[data-testid*="confirm"]',
            '[data-testid*="next"]',
            '[data-testid*="done"]',

            # 第六优先级：XPath（最后的兜底方案）
            '//button[contains(text(), "发布") or contains(text(), "提交") or contains(text(), "确认")]',
            '//a[contains(text(), "发布") or contains(text(), "提交") or contains(text(), "确认")]',
        ]

        for attempt in range(max_retries):
            try:
                logger.info(f"第 {attempt + 1}/{max_retries} 次尝试查找发布按钮...")

                # 等待页面稳定
                await asyncio.sleep(3)
                await self.page.wait_for_load_state('networkidle', timeout=10000)

                # 滚动到页面底部并等待
                await self._scroll_to_bottom()

                # 按优先级尝试查找
                for selector_index, selector in enumerate(publish_selectors):
                    try:
                        logger.debug(f"尝试选择器 {selector_index + 1}/{len(publish_selectors)}: {selector}")

                        # 查找元素
                        element = await self.page.wait_for_selector(selector, timeout=5000)

                        if element:
                            # 检查元素是否可见
                            if await element.is_visible():
                                # 检查元素是否在视图中
                                if await self._is_element_in_viewport(element):
                                    # 获取按钮文本并验证
                                    button_text = await element.text_content()
                                    if button_text and self._is_valid_publish_button(button_text):
                                        logger.info(f"✅ 找到发布按钮: '{button_text}' (选择器: {selector})")
                                        return element
                                    else:
                                        logger.warning(f"找到元素但文本无效: '{button_text}'")
                                else:
                                    logger.debug("元素找到但不在视图中，滚动到元素")
                                    await element.scroll_into_view_if_needed()
                                    await asyncio.sleep(1)
                                    # 再次检查
                                    if await element.is_visible():
                                        return element
                            else:
                                logger.debug("元素找到但不可见")

                    except Exception as e:
                        logger.debug(f"选择器失败: {selector}, 错误: {str(e)}")
                        continue

                # 如果所有选择器都失败，保存截图调试
                if include_screenshot and attempt == max_retries - 1:
                    await self._save_debug_screenshot(f"publish_button_fail_attempt_{attempt + 1}")

                # 重试前等待
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
                    # 再次滚动页面
                    await self._scroll_to_bottom()

            except Exception as e:
                logger.error(f"查找发布按钮时出错: {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)
                    continue
                else:
                    if include_screenshot:
                        await self._save_debug_screenshot("publish_button_error")
                    return None

        logger.error(f"经过 {max_retries} 次尝试后仍未找到发布按钮")
        return None

    async def _scroll_to_bottom(self, times: int = 3):
        """滚动到页面底部"""
        for i in range(times):
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)
            # 滚动到顶部再到底部，确保所有懒加载元素都加载
            if i == 0:
                await self.page.evaluate('window.scrollTo(0, 0)')
                await asyncio.sleep(0.5)

    async def _is_element_in_viewport(self, element: Locator) -> bool:
        """检查元素是否在视图中"""
        try:
            return await element.is_visible()
        except:
            return False

    def _is_valid_publish_button(self, text: str) -> bool:
        """判断是否为有效的发布按钮"""
        # 排除这些文本
        invalid_texts = [
            "创作中心", "编辑", "查看详情", "查看更多", "加载更多",
            "返回", "取消", "关闭", "删除", "举报", "分享",
            "点赞", "收藏", "评论", "关注", "私信",
            "首页", "发现", "通知", "消息", "个人中心"
        ]

        text = text.strip()
        return (
            len(text) > 0 and
            text not in invalid_texts and
            (
                "发布" in text or
                "提交" in text or
                "确认" in text or
                "完成" in text or
                "下一步" in text or
                "确定" in text
            )
        )

    async def _save_debug_screenshot(self, filename_prefix: str):
        """保存调试截图"""
        try:
            import os
            from pathlib import Path

            # 创建截图目录
            screenshot_dir = Path("logs/screenshots")
            screenshot_dir.mkdir(parents=True, exist_ok=True)

            # 生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{filename_prefix}_{timestamp}.png"
            screenshot_path = screenshot_dir / filename

            # 保存截图
            await self.page.screenshot(path=str(screenshot_path))
            logger.info(f"已保存调试截图: {screenshot_path}")

            # 保存页面HTML
            html_path = screenshot_dir / f"{filename_prefix}_{timestamp}.html"
            html_content = await self.page.content()
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            logger.info(f"已保存页面HTML: {html_path}")

            # 收集页面信息
            try:
                # 获取页面所有按钮
                buttons = await self.page.query_selector_all('button')
                button_info = []
                for i, btn in enumerate(buttons):
                    try:
                        text = await btn.text_content()
                        visible = await btn.is_visible()
                        btn_info = f"按钮{i+1}: '{text}' - 可见: {visible}"
                        button_info.append(btn_info)
                    except:
                        button_info.append(f"按钮{i+1}: 无法获取信息")

                # 保存按钮信息
                info_path = screenshot_dir / f"{filename_prefix}_{timestamp}_buttons.txt"
                with open(info_path, 'w', encoding='utf-8') as f:
                    f.write(f"页面按钮信息 ({timestamp}):\n")
                    f.write("=" * 50 + "\n")
                    for info in button_info:
                        f.write(info + "\n")
                    f.write("\n")
                    f.write("当前URL: " + self.page.url + "\n")
                    f.write("页面标题: " + await self.page.title() + "\n")

                logger.info(f"已保存按钮信息: {info_path}")

            except Exception as e:
                logger.error(f"收集页面信息失败: {str(e)}")

        except Exception as e:
            logger.error(f"保存调试信息失败: {str(e)}")


# 使用示例
async def example_usage():
    """使用示例"""
    # 假设已经有一个page对象
    # page = await browser.new_page()

    enhanced_publish = EnhancedPublish(page)

    # 查找发布按钮
    publish_button = await enhanced_publish.wait_and_find_publish_button(
        timeout=30000,
        max_retries=3
    )

    if publish_button:
        # 找到按钮，执行点击
        await publish_button.scroll_into_view_if_needed()
        await asyncio.sleep(1)  # 等待1秒确保稳定
        await publish_button.click()
        logger.info("成功点击发布按钮")
    else:
        logger.error("未找到发布按钮")