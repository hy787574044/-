import cv2
import numpy as np
import pytesseract
from PIL import Image
import io
import requests
from utils.logger import logger
from config import config


class CaptchaRecognizer:
    """验证码识别器（使用Tesseract OCR）"""

    def __init__(self):
        # 配置Tesseract路径（如果需要）
        try:
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        except:
            logger.warning("Tesseract未找到，将使用系统默认路径")

    def preprocess_image(self, image_data: bytes) -> np.ndarray:
        """预处理图像数据"""
        try:
            # 将bytes转换为PIL Image
            image = Image.open(io.BytesIO(image_data))

            # 转换为OpenCV格式
            open_cv_image = np.array(image)
            img = cv2.cvtColor(open_cv_image, cv2.COLOR_RGB2BGR)

            # 灰度化
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # 二值化
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            # 去除噪声
            denoised = cv2.medianBlur(binary, 3)

            return denoised

        except Exception as e:
            logger.error(f"图像预处理失败: {e}")
            return None

    def recognize_captcha(self, image_data: bytes) -> str:
        """识别验证码"""
        try:
            # 预处理图像
            processed_img = self.preprocess_image(image_data)
            if processed_img is None:
                return ""

            # 使用Tesseract进行OCR识别
            text = pytesseract.image_to_string(processed_img, config='--psm 8 --oem 3')

            # 清理识别结果
            captcha_text = ''.join(filter(str.isdigit, text.strip()))

            logger.info(f"识别到的验证码: {captcha_text}")
            return captcha_text

        except Exception as e:
            logger.error(f"验证码识别失败: {e}")
            return ""

    def recognize_from_url(self, captcha_url: str) -> str:
        """从URL下载并识别验证码"""
        try:
            # 下载验证码图像
            response = requests.get(captcha_url, timeout=10)
            if response.status_code == 200:
                return self.recognize_captcha(response.content)
            else:
                logger.error(f"下载验证码失败，状态码: {response.status_code}")
                return ""
        except Exception as e:
            logger.error(f"从URL识别验证码失败: {e}")
            return ""

    def recognize_from_local(self, image_path: str) -> str:
        """从本地文件识别验证码"""
        try:
            with open(image_path, 'rb') as f:
                image_data = f.read()
            return self.recognize_captcha(image_data)
        except Exception as e:
            logger.error(f"从本地文件识别验证码失败: {e}")
            return ""


# 全局验证码识别器实例
captcha_recognizer = CaptchaRecognizer()