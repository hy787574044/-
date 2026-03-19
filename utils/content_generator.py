import anthropic
import os
from typing import Dict, Any
from config import config
from utils.logger import logger

class ContentGenerator:
    """内容生成器（使用Anthropic AI生成小红书风格内容，包含自动生成匹配图片）"""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.model = "claude-3-sonnet-20240229"
        # 预定义的图片库（实际应用中可以扩展）
        self.image_library = {
            "美好的一天": "sunset_beach.jpg",
            "旅行感悟": "travel_mountain.jpg",
            "美食分享": "delicious_food.jpg",
            "读书心得": "book_reading.jpg",
            "工作日常": "office_work.jpg",
            "健身": "fitness_gym.jpg",
            "美妆": "makeup_beauty.jpg",
            "时尚": "fashion_style.jpg",
            "宠物": "cute_pet.jpg",
            "家居": "home_interior.jpg",
            "摄影": "photography_camera.jpg"
        }

    def _generate_title(self, topic: str) -> str:
        """生成小红书风格标题"""
        prompt = f"""
生成一个吸引人的小红书风格标题，主题是：{topic}
要求：
1. 标题要简洁有力，包含emoji表情
2. 长度在10-20个字符之间
3. 使用感叹号或问号增加吸引力
4. 风格要符合小红书平台特点
5. 不要使用过于夸张的词汇

请只返回标题，不要任何解释。
"""
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=50,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            logger.warning(f"生成标题失败，使用默认标题: {e}")
            return f"{topic} ✨"

    def _generate_content(self, topic: str) -> str:
        """生成小红书风格正文内容"""
        prompt = f"""
生成一篇小红书风格的生活分享文章，主题是：{topic}
要求：
1. 风格要亲切自然，像朋友聊天一样
2. 内容要积极向上，有正能量
3. 包含个人感悟和体验
4. 适当使用emoji表情增加可读性
5. 段落分明，每段2-3行
6. 长度在200-300字之间
7. 可以包含一些实用建议或心得体会

请用中文生成，不要使用markdown格式，直接输出纯文本。
"""
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception as e:
            logger.warning(f"生成内容失败，使用默认内容: {e}")
            return "今天分享一些关于生活的感悟和体验～\n\n生活就像一场旅行，每一步都值得珍惜。在这个快节奏的时代，我们常常忽略了身边的小美好。让我们一起慢下来，感受生活的美好，记录每一个精彩的瞬间。\n\n无论是工作还是生活，保持积极的心态总是最重要的。希望今天的分享能给带来一些启发和正能量！"

    def _generate_tags(self, topic: str) -> list:
        """生成小红书标签"""
        prompt = f"""
为小红书文章生成合适的标签，主题是：{topic}
要求：
1. 生成3-5个相关标签
2. 标签要简洁，不超过5个字
3. 包含热门标签和主题相关标签
4. 用逗号分隔

请只返回标签，不要任何解释。
"""
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=100,
                messages=[{"role": "user", "content": prompt}]
            )
            tags_text = response.content[0].text.strip()
            return [tag.strip() for tag in tags_text.split(',') if tag.strip()]
        except Exception as e:
            logger.warning(f"生成标签失败，使用默认标签: {e}")
            return ["生活分享", "日常", "小红书"]

    def _get_matching_image(self, topic: str) -> str:
        """获取与主题匹配的图片"""
        # 从预定义库中选择匹配的图片
        for key, image in self.image_library.items():
            if key in topic:
                logger.info(f"找到匹配的图片: {image} (主题: {key})")
                return image

        # 如果没有完全匹配，返回默认图片
        logger.info("使用默认图片")
        return "default_image.jpg"

    def generate_post(self, topic: str = None) -> Dict[str, Any]:
        """生成小红书文章内容（使用Anthropic AI，包含匹配图片）"""
        logger.info("使用Anthropic AI生成内容...")

        if not topic:
            topic = "美好的一天"

        title = self._generate_title(topic)
        content = self._generate_content(topic)
        tags = self._generate_tags(topic)

        # 获取匹配的图片
        image = self._get_matching_image(topic)

        return {
            "title": title,
            "content": content,
            "tags": tags,
            "image": image
        }
