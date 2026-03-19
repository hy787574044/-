#!/usr/bin/env python3
"""
发布"不对劲文学"系列文章到小红书
支持隐私发布模式
"""

import asyncio
import json
import os
from pathlib import Path
from datetime import datetime

# 添加项目路径
import sys
sys.path.insert(0, str(Path(__file__).parent))

from utils.xiaohongshu_bot import XiaohongshuBot
from utils.logger import logger


# 文章数据
ARTICLES = [
    {
        "day": 1,
        "title": "我感觉我的工资有点不对劲...",
        "content": """每个月发工资那天，我都会盯着工资条看很久。

不是在数钱，是在确认一个事实：
这个数字，和我签合同的时候说的，好像不太一样。

然后我去问HR，HR说："那是税前，要扣五险一金。"
我说好的，然后第二年涨薪，涨了500。
HR说："恭喜你，涨薪10%！"
我算了算，500除以我每个月加的班...
每个加班时长价值约等于一杯奶茶。

而且我发现自己有个奇怪的能力：
明明每天工作8小时，但我感觉过了80个小时。
这时间压缩技术，诺贝尔物理学奖应该给我颁奖。

最不对劲的是：
我明知道工资不对劲，但我还是每天准时打卡。
可能...不对劲的不是工资，是我吧。""",
        "tags": ["不对劲文学", "打工人的日常", "工资", "职场", "细思极恐"],
    },
    {
        "day": 2,
        "title": "我感觉我们部门的KPI有点不对劲...",
        "content": """领导说今年KPI要翻倍。
我问："人呢？预算呢？资源呢？"
领导说："你的潜力是无限的。"

我突然悟了。
原来我是个隐藏的超级英雄。
但我从来没发现我的超能力是什么。
可能是"无中生有"？

最不对劲的是，我发现了一个规律：
每次开会，领导说的"目标"和"你来说说想法"之间，
隔着整整一个太平洋的距离。
他负责画饼，我负责和面。

还有更细思极恐的：
去年完成率120%，今年KPI涨了50%。
明年再完成120%...
这个饼，会不会有一天比地球还大？

我突然觉得不对劲。
不对劲的可能不是KPI，是我的打工命。""",
        "tags": ["不对劲文学", "KPI", "职场生存指南", "打工人", "职场内卷"],
    },
    {
        "day": 3,
        "title": "我感觉我的同事有点不对劲...",
        "content": """公司有个同事，每天准时下班。
不加班，不应酬，不内卷。
但我发现他年年绩效都是A。

我开始暗中观察。

他开会永远坐最后一排，但每次发言都精准踩中领导痛点。
他从不第一个交作业，但每次都卡着截止日期交得完美无缺。
他群里从不抢红包，但领导生日他送的手工礼物让全公司感动。

我悟了。
他不卷，他在钓鱼。
鱼是我们这些疯狂加班的人。

最细思极恐的是：
我发现他工位上贴着一张便利贴，
写着："工作是工作，生活是生活"。
但他的生活好像比我精彩十倍。

我突然觉得不对劲。
难道我们一直以来的加班，
其实是在帮他做业绩？""",
        "tags": ["不对劲文学", "职场高手", "摸鱼", "同事", "细思极恐"],
    },
    {
        "day": 4,
        "title": "我感觉请假这件事有点不对劲...",
        "content": """我算了一下，今年我请了3天病假。
申请的时候，我写了整整300字的小作文。
解释我为什么生病、生病多么不可避免、
生病期间工作如何安排、手机24小时保持畅通。

然后我发现了一个不对劲的事实：

我请假比不请假还累。
生病要躺在家里回工作群消息。
请假的负罪感比生病的痛苦还大。

最细思极恐的是，
我在群里说"今天身体不适"，
领导回了一个"注意身体"。
但我知道他内心OS是：
"这个时候生病，项目进度怎么办？"

然后我躺在床上，
一边发烧一边改PPT。
突然觉得：
请假，是不是只是换了个地方加班？

不对劲。
真的很不对劲。""",
        "tags": ["不对劲文学", "请假", "职场心累", "打工人", "带病工作"],
    },
    {
        "day": 5,
        "title": "我感觉我们公司的会有点不对劲...",
        "content": """我发现一个神奇的定律：

两小时的会，有用的话不超过5分钟。
而这5分钟，出现在会议最后。

前面的1小时55分钟，
是领导在讲"大环境不好大家要珍惜"、
"年轻人要多学习"、
"机会是留给有准备的人的"。

然后最后5分钟：
"这个项目下周三交。"

最不对劲的是，
我观察了三个月，每次都是这样。
就像一场魔术表演，
前面全是铺垫，真正的目的藏在最后一秒。

细思极恐的是：
我一个月参加20小时会，
真正有价值的只有100分钟。
剩下的1100分钟，
我在听领导念心灵鸡汤。

我突然觉得不对劲。
这些会，是不是就是为了让我没时间干活？""",
        "tags": ["不对劲文学", "开会", "职场时间管理", "无效会议", "打工人"],
    },
    {
        "day": 6,
        "title": "我感觉加班这件事有点不对劲...",
        "content": """我们公司有个奇怪的规律：

白天9点到6点，大家都在开会、回邮件、
被各种"很快就好"的审批卡住。

真正的"工作时间"从晚上7点开始。
然后加班到10点，做白天应该做的事。

我发现最不对劲的是：
加班最多的那个月，我效率反而最低。
因为我白天不着急，反正晚上要加班。
这叫什么？自己卷自己。

还有更细思极恐的：
领导说"辛苦了，早点回去休息"。
但每次升职加薪的人，
都是那些"刚好领导走的时候还在"的人。

我突然悟了一个道理：
加班可能不是在赶进度，
而是在演一场"我很努力"的戏。

观众是领导。
票价是我的肝。""",
        "tags": ["不对劲文学", "加班", "职场内卷", "打工人", "熬夜"],
    },
    {
        "day": 7,
        "title": "我感觉离职这件事有点不对劲...",
        "content": """公司有个同事提了离职。
领导挽留了三天，最后同意了。

然后神奇的事情发生了：
他临走前的最后一周，
领导请他吃饭、送他礼物、
在群里发"感谢你的付出"。

我仔细回想了一下：
他入职三年，这是我第一次看到领导对他这么好。

最不对劲的是，
我发现了一个规律：
在职的人，永远不如要走的人待遇高。
跳槽涨薪比内部调薪快。
离职时的尊重比平日多。

细思极恐：
难道在公司眼里，
只有要失去的东西才是珍贵的？

我突然有点想递离职信了。
不是真的要走。
就是想体验一下"被珍惜"的感觉。

不对劲，真的不对劲。""",
        "tags": ["不对劲文学", "离职", "职场真相", "打工人", "细思极恐"],
    },
]


