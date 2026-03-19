import asyncio
import schedule
import time
from datetime import datetime
from utils.content_generator import ContentGenerator
from utils.xiaohongshu_bot import XiaohongshuBot
from utils.logger import logger


class AutoPoster:
    """自动发布器（浏览器自动化）"""

    def __init__(self):
        self.content_generator = ContentGenerator()
        self.xhs_bot = None

    async def async_init(self):
        """异步初始化"""
        self.xhs_bot = XiaohongshuBot()
        await self.xhs_bot.start()

    async def async_close(self):
        """异步关闭"""
        if self.xhs_bot:
            await self.xhs_bot.close()

    async def generate_and_post(self, topic: str = None):
        """生成内容并发布"""
        logger.info("=" * 50)
        logger.info(f"开始执行自动发布任务 - {datetime.now()}")
        logger.info("=" * 50)

        try:
            # 1. 检查登录状态
            if not self.xhs_bot.is_logged_in:
                logger.info("需要登录...")
                success = await self.xhs_bot.login()
                if not success:
                    return False

            # 2. 生成内容
            await asyncio.sleep(1)
            post_data = self.content_generator.generate_post(topic)
            logger.info(f"生成标题: {post_data['title']}")

            # 3. 发布到小红书
            success = await self.xhs_bot.publish_post(post_data)

            if success:
                logger.info(f"✅ 发布成功！")
                return True
            else:
                logger.error(f"❌ 发布失败")
                return False

        except Exception as e:
            logger.error(f"任务执行出错: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    async def post_once(self, topic: str = None):
        """单次发布（用于测试）"""
        await self.async_init()
        result = await self.generate_and_post(topic)
        await self.async_close()
        return result

    async def start_scheduler(self):
        """启动定时任务"""
        await self.async_init()

        logger.info(f"自动发布器已启动，计划每天 {config.SCHEDULE_TIME} 发布")
        logger.info("按 Ctrl+C 停止程序")

        # 设置定时任务
        scheduled = False

        def scheduled_task():
            nonlocal scheduled
            scheduled = True

        schedule.every().day.at(config.SCHEDULE_TIME).do(scheduled_task)

        # 持续运行
        try:
            while True:
                schedule.run_pending()

                if scheduled:
                    scheduled = False
                    asyncio.create_task(self.generate_and_post())

                await asyncio.sleep(60)  # 每分钟检查一次

        except KeyboardInterrupt:
            logger.info("用户手动停止程序")
        finally:
            await self.async_close()


if __name__ == "__main__":
    import asyncio

    async def main():
        poster = AutoPoster()
        await poster.post_once("美好的一天")

    asyncio.run(main())
