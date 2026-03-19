#!/usr/bin/env python3
"""
包含图片生成的小红书发布脚本
"""

import asyncio
import random
import string
from PIL import Image, ImageDraw, ImageFont
import textwrap
from playwright.async_api import async_playwright
from utils.logger import logger

async def generate_image(text: str, output_path: str = "post_image.png"):
    """生成与文章内容相关的图片"""
    logger.info("生成文章配图...")

    # 创建空白图片
    width, height = 800, 600
    img = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # 添加背景色
    colors = [(255, 182, 193), (173, 216, 230), (144, 238, 144), (255, 218, 185), (221, 160, 221)]
    bg_color = random.choice(colors)
    draw.rectangle([(0, 0), (width, height)], fill=bg_color)

    # 添加装饰元素
    draw.rectangle([(20, 20), (width-20, height-20)], outline=(100, 100, 100), width=2)

    # 添加标题
    try:
        font = ImageFont.truetype("arial.ttf", 36)
    except:
        font = ImageFont.load_default()

    # 自动换行
    lines = textwrap.wrap(text, width=30)
    y_text = 80
    for line in lines:
        draw.text((40, y_text), line, font=font, fill=(50, 50, 50))
        y_text += 45

    # 添加装饰线
    draw.line([(40, y_text+20), (width-40, y_text+20)], fill=(100, 100, 100), width=2)

    # 保存图片
    img.save(output_path)
    logger.info(f"✅ 图片已生成: {output_path}")

    return output_path

async def publish_with_image():
    """包含图片的小红书发布流程"""
    logger.info("开始带图片的发布流程...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox'
            ]
        )

        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        page = await context.new_page()

        try:
            # 打开小红书
            logger.info("打开小红书...")
            await page.goto("https://www.xiaohongshu.com")
            await page.wait_for_load_state('networkidle')
            logger.info("小红书页面加载完成")

            # 等待用户手动登录
            logger.info("=" * 50)
            logger.info("📝 请手动完成以下步骤：")
            logger.info("1. 在浏览器中完成小红书登录")
            logger.info("2. 登录成功后，按回车键继续")
            logger.info("=" * 50)

            # 等待用户操作
            logger.info("等待用户登录...")
            while True:
                try:
                    # 检查是否已登录
                    if await page.query_selector('.user-avatar'):
                        logger.info("✅ 检测到已登录状态")
                        break
                    await asyncio.sleep(2)
                except:
                    await asyncio.sleep(2)

            # 检查是否已登录
            if await page.query_selector('.user-avatar'):
                logger.info("✅ 检测到已登录状态")
            else:
                logger.error("❌ 未检测到登录状态")
                return False

            # 生成文章内容
            title = "生产发布测试 ✨"
            content = "今天分享一些关于生产发布测试的感悟和体验～\n\n生活就像一场旅行，每一步都值得珍惜。在这个快节奏的时代，我们常常忽略了身边的小美好。让我们一起慢下来，感受生活的美好，记录每一个精彩的瞬间。\n\n无论是工作还是生活，保持积极的心态总是最重要的。希望今天的分享能给带来一些启发和正能量！"

            # 生成图片
            image_path = await generate_image(title, "post_image.png")

            # 打开发布页面
            logger.info("打开发布页面...")
            await page.goto("https://www.xiaohongshu.com")
            await page.wait_for_load_state('networkidle')

            # 点击发布按钮
            logger.info("查找发布按钮...")
            publish_btn = await page.wait_for_selector('button:has-text("发布"), a:has-text("发布")')
            await publish_btn.click()
            logger.info("点击发布按钮")

            # 等待发布页面加载
            logger.info("等待发布页面加载...")
            await asyncio.sleep(10)

            # 填写标题
            logger.info("填写标题...")
            title_input = await page.wait_for_selector('[placeholder*="标题"]')
            await title_input.fill(title)
            logger.info("标题填写完成")

            # 填写内容
            logger.info("填写内容...")
            content_input = await page.wait_for_selector('[placeholder*="内容"]')
            await content_input.fill(content)
            logger.info("内容填写完成")

            # 上传图片
            logger.info("上传图片...")
            file_input = await page.wait_for_selector('input[type="file"]')
            await file_input.set_input_files(image_path)
            logger.info("图片上传完成")

            # 滚动查找发布按钮
            logger.info("滚动查找发布按钮...")
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(2)

            # 点击发布按钮
            logger.info("查找发布按钮...")
            publish_btn = await page.wait_for_selector('button:has-text("发布"), button:has-text("发布笔记")')
            await publish_btn.click()
            logger.info("点击发布按钮")

            # 等待发布完成
            logger.info("等待发布完成...")
            await asyncio.sleep(30)

            logger.info("✅ 带图片的生产发布完成！")
            return True

        except Exception as e:
            logger.error(f"发布过程中出错: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False
        finally:
            await browser.close()
            logger.info("浏览器已关闭")

if __name__ == "__main__":
    asyncio.run(publish_with_image())