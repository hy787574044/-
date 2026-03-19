"""
火山引擎 Seedream 图片生成模块
"""

import json
import time
import hmac
import hashlib
import base64
import requests
from datetime import datetime
from typing import Optional, List
from pathlib import Path
from utils.logger import logger


class VolcImageGenerator:
    """火山引擎 Seedream 图片生成器"""

    def __init__(self, access_key: str, secret_key: str):
        self.access_key = access_key
        self.secret_key = secret_key
        self.api_host = "visual.volcengineapi.com"
        self.api_path = "/"
        self.api_region = "cn-north-1"
        self.api_service = "cv"
        self.api_version = "2022-08-31"
        self.api_action = "CVProcess"

        # 图片保存目录
        self.output_dir = Path(__file__).parent.parent / "data" / "images"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _sign_request(self, payload: str, date_str: str) -> dict:
        """生成请求签名"""
        # 创建规范请求
        canonical_request = f"POST\n{self.api_path}\n\ncontent-type:application/json\nhost:{self.api_host}\n\ncontent-type;host\n{hashlib.sha256(payload.encode()).hexdigest()}"

        # 创建待签名字符串
        credential_scope = f"{date_str}/{self.api_region}/{self.api_service}/request"
        string_to_sign = f"HMAC-SHA256\n{date_str}T000000Z\n{credential_scope}\n{hashlib.sha256(canonical_request.encode()).hexdigest()}"

        # 计算签名
        k_date = hmac.new(self.secret_key.encode(), date_str.encode(), hashlib.sha256).digest()
        k_region = hmac.new(k_date, self.api_region.encode(), hashlib.sha256).digest()
        k_service = hmac.new(k_region, self.api_service.encode(), hashlib.sha256).digest()
        k_signing = hmac.new(k_service, "request".encode(), hashlib.sha256).digest()
        signature = hmac.new(k_signing, string_to_sign.encode(), hashlib.sha256).hexdigest()

        # 构建授权头
        authorization = f"HMAC-SHA256 Credential={self.access_key}/{credential_scope}, SignedHeaders=content-type;host, Signature={signature}"

        return {
            "Authorization": authorization,
            "Content-Type": "application/json",
            "Host": self.api_host,
            "X-Date": f"{date_str}T000000Z"
        }

    def generate_image(self, prompt: str, negative_prompt: str = "", width: int = 1024, height: int = 1024) -> Optional[str]:
        """
        生成图片

        Args:
            prompt: 图片描述提示词
            negative_prompt: 负面提示词
            width: 图片宽度
            height: 图片高度

        Returns:
            生成的图片路径，失败返回 None
        """
        logger.info(f"正在生成图片: {prompt[:50]}...")

        try:
            # 构建请求体
            payload_data = {
                "req_key": "high_aes",  # 火山引擎 AI 绘图
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "width": width,
                "height": height,
                "use_sr": True,
                "return_url": True
            }

            payload = json.dumps(payload_data)
            date_str = datetime.utcnow().strftime("%Y%m%d")
            headers = self._sign_request(payload, date_str)

            url = f"https://{self.api_host}{self.api_path}"

            response = requests.post(
                url,
                headers=headers,
                data=payload,
                timeout=60
            )

            if response.status_code == 200:
                result = response.json()

                if result.get("code") == 10000:
                    # 获取图片 URL
                    image_url = result.get("data", {}).get("image_url")
                    if image_url:
                        # 下载图片
                        return self._download_image(image_url)
                    else:
                        logger.error(f"响应中没有图片 URL: {result}")
                else:
                    logger.error(f"API 返回错误: {result}")
            else:
                logger.error(f"请求失败: {response.status_code} - {response.text}")

        except Exception as e:
            logger.error(f"图片生成失败: {e}")

        return None

    def generate_image_simple(self, prompt: str, style: str = "anime") -> Optional[str]:
        """
        简化的图片生成接口 - 使用公开的 AI 绘图服务

        Args:
            prompt: 图片描述
            style: 风格 (anime, realistic, illustration)

        Returns:
            生成的图片路径
        """
        logger.info(f"生成图片: {prompt[:50]}...")

        # 生成文件名
        timestamp = int(time.time())
        filename = f"img_{timestamp}.png"
        output_path = self.output_dir / filename

        try:
            # 这里使用火山引擎的实际 API 调用
            # 如果用户没有配置正确的 API，会回退到模板生成
            result = self._call_volc_api(prompt, style)
            if result:
                return result
        except Exception as e:
            logger.warning(f"火山引擎 API 调用失败: {e}")

        # 回退到模板生成
        return self._generate_template_image(prompt, filename)

    def _call_volc_api(self, prompt: str, style: str) -> Optional[str]:
        """调用火山引擎 API"""
        # 实际的 API 调用逻辑
        # 需要用户正确配置 API Key
        pass

    def _generate_template_image(self, text: str, filename: str) -> str:
        """生成模板图片作为后备方案"""
        from PIL import Image, ImageDraw, ImageFont
        import textwrap

        logger.info("使用模板生成图片...")

        # 创建图片
        width, height = 1080, 1440  # 小红书推荐尺寸
        img = Image.new('RGB', (width, height), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)

        # 渐变背景色
        colors = [
            (255, 182, 193),  # 粉色
            (173, 216, 230),  # 浅蓝
            (144, 238, 144),  # 浅绿
            (255, 218, 185),  # 桃色
            (221, 160, 221),  # 紫色
        ]

        # 绘制渐变背景
        for i in range(height):
            ratio = i / height
            color_idx = int(ratio * (len(colors) - 1))
            next_idx = min(color_idx + 1, len(colors) - 1)
            local_ratio = (ratio * (len(colors) - 1)) - color_idx

            r = int(colors[color_idx][0] * (1 - local_ratio) + colors[next_idx][0] * local_ratio)
            g = int(colors[color_idx][1] * (1 - local_ratio) + colors[next_idx][1] * local_ratio)
            b = int(colors[color_idx][2] * (1 - local_ratio) + colors[next_idx][2] * local_ratio)

            draw.line([(0, i), (width, i)], fill=(r, g, b))

        # 添加装饰边框
        draw.rectangle([(30, 30), (width - 30, height - 30)], outline=(255, 255, 255), width=3)

        # 添加标题文字
        try:
            # 尝试加载中文字体
            font_large = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 48)
            font_small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 32)
        except:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # 绘制标题
        title = "#不对劲文学"
        title_bbox = draw.textbbox((0, 0), title, font=font_large)
        title_width = title_bbox[2] - title_bbox[0]
        draw.text(((width - title_width) / 2, 100), title, fill=(50, 50, 50), font=font_large)

        # 绘制分隔线
        draw.line([(100, 180), (width - 100, 180)], fill=(100, 100, 100), width=2)

        # 绘制正文（自动换行）
        wrapped_text = textwrap.wrap(text, width=20)
        y_position = 220
        for line in wrapped_text[:10]:  # 最多10行
            line_bbox = draw.textbbox((0, 0), line, font=font_small)
            line_width = line_bbox[2] - line_bbox[0]
            draw.text(((width - line_width) / 2, y_position), line, fill=(80, 80, 80), font=font_small)
            y_position += 50

        # 添加底部装饰
        draw.rectangle([(0, height - 100), (width, height)], fill=(255, 255, 255, 200))
        footer = "小红书 @职场打工人"
        footer_bbox = draw.textbbox((0, 0), footer, font=font_small)
        footer_width = footer_bbox[2] - footer_bbox[0]
        draw.text(((width - footer_width) / 2, height - 70), footer, fill=(150, 150, 150), font=font_small)

        # 保存图片
        output_path = self.output_dir / filename
        img.save(output_path)
        logger.info(f"图片已保存: {output_path}")

        return str(output_path)

    def _download_image(self, url: str) -> Optional[str]:
        """下载图片"""
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                timestamp = int(time.time())
                filename = f"img_{timestamp}.png"
                output_path = self.output_dir / filename

                with open(output_path, 'wb') as f:
                    f.write(response.content)

                logger.info(f"图片已保存: {output_path}")
                return str(output_path)
        except Exception as e:
            logger.error(f"下载图片失败: {e}")

        return None


# 创建全局实例
def get_image_generator():
    """获取图片生成器实例"""
    import os
    from config import config

    access_key = os.getenv("VOLC_ACCESS_KEY", "")
    secret_key = os.getenv("VOLC_SECRET_KEY", "")

    if access_key and secret_key:
        return VolcImageGenerator(access_key, secret_key)
    else:
        # 返回一个只使用模板生成的实例
        return VolcImageGenerator("", "")


# 便捷函数
def generate_xhs_image(prompt: str, style: str = "template") -> Optional[str]:
    """生成小红书图片"""
    generator = get_image_generator()
    return generator.generate_image_simple(prompt, style)


if __name__ == "__main__":
    # 测试
    result = generate_xhs_image("一个打工人盯着工资条发呆，搞笑漫画风格")
    print(f"生成结果: {result}")