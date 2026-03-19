#!/usr/bin/env python3
"""
小红书自动发布工具（浏览器自动化）
模拟真人操作网页版发布文章
"""

import asyncio
import argparse
from auto_poster import AutoPoster
from config import config
from utils.logger import logger


async def run_once(topic: str = None):
    """单次发布（完全自动化）"""
    poster = AutoPoster()
    return await poster.post_once(topic)


async def run_test():
    """测试模式"""
    poster = AutoPoster()
    await poster.async_init()

    logger.info("=" * 50)
    logger.info("🧪 测试模式")
    logger.info("=" * 50)
    logger.info(f"浏览器类型: {config.BROWSER_TYPE}")
    logger.info(f"无头模式: {'是' if config.HEADLESS else '否'}")
    logger.info(f"浏览器界面: {'隐藏' if config.HEADLESS else '可见'}")
    logger.info("=" * 50)

    try:
        # 打开小红书首页
        logger.info("📖 打开小红书首页...")
        await poster.xhs_bot.page.goto("https://www.xiaohongshu.com/explore")
        await asyncio.sleep(3)

        # 保存截图
        await poster.xhs_bot.save_screenshot("test_homepage.png")
        logger.info("✅ 测试完成！")

    except Exception as e:
        logger.error(f"测试失败: {e}")
    finally:
        await poster.async_close()


async def run_auto():
    """定时自动发布模式"""
    poster = AutoPoster()
    await poster.start_scheduler()


def main():
    parser = argparse.ArgumentParser(description="小红书自动发布工具（浏览器自动化）")
    parser.add_argument(
        "--mode",
        choices=["auto", "once", "test", "login"],
        default="once",
        help="运行模式: auto(定时自动), once(发布一次), test(测试浏览器), login(仅登录)"
    )
    parser.add_argument(
        "--topic",
        type=str,
        help="指定发布主题（可选）"
    )

    args = parser.parse_args()

    if args.mode == "auto":
        asyncio.run(run_auto())
    elif args.mode == "once":
        success = asyncio.run(run_once(args.topic))
        exit(0 if success else 1)
    elif args.mode == "test":
        asyncio.run(run_test())
    elif args.mode == "login":
        logger.info("请使用 --mode once 进行首次登录")


if __name__ == "__main__":
    main()