def get_images_for_day(day: int) -> list:
    """获取指定天数文章的图片路径"""
    images_dir = Path(__file__).parent / "data" / "images"
    images = sorted(images_dir.glob(f"day_{day}_card_*.png"))
    return [str(img) for img in images]


async def publish_article(bot: XiaohongshuBot, article: dict, private: bool = True) -> bool:
    """发布单篇文章"""
    logger.info(f"\n{'='*50}")
    logger.info(f"发布 Day {article['day']}: {article['title']}")
    logger.info(f"{'='*50}")

    # 获取图片
    images = get_images_for_day(article['day'])
    if not images:
        logger.warning(f"Day {article['day']} 没有找到图片，跳过")
        return False

    logger.info(f"找到 {len(images)} 张图片")

    # 构建发布数据
    post_data = {
        "title": article['title'],
        "content": article['content'],
        "tags": article['tags'],
        "images": images,
        "private": private  # 隐私发布
    }

    try:
        # 调用发布流程
        success = await bot.publish_with_images(post_data)
        if success:
            logger.info(f"Day {article['day']} 发布成功！")
        else:
            logger.error(f"Day {article['day']} 发布失败")
        return success
    except Exception as e:
        logger.error(f"发布过程出错: {e}")
        return False


async def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="发布不对劲文学系列到小红书")
    parser.add_argument("--day", type=int, help="发布指定天数的内容 (1-7)")
    parser.add_argument("--all", action="store_true", help="发布全部7天内容")
    parser.add_argument("--public", action="store_true", help="公开发布（默认隐私）")
    parser.add_argument("--dry-run", action="store_true", help="模拟运行，不实际发布")

    args = parser.parse_args()

    private = not args.public

    logger.info("=" * 50)
    logger.info("小红书自动发布 - 不对劲文学系列")
    logger.info("=" * 50)
    logger.info(f"发布模式: {'隐私发布' if private else '公开发布'}")

    if args.dry_run:
        logger.info("【模拟运行模式】不会实际发布")

    # 确定要发布的文章
    if args.day:
        articles_to_publish = [a for a in ARTICLES if a['day'] == args.day]
        if not articles_to_publish:
            logger.error(f"未找到 Day {args.day} 的文章")
            return
    elif args.all:
        articles_to_publish = ARTICLES
    else:
        # 默认发布第一天
        articles_to_publish = [ARTICLES[0]]

    logger.info(f"准备发布 {len(articles_to_publish)} 篇文章")

    if args.dry_run:
        for article in articles_to_publish:
            images = get_images_for_day(article['day'])
            logger.info(f"\nDay {article['day']}: {article['title']}")
            logger.info(f"  图片: {len(images)} 张")
            logger.info(f"  标签: {', '.join(article['tags'])}")
            logger.info(f"  内容字数: {len(article['content'])}")
        logger.info("\n模拟运行完成！")
        return

    # 初始化浏览器
    bot = XiaohongshuBot()
    await bot.start()

    try:
        # 检查登录状态
        if not bot.is_logged_in:
            logger.info("需要登录...")
            success = await bot.login()
            if not success:
                logger.error("登录失败，退出")
                return

        # 发布文章
        results = []
        for article in articles_to_publish:
            success = await publish_article(bot, article, private)
            results.append((article['day'], success))

            # 发布间隔
            if articles_to_publish.index(article) < len(articles_to_publish) - 1:
                logger.info("等待30秒后发布下一篇...")
                await asyncio.sleep(30)

        # 打印结果
        logger.info("\n" + "=" * 50)
        logger.info("发布结果汇总：")
        for day, success in results:
            status = "成功" if success else "失败"
            logger.info(f"  Day {day}: {status}")
        logger.info("=" * 50)

    finally:
        await bot.close()


if __name__ == "__main__":
    asyncio.run(main())