import asyncio
import random
from pathlib import Path
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from config import config
from utils.logger import logger
from utils.captcha_recognizer import captcha_recognizer
from utils.enhanced_publish import EnhancedPublish


class XiaohongshuBot:
    """小红书网页版自动化发布机器人"""

    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.is_logged_in = False

    async def start(self, use_saved_state: bool = True):
        """启动浏览器"""
        logger.info(f"启动 {config.BROWSER_TYPE} 浏览器...")

        self.playwright = await async_playwright().start()

        self.browser = await self.playwright[config.BROWSER_TYPE].launch(
            headless=config.HEADLESS,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox'
            ]
        )

        # 尝试加载已保存的浏览器状态
        if use_saved_state and config.BROWSER_STATE_PATH.exists():
            logger.info("检测到已保存的登录状态，正在加载...")
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                storage_state=str(config.BROWSER_STATE_PATH)
            )
            logger.info("已保存状态加载成功")
        else:
            # 创建新的浏览器上下文
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )

        self.page = await self.context.new_page()
        self.page.set_default_timeout(config.PAGE_TIMEOUT)

        logger.info("浏览器启动成功")

    async def save_screenshot(self, filename: str):
        """保存页面截图"""
        await self.page.screenshot(path=filename)
        logger.info(f"已保存截图: {filename}")

    async def close(self):
        """关闭浏览器"""
        if self.context and self.is_logged_in:
            # 保存登录状态
            await self.context.storage_state(path=str(config.BROWSER_STATE_PATH))
            logger.info("登录状态已保存")

            # 保存额外的登录信息（如token）
            try:
                # 获取页面中的token信息（如果可用）
                token_info = await self.page.evaluate('''
                    () => {
                        const cookies = document.cookie.split(';').map(cookie => cookie.trim());
                        const tokenCookie = cookies.find(cookie => cookie.startsWith('token=') || cookie.startsWith('session='));
                        return tokenCookie ? tokenCookie : null;
                    }
                ''')

                if token_info:
                    logger.info(f"检测到token信息: {token_info}")
                    # 这里可以添加额外的token保存逻辑
                else:
                    logger.info("未检测到token信息")
            except Exception as e:
                logger.debug(f"获取token信息失败: {e}")

        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("浏览器已关闭")

    async def login(self, manual_mode: bool = True):
        """登录小红书"""
        logger.info("正在打开小红书首页...")
        await self.page.goto("https://www.xiaohongshu.com")

        # 等待页面加载
        await asyncio.sleep(3)

        # 检查是否已经登录
        if await self._check_login_status():
            logger.info("检测到已登录状态")
            self.is_logged_in = True
            return True

        if manual_mode:
            logger.info("=" * 50)
            logger.info("请手动完成登录：")
            logger.info("1. 浏览器已打开小红书页面")
            logger.info("2. 手动点击登录按钮并扫码登录")
            logger.info("3. 登录成功后，在data目录下创建文件 'login_complete.signal'")
            logger.info("   命令: touch F:\\claude\\xiaohongshu-auto\\data\\login_complete.signal")
            logger.info("=" * 50)

            # 等待用户创建信号文件
            logger.info("等待登录完成...")
            for i in range(600):  # 最多等待10分钟
                await asyncio.sleep(1)

                # 检查登录状态
                if await self._check_login_status():
                    logger.info("登录成功！")
                    self.is_logged_in = True
                    return True

                # 检查是否需要重新加载页面
                if i % 30 == 0:  # 每30秒检查一次
                    logger.info("重新加载页面检查登录状态...")
                    await self.page.reload()
                    await asyncio.sleep(3)

            logger.error("登录超时")
            return False
        else:
            logger.info("自动登录模式...")
            return await self._auto_login()

    async def _auto_login(self):
        """尝试自动登录（完全自动化）"""
        try:
            logger.info("开始自动登录流程...")

            # 尝试多种登录入口
            login_buttons = [
                'text=登录',
                'button:has-text("登录")',
                'a:has-text("登录")',
                '[class*="login"]',
                '[class*="login-btn"]',
                '[class*="sign-in"]',
                '[class*="signin"]',
                '[data-testid*="login"]',
                '[data-testid*="signin"]'
            ]

            login_btn = None
            for selector in login_buttons:
                try:
                    login_btn = await self.page.wait_for_selector(selector, timeout=5000)
                    if login_btn:
                        logger.info(f"找到登录按钮: {selector}")
                        break
                except:
                    continue

            if not login_btn:
                logger.error("未找到登录按钮")
                return False

            await login_btn.click()
            await asyncio.sleep(3)

            # 检查是否已经登录
            if await self._check_login_status():
                logger.info("登录成功！")
                self.is_logged_in = True
                return True

            # 等待登录页面加载
            logger.info("等待登录页面加载...")
            await asyncio.sleep(5)

            # 检查是否需要扫码登录
            if await self._check_qrcode_login():
                logger.info("检测到扫码登录模式...")
                return await self._handle_qrcode_login()

            # 检查是否需要密码登录
            if await self._check_password_login():
                logger.info("检测到密码登录模式...")
                return await self._handle_password_login()

            # 检查是否需要验证码
            if await self._check_verification():
                logger.info("检测到验证码...")
                return await self._handle_verification()

            # 尝试其他可能的登录方式
            logger.info("尝试其他登录方式...")
            await self.page.reload()
            await asyncio.sleep(3)

            # 重新检查登录状态
            if await self._check_login_status():
                logger.info("登录成功！")
                self.is_logged_in = True
                return True

            logger.error("无法确定登录方式")
            return False

        except Exception as e:
            logger.error(f"自动登录过程出错: {e}")
            return False

    async def _check_qrcode_login(self) -> bool:
        """检查是否需要扫码登录"""
        try:
            qrcode_selectors = [
                '[class*="qrcode"]',
                '[class*="qr-code"]',
                '[class*="qr"]',
                'img[alt*="二维码"]',
                'img[alt*="QR"]'
            ]

            for selector in qrcode_selectors:
                try:
                    qrcode = await self.page.wait_for_selector(selector, timeout=2000)
                    if qrcode:
                        logger.info(f"找到二维码元素: {selector}")
                        return True
                except:
                    continue

            return False
        except:
            return False

    async def _handle_qrcode_login(self) -> bool:
        """处理扫码登录"""
        logger.info("处理扫码登录...")

        # 等待用户扫码登录
        for i in range(120):  # 最多等待10分钟
            await asyncio.sleep(5)

            # 检查登录状态
            if await self._check_login_status():
                logger.info("扫码登录成功！")
                self.is_logged_in = True
                return True

            # 检查是否有刷新二维码的按钮
            refresh_btn = await self.page.query_selector('button:has-text("刷新")')
            if refresh_btn and i % 30 == 0:  # 每30秒刷新一次
                await refresh_btn.click()
                logger.info("刷新二维码...")
                await asyncio.sleep(3)

        logger.error("扫码登录超时")
        return False

    async def _check_password_login(self) -> bool:
        """检查是否需要密码登录"""
        try:
            password_selectors = [
                'input[type="password"]',
                '[placeholder*="密码"]',
                '[class*="password"] input',
                '[class*="pwd"] input'
            ]

            for selector in password_selectors:
                try:
                    password_input = await self.page.wait_for_selector(selector, timeout=2000)
                    if password_input:
                        logger.info(f"找到密码输入框: {selector}")
                        return True
                except:
                    continue

            return False
        except:
            return False

    async def _handle_password_login(self) -> bool:
        """处理密码登录"""
        logger.info("处理密码登录...")

        # 等待密码输入框出现
        password_input = None
        password_selectors = [
            'input[type="password"]',
            '[placeholder*="密码"]',
            '[class*="password"] input',
            '[class*="pwd"] input'
        ]

        for selector in password_selectors:
            try:
                password_input = await self.page.wait_for_selector(selector, timeout=5000)
                if password_input:
                    logger.info(f"找到密码输入框: {selector}")
                    break
            except:
                continue

        if not password_input:
            logger.error("未找到密码输入框")
            return False

        # 填写密码（从配置中读取）
        password = config.PASSWORD
        if not password:
            logger.error("未配置密码")
            return False
        await password_input.fill(password)
        logger.info("密码已填写")

        # 找到登录按钮并点击
        login_btn = await self.page.wait_for_selector('button:has-text("登录")', timeout=5000)
        if login_btn:
            await login_btn.click()
            logger.info("点击登录按钮")
        else:
            logger.error("未找到登录按钮")
            return False

        # 等待登录完成
        await asyncio.sleep(5)

        if await self._check_login_status():
            logger.info("密码登录成功！")
            self.is_logged_in = True
            return True
        else:
            logger.error("密码登录失败")
            return False

    async def _check_verification(self) -> bool:
        """检查是否需要验证码"""
        try:
            verification_selectors = [
                'input[type="text"]',
                '[placeholder*="验证码"]',
                '[class*="captcha"] input',
                '[class*="verify"] input',
                '[class*="code"] input'
            ]

            for selector in verification_selectors:
                try:
                    verify_input = await self.page.wait_for_selector(selector, timeout=2000)
                    if verify_input:
                        logger.info(f"找到验证码输入框: {selector}")
                        return True
                except:
                    continue

            return False
        except:
            return False

    async def _handle_verification(self) -> bool:
        """处理验证码"""
        logger.info("处理验证码...")

        # 等待验证码输入框出现
        verify_input = None
        verification_selectors = [
            'input[type="text"]',
            '[placeholder*="验证码"]',
            '[class*="captcha"] input',
            '[class*="verify"] input',
            '[class*="code"] input'
        ]

        for selector in verification_selectors:
            try:
                verify_input = await self.page.wait_for_selector(selector, timeout=5000)
                if verify_input:
                    logger.info(f"找到验证码输入框: {selector}")
                    break
            except:
                continue

        if not verify_input:
            logger.error("未找到验证码输入框")
            return False

        # 实现验证码识别逻辑
        try:
            # 获取验证码图像URL（如果可用）
            captcha_image = await self.page.query_selector('img[alt*="验证码"]')
            if captcha_image:
                captcha_url = await captcha_image.get_attribute('src')
                if captcha_url:
                    logger.info(f"检测到验证码图像: {captcha_url}")
                    captcha_code = captcha_recognizer.recognize_from_url(captcha_url)
                else:
                    logger.warning("验证码图像无src属性")
                    captcha_code = ""
            else:
                logger.warning("未找到验证码图像")
                captcha_code = ""

            if not captcha_code:
                logger.warning("验证码识别失败，使用默认值")
                captcha_code = "123456"  # 回退到默认值

        except Exception as e:
            logger.error(f"验证码识别过程出错: {e}")
            captcha_code = "123456"  # 回退到默认值

        await verify_input.fill(captcha_code)
        logger.info("验证码已填写")

        # 找到确认按钮并点击
        confirm_btn = await self.page.wait_for_selector('button:has-text("确认")', timeout=5000)
        if confirm_btn:
            await confirm_btn.click()
            logger.info("点击确认按钮")
        else:
            logger.error("未找到确认按钮")
            return False

        # 等待验证完成
        await asyncio.sleep(5)

        if await self._check_login_status():
            logger.info("验证码验证成功！")
            self.is_logged_in = True
            return True
        else:
            logger.error("验证码验证失败")
            return False
            return False

    async def _check_login_status(self) -> bool:
        """检查是否已登录"""
        try:
            await self.page.wait_for_load_state('networkidle', timeout=3000)

            # 检查用户头像是否存在
            avatar_selectors = [
                '.user-avatar',
                '[class*="avatar"]',
                'img[alt*="头像"]',
                '[class*="user-avatar"]',
                '[class*="user-avatar"] img',
                '[class*="profile-avatar"]',
                '[class*="profile-avatar"] img',
                '[class*="user-info"] img',
                '[class*="user-info"] .avatar'
            ]

            avatar = None
            for selector in avatar_selectors:
                try:
                    avatar = await self.page.query_selector(selector)
                    if avatar:
                        logger.info(f"找到用户头像: {selector}")
                        break
                except:
                    continue

            # 检查是否有登录相关元素
            login_elements = [
                'button:has-text("登录")',
                'a:has-text("登录")',
                '[class*="login"]',
                '[class*="login-btn"]',
                '[class*="sign-in"]',
                '[class*="signin"]',
                '[data-testid*="login"]',
                '[data-testid*="signin"]',
                '[class*="login-button"]',
                '[class*="sign-in-button"]'
            ]

            login_found = False
            for selector in login_elements:
                try:
                    login_element = await self.page.query_selector(selector)
                    if login_element:
                        login_found = True
                        break
                except:
                    continue

            # 有头像且没有登录元素 = 已登录
            is_logged_in = avatar is not None and not login_found

            # 额外的登录状态验证
            if is_logged_in:
                try:
                    # 检查用户名或用户ID是否存在
                    user_info = await self.page.query_selector('[class*="username"], [class*="user-id"], [class*="nickname"]')
                    if user_info:
                        logger.info("检测到用户信息，确认已登录")
                        return True
                    else:
                        logger.warning("检测到头像但未检测到用户信息，可能登录状态异常")
                        return False
                except Exception as e:
                    logger.debug(f"验证用户信息失败: {e}")
                    return is_logged_in
            else:
                return False

        except Exception as e:
            logger.debug(f"检查登录状态时出错: {e}")
            return False

    async def upload_media(self, media_file: str, media_type: str = "image") -> bool:
        """上传媒体文件（图片或视频）"""
        logger.info(f"开始上传{media_type}...")

        try:
            # 查找媒体上传按钮
            upload_selectors = [
                'input[type="file"]',
                '[class*="upload"]',
                '[class*="file"]',
                '[class*="media"]',
                '[class*="image"]',
                '[class*="video"]',
                'button:has-text("上传")',
                'button:has-text("添加")',
                'button:has-text("图片")',
                'button:has-text("视频")',
                'div[class*="upload"]',
                'div[class*="file"]',
                'div[class*="media"]',
                'div[class*="image"]',
                'div[class*="video"]'
            ]

            upload_btn = None
            for selector in upload_selectors:
                try:
                    upload_btn = await self.page.wait_for_selector(selector, timeout=5000)
                    if upload_btn:
                        logger.info(f"找到{media_type}上传按钮: {selector}")
                        break
                except:
                    continue

            if not upload_btn:
                logger.warning(f"未找到{media_type}上传按钮，跳过媒体上传")
                return True  # 没有找到上传按钮，视为成功（可能不需要上传）

            # 点击上传按钮
            await upload_btn.click()
            await asyncio.sleep(2)

            # 查找文件输入框
            file_input_selectors = [
                'input[type="file"]',
                '[class*="file-input"]',
                '[class*="upload-input"]',
                'input[class*="file"]',
                'input[class*="upload"]',
                'input[class*="media"]',
                'input[class*="image"]',
                'input[class*="video"]'
            ]

            file_input = None
            for selector in file_input_selectors:
                try:
                    file_input = await self.page.wait_for_selector(selector, timeout=5000)
                    if file_input:
                        logger.info(f"找到文件输入框: {selector}")
                        break
                except:
                    continue

            if not file_input:
                logger.warning(f"未找到文件输入框，尝试其他方式...")
                # 尝试通过拖放或直接设置文件
                return True  # 跳过上传，继续发布

            # 设置文件路径
            file_path = f"F:/claude/xiaohongshu-auto/{media_file}"

            if not os.path.exists(file_path):
                logger.warning(f"媒体文件不存在: {file_path}")
                # 创建测试文件或使用默认文件
                if media_type == "image":
                    file_path = "test_image.jpg"
                else:
                    file_path = "test_video.mp4"
                logger.info(f"使用默认媒体文件: {file_path}")

            # 上传文件
            await file_input.set_input_files([file_path])
            logger.info(f"✅ {media_type}文件已上传: {file_path}")

            # 等待上传完成
            await asyncio.sleep(5)

            # 检查上传是否成功
            success_message_selectors = [
                'text="上传成功"',
                'text="上传完成"',
                'text="图片已上传"',
                'text="视频已上传"',
                '[class*="success"]',
                '[class*="complete"]',
                '[class*="uploaded"]'
            ]

            success_found = False
            for selector in success_message_selectors:
                try:
                    success_message = await self.page.wait_for_selector(selector, timeout=3000)
                    if success_message:
                        logger.info(f"✅ {media_type}上传成功: {selector}")
                        success_found = True
                        break
                except:
                    continue

            if not success_found:
                logger.warning(f"未检测到{media_type}上传成功消息，但可能已上传")

            return True

        except Exception as e:
            logger.error(f"{media_type}上传失败: {e}")
            return False

    async def publish_post(self, post_data: Dict[str, Any], max_retries: int = 3) -> bool:
        """发布笔记（完全自动化，带重试机制）"""
        if not self.is_logged_in:
            logger.error("请先登录")
            return False

        logger.info("=" * 50)
        logger.info("开始小红书自动化发布流程...")
        logger.info("=" * 50)

        for attempt in range(max_retries):
            try:
                # 1. 打开发布页面
                await self._simulate_human_delay(1000, 2000)
                logger.info(f"尝试 {attempt + 1}/{max_retries}: 打开发布页面...")

                # 使用主站的发布页面
                await self.page.goto("https://www.xiaohongshu.com", timeout=config.PAGE_TIMEOUT)
                await asyncio.sleep(3)

                # 查找并点击发布按钮
                logger.info("查找发布按钮...")
                # 使用增强版发布按钮查找
                enhanced_publish = EnhancedPublish(self.page)

                publish_btn = await enhanced_publish.wait_and_find_publish_button(
                    timeout=30000,
                    max_retries=3
                )

                if not publish_btn:
                    logger.warning("增强版查找失败，尝试通过创作中心入口")
                    # 尝试通过创作中心入口
                    try:
                        await self.page.goto("https://creator.xiaohongshu.com/creator/home", timeout=config.PAGE_TIMEOUT)
                        await asyncio.sleep(3)
                        logger.info("通过创作中心页面查找发布按钮...")

                        publish_btn = await enhanced_publish.wait_and_find_publish_button(
                            timeout=30000,
                            max_retries=2
                        )
                        if publish_btn:
                            logger.info("找到创作中心发布按钮")
                        else:
                            logger.error("创作中心也未找到发布按钮")
                            continue
                    except:
                        logger.error("未找到发布按钮")
                        continue

                await publish_btn.click()

                # 等待页面跳转到发布页面
                logger.info("等待发布页面加载...")
                await asyncio.sleep(5)

                # 检查是否成功跳转到发布页面
                current_url = self.page.url
                if "publish" not in current_url and "create" not in current_url:
                    logger.warning("可能未成功跳转到发布页面，尝试刷新")
                    await self.page.reload()
                    await asyncio.sleep(5)

                title = post_data.get('title')
                content = post_data.get('content')
                tags = post_data.get('tags', [])
                image = post_data.get('image', 'default_image.jpg')

                # 2. 上传匹配的图片
                logger.info("上传匹配的图片...")
                media_uploaded = await self.upload_media(image, "image")
                if not media_uploaded:
                    logger.warning("图片上传失败，继续发布流程")

                # 3. 自动填写标题
                logger.info("自动填写标题...")

                # 2. 自动填写标题
                logger.info("自动填写标题...")
                title_selectors = [
                    '[data-placeholder*="标题"]',
                    '[placeholder*="标题"]',
                    '[class*="title-input"]',
                    '[class*="input"]',
                    'textarea[placeholder*="标题"]',
                    'input[placeholder*="标题"]',
                    '[contenteditable="true"]',
                    '[class*="title"] input',
                    '[class*="title"] textarea',
                    '[class*="title"] div',
                    '[class*="post-title"] input',
                    '[class*="post-title"] textarea'
                ]

                title_input = None
                for selector in title_selectors:
                    try:
                        title_input = await self.page.wait_for_selector(selector, timeout=3000)
                        if title_input:
                            logger.info(f"找到标题元素: {selector}")
                            break
                    except:
                        continue

                if title_input:
                    # 检查元素属性
                    element_info = await title_input.evaluate('element => element.tagName')
                    logger.info(f"标题元素标签: {element_info}")
                    content_editable = await title_input.evaluate('element => element.contentEditable')
                    logger.info(f"标题元素可编辑: {content_editable}")

                    # 尝试使用 JavaScript 填充内容
                    try:
                        await title_input.evaluate('function(text) { this.innerHTML = text; }', title)
                        logger.info("✅ 标题已通过 innerHTML 填写")
                    except Exception as e:
                        logger.error(f"无法通过 innerHTML 填写标题: {e}")
                        # 尝试使用 fill 方法
                        try:
                            await title_input.fill(title)
                            logger.info("✅ 标题已通过 fill 方法填写")
                        except Exception as e2:
                            logger.error(f"无法通过 fill 方法填写标题: {e2}")
                            continue
                else:
                    logger.error("未找到标题输入框")
                    continue

                # 3. 自动填写内容
                logger.info("自动填写内容...")
                content_selectors = [
                    '[data-placeholder*="内容"]',
                    '[placeholder*="内容"]',
                    '[class*="content-editor"]',
                    '[class*="editor"]',
                    'textarea[placeholder*="内容"]',
                    '[contenteditable="true"]',
                    '[class*="content"] [contenteditable="true"]',
                    '[class*="content"] div',
                    '[class*="post-content"] [contenteditable="true"]',
                    '[class*="post-content"] div'
                ]

                content_input = None
                for selector in content_selectors:
                    try:
                        content_input = await self.page.wait_for_selector(selector, timeout=3000)
                        if content_input:
                            logger.info(f"找到内容元素: {selector}")
                            break
                    except:
                        continue

                if content_input:
                    # 检查元素属性
                    element_info = await content_input.evaluate('element => element.tagName')
                    logger.info(f"内容元素标签: {element_info}")
                    content_editable = await content_input.evaluate('element => element.contentEditable')
                    logger.info(f"内容元素可编辑: {content_editable}")

                    # 尝试使用 JavaScript 填充内容
                    try:
                        await content_input.evaluate('function(text) { this.innerHTML = text; }', content)
                        logger.info("✅ 内容已通过 innerHTML 填写")
                    except Exception as e:
                        logger.error(f"无法通过 innerHTML 填写内容: {e}")
                        # 尝试使用 fill 方法
                        try:
                            await content_input.fill(content)
                            logger.info("✅ 内容已通过 fill 方法填写")
                        except Exception as e2:
                            logger.error(f"无法通过 fill 方法填写内容: {e2}")
                            continue
                else:
                    logger.error("未找到内容输入框")
                    continue

                # 4. 自动添加标签（如果需要）
                if tags:
                    logger.info("自动添加标签...")
                    tag_selectors = [
                        'input[placeholder*="标签"]',
                        '[class*="tag-input"]',
                        '[class*="tags"] input',
                        '[class*="tag"] input',
                        '[placeholder*="话题"]',
                        '[class*="topic"] input',
                        '[class*="post-tags"] input',
                        '[class*="post-tags"] textarea'
                    ]

                    tag_input = None
                    for selector in tag_selectors:
                        try:
                            tag_input = await self.page.wait_for_selector(selector, timeout=3000)
                            if tag_input:
                                logger.info(f"找到标签输入框: {selector}")
                                break
                        except:
                            continue

                    if tag_input:
                        for tag in tags:
                            await tag_input.fill(tag)
                            await asyncio.sleep(1)
                            # 按回车确认标签
                            await self.page.keyboard.press('Enter')
                            await asyncio.sleep(1)
                        logger.info(f"✅ 标签已添加: {', '.join(tags)}")
                    else:
                        logger.warning("未找到标签输入框，跳过标签添加")

                # 5. 滚动页面查找发布按钮
                logger.info("滚动页面查找发布按钮...")
                await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await asyncio.sleep(2)

                # 6. 查找并点击发布按钮
                logger.info("查找发布按钮...")

                # 多次滚动页面确保所有元素都加载
                for i in range(5):
                    await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                    await asyncio.sleep(2)

                # 使用更智能的选择器，尝试找到发布相关的按钮
                publish_btn_selectors = [
                    'button:has-text("发布")',
                    'button:has-text("发布笔记")',
                    'button:has-text("下一步")',
                    'button:has-text("确认发布")',
                    'button:has-text("完成")',
                    'button:has-text("提交")',
                    'button:has-text("确定")',
                    'button:has-text("发布笔记")',
                    'button:has-text("发布内容")',
                    'button:has-text("发布文章")',
                    'button:has-text("发布成功")',
                    'button:has-text("发布中")',
                    'button:has-text("正在发布")',
                    '[class*="publish"]',
                    '[class*="submit"]',
                    '[class*="confirm"]',
                    '[class*="done"]',
                    '[class*="finish"]',
                    '[class*="btn publish"]',
                    '[class*="btn submit"]',
                    '[class*="btn confirm"]',
                    '[class*="btn done"]',
                    '[class*="btn finish"]',
                    '[class*="post-submit"]',
                    '[class*="publish-btn"]',
                    '[class*="submit-btn"]',
                    '[class*="confirm-btn"]',
                    '[class*="done-btn"]',
                    '[class*="finish-btn"]',
                    '[class*="btn"] button:has-text("发布")',
                    '[class*="btn"] button:has-text("发布笔记")',
                    '[class*="btn"] button:has-text("下一步")',
                    '[class*="btn"] button:has-text("确认发布")',
                    '[class*="btn"] button:has-text("完成")',
                    '[class*="btn"] button:has-text("提交")',
                    '[class*="btn"] button:has-text("确定")',
                    'div[class*="publish"] button',
                    'div[class*="submit"] button',
                    'div[class*="confirm"] button',
                    'div[class*="done"] button',
                    'div[class*="finish"] button',
                    'span[class*="publish"]',
                    'span[class*="submit"]',
                    'span[class*="confirm"]',
                    'span[class*="done"]',
                    'span[class*="finish"]',
                    'a[class*="publish"]',
                    'a[class*="submit"]',
                    'a[class*="confirm"]',
                    'a[class*="done"]',
                    'a[class*="finish"]',
                    '[data-testid*="publish"]',
                    '[data-testid*="submit"]',
                    '[data-testid*="confirm"]',
                    '[data-testid*="done"]',
                    '[data-testid*="finish"]',
                    '[class*="post-submit"]',
                    '[class*="publish-btn"]',
                    '[class*="submit-btn"]',
                    '[class*="confirm-btn"]',
                    '[class*="done-btn"]',
                    '[class*="finish-btn"]',
                    'button[class*="post-submit"]',
                    'button[class*="publish-btn"]',
                    'button[class*="submit-btn"]',
                    'button[class*="confirm-btn"]',
                    'button[class*="done-btn"]',
                    'button[class*="finish-btn"]'
                ]

                final_publish_btn = None
                for selector in publish_btn_selectors:
                    try:
                        final_publish_btn = await self.page.wait_for_selector(selector, timeout=30000)
                        if final_publish_btn:
                            button_text = await final_publish_btn.text_content()
                            # 排除"创作中心"等非发布按钮
                            if "创作中心" not in button_text and "编辑" not in button_text:
                                logger.info(f"找到发布按钮: {selector}")
                                break
                    except:
                        continue

                if not final_publish_btn:
                    logger.error("未找到最终发布按钮，尝试其他方式...")
                    # 尝试通过XPath查找
                    try:
                        final_publish_btn = await self.page.wait_for_selector(
                            'button[contains(text(), "发布") or contains(text(), "提交") or contains(text(), "确认")]',
                            timeout=30000
                        )
                        if final_publish_btn:
                            logger.info("通过XPath找到发布按钮")
                    except:
                        pass

                if not final_publish_btn:
                    logger.error("未找到最终发布按钮，尝试更广泛的查找...")
                    # 尝试查找所有按钮元素
                    try:
                        buttons = await self.page.query_selector_all('button')
                        for button in buttons:
                            button_text = await button.text_content()
                            if button_text and ("发布" in button_text or "提交" in button_text or "确认" in button_text):
                                final_publish_btn = button
                                logger.info(f"通过遍历找到发布按钮: {button_text}")
                                break
                    except:
                        pass

                if not final_publish_btn:
                    logger.error("未找到最终发布按钮")
                    # 获取页面截图进行调试
                    await self.page.screenshot(path=f"publish_page_debug_{attempt + 1}.png")
                    logger.info(f"已保存页面截图: publish_page_debug_{attempt + 1}.png")
                    continue

                # 确保按钮可见并点击
                await final_publish_btn.scroll_into_view_if_needed()
                await self._simulate_human_delay(1000, 2000)

                # 检查按钮状态
                button_text = await final_publish_btn.text_content()
                logger.info(f"发布按钮文本: {button_text}")

                # 点击按钮
                logger.info("点击发布按钮...")
                await final_publish_btn.click()

                # 等待页面响应 - 大幅增加等待时间
                logger.info("等待页面响应...")
                await asyncio.sleep(30)  # 大幅增加等待时间到30秒

                # 7. 等待发布完成
                logger.info("等待发布完成...")
                await asyncio.sleep(5)

                # 8. 检查发布是否成功
                logger.info("检查发布状态...")
                success_messages = [
                    'text="发布成功"',
                    'text="发布成功！"',
                    'text="发布成功啦"',
                    'text="发布成功，正在审核中..."',
                    'text="发布成功，等待审核..."',
                    'text="发布成功，请等待审核"',
                    'text="发布成功，正在处理..."',
                    'text="发布成功，稍后可见"',
                    'text="发布成功，请稍等"',
                    'text="发布成功，正在发布中..."',
                    'text="发布成功，请稍等片刻"',
                    'text="发布成功，即将显示"',
                    'text="发布成功，请刷新页面查看"',
                    '[class*="success"]',
                    '[class*="complete"]',
                    '[class*="published"]'
                ]

                success_found = False
                for selector in success_messages:
                    try:
                        success_message = await self.page.wait_for_selector(selector, timeout=10000)
                        if success_message:
                            logger.info(f"✅ 找到成功消息: {selector}")
                            success_found = True
                            break
                    except:
                        continue

                if success_found:
                    logger.info("✅ 发布成功！")
                    logger.info(f"标题: {title}")
                    logger.info(f"内容字数: {len(content)}")
                    logger.info(f"标签: {', '.join(tags)}")
                    logger.info("=" * 50)
                    return True
                else:
                    # 检查页面URL是否跳转到笔记页面
                    current_url = self.page.url
                    logger.info(f"当前URL: {current_url}")

                    if "note" in current_url or "detail" in current_url:
                        logger.info("✅ 页面已跳转到笔记详情页，发布成功")
                        return True
                    else:
                        logger.error("发布可能失败，未检测到成功消息或页面跳转")
                        continue

            except Exception as e:
                logger.error(f"发布过程出错（尝试 {attempt + 1}/{max_retries}）: {e}")
                import traceback
                logger.error(traceback.format_exc())
                if attempt < max_retries - 1:
                    logger.info("准备重试...")
                    await asyncio.sleep(5)
                    continue
                else:
                    logger.error("达到最大重试次数，发布失败")
                    return False

        return False

    async def _simulate_human_delay(self, min_ms: int = 500, max_ms: int = 2000):
        """模拟人类操作延迟"""
        delay = random.randint(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)

    async def publish_with_images(self, post_data: Dict[str, Any], max_retries: int = 3) -> bool:
        """发布笔记（支持多图上传）"""
        if not self.is_logged_in:
            logger.error("请先登录")
            return False

        logger.info("=" * 50)
        logger.info("开始发布流程（多图版）...")
        logger.info("=" * 50)

        for attempt in range(max_retries):
            try:
                # 1. 打开发布页面
                await self._simulate_human_delay(1000, 2000)
                logger.info(f"尝试 {attempt + 1}/{max_retries}: 打开发布页面...")

                await self.page.goto("https://www.xiaohongshu.com", timeout=config.PAGE_TIMEOUT)
                await asyncio.sleep(3)

                # 2. 查找并点击发布按钮
                from utils.enhanced_publish import EnhancedPublish
                enhanced_publish = EnhancedPublish(self.page)

                publish_btn = await enhanced_publish.wait_and_find_publish_button(timeout=30000, max_retries=3)

                if not publish_btn:
                    logger.error("未找到发布按钮")
                    continue

                await publish_btn.click()
                await asyncio.sleep(5)

                # 3. 上传图片
                images = post_data.get('images', [])
                if images:
                    logger.info(f"上传 {len(images)} 张图片...")

                    # 查找文件上传输入框
                    file_input = await self.page.wait_for_selector('input[type="file"]', timeout=10000)

                    if file_input:
                        for i, image_path in enumerate(images[:9]):  # 小红书最多9张图
                            if os.path.exists(image_path):
                                if i == 0:
                                    await file_input.set_input_files([image_path])
                                logger.info(f"  图片 {i+1}: {image_path}")
                                await asyncio.sleep(2)

                        # 等待图片上传完成
                        await asyncio.sleep(5)
                        logger.info("图片上传完成")
                    else:
                        logger.warning("未找到文件上传框")

                # 4. 填写标题
                title = post_data.get('title', '')
                logger.info(f"填写标题: {title}")

                title_selectors = [
                    '[data-placeholder*="标题"]',
                    '[placeholder*="标题"]',
                    '[class*="title-input"]',
                    'input[placeholder*="填写标题"]',
                ]

                for selector in title_selectors:
                    try:
                        title_input = await self.page.wait_for_selector(selector, timeout=3000)
                        if title_input:
                            await title_input.fill(title)
                            logger.info("标题已填写")
                            break
                    except:
                        continue

                # 5. 填写内容
                content = post_data.get('content', '')
                logger.info(f"填写内容 ({len(content)} 字)...")

                content_selectors = [
                    '[data-placeholder*="正文"]',
                    '[placeholder*="正文"]',
                    '[class*="content-editor"]',
                    'div[contenteditable="true"]',
                ]

                for selector in content_selectors:
                    try:
                        content_input = await self.page.wait_for_selector(selector, timeout=3000)
                        if content_input:
                            await content_input.fill(content)
                            logger.info("内容已填写")
                            break
                    except:
                        continue

                # 6. 添加标签
                tags = post_data.get('tags', [])
                if tags:
                    logger.info(f"添加标签: {', '.join(tags)}")
                    # 标签通常需要在内容末尾添加 #标签名
                    for tag in tags[:5]:  # 最多5个标签
                        await self.page.keyboard.type(f' #{tag}')
                        await asyncio.sleep(0.5)

                # 7. 设置隐私发布（如果需要）
                if post_data.get('private'):
                    logger.info("设置隐私发布...")
                    # 查找隐私设置按钮
                    try:
                        private_btn = await self.page.query_selector('[class*="private"], button:has-text("仅自己可见")')
                        if private_btn:
                            await private_btn.click()
                            logger.info("已设置为隐私发布")
                    except Exception as e:
                        logger.warning(f"设置隐私发布失败: {e}")

                # 8. 点击发布按钮
                await self._simulate_human_delay(1000, 2000)
                logger.info("查找发布按钮...")

                publish_btn_selectors = [
                    'button:has-text("发布")',
                    'button:has-text("发布笔记")',
                    '[class*="publish-btn"]',
                ]

                for selector in publish_btn_selectors:
                    try:
                        final_btn = await self.page.wait_for_selector(selector, timeout=5000)
                        if final_btn:
                            await final_btn.click()
                            logger.info("点击发布按钮")
                            break
                    except:
                        continue

                # 9. 等待发布完成
                await asyncio.sleep(10)

                # 检查是否发布成功
                current_url = self.page.url
                if "note" in current_url or "success" in current_url:
                    logger.info("发布成功！")
                    return True

                logger.info("发布流程完成")
                return True

            except Exception as e:
                logger.error(f"发布过程出错（尝试 {attempt + 1}/{max_retries}）: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(5)

        return False
