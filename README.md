# 小红书自动发布工具（浏览器自动化）

模拟真人操作小红书网页版发布AI生成的文章。

## 功能特性

- 🤖 AI自动生成生活分享内容
- 🖱️ 模拟真人鼠标点击和打字操作
- ⌨️ 逐字输入，像真人一样
- ⏰ 支持定时任务每天自动发布
- 📝 支持自定义主题
- 📸 支持截图保存
- 🎭 支持可见/无头两种模式

## 工作原理

使用 Playwright 控制浏览器，模拟以下真人操作：

1. 打开小红书网页
2. 登录（扫码登录）
3. 进入发布页面
4. 逐字输入标题
5. 逐字输入正文
6. 添加标签
7. 点击发布按钮

## 安装

```bash
# 进入项目目录
cd xiaohongshu-auto

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 安装浏览器驱动（只需一次）
playwright install chromium
```

## 配置

1. 复制 `.env.example` 为 `.env`
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件：

```env
# AI配置（必须有）
ANTHROPIC_API_KEY=your_anthropic_api_key

# 浏览器配置
BROWSER_TYPE=chromium          # 浏览器类型
HEADLESS=false                 # true=隐藏浏览器，false=显示浏览器界面
PAGE_TIMEOUT=30000             # 页面超时时间（毫秒）
```

## 使用方法

### 首次使用：登录 + 测试发布

```bash
# 启动浏览器，会弹出登录页面
python main.py --mode once --topic "美好的一天"
```

程序会：
1. 打开浏览器（可见模式）
2. 自动打开小红书网页
3. 提示你扫码登录
4. 登录后自动生成AI内容
5. 模拟逐字输入标题和正文
6. 模拟点击发布（默认不真实点击）

### 仅测试浏览器

```bash
python main.py --mode test
```

会打开小红书首页并保存截图到 `logs/` 目录。

### 启动定时自动发布

```bash
python main.py --mode auto
```

### 真实发布

修改 `utils/xiaohongshu_bot.py` 中的发布按钮部分，取消注释：

```python
# 取消注释以真实发布
await publish_button.click()
```

## 项目结构

```
xiaohongshu-auto/
├── main.py              # 主程序入口
├── auto_poster.py       # 自动发布器
├── config.py            # 配置管理
├── requirements.txt     # 依赖列表
├── .env.example        # 配置示例
├── utils/
│   ├── logger.py       # 日志工具
│   ├── content_generator.py  # AI内容生成
│   └── xiaohongshu_bot.py    # 小红书浏览器机器人
└── logs/               # 日志和截图目录
```

## 模拟效果预览

```
==================================================
📱 开始模拟小红书发布流程...
==================================================
📂 打开发布页面...
⌨️ 输入标题: 今日分享 ✨
⌨️ 输入正文内容...
👀 模拟检查内容...
✍️ 准备发布...
==================================================
⚠️  即将点击发布按钮
==================================================
【模拟模式】已跳过真实发布
==================================================
✅ 模拟发布流程完成！
📌 标题: 今日分享 ✨
📝 内容字数: 234
🏷️ 标签: 生活分享, 日常, 小红书
==================================================
```

## 常见问题

**Q: 第一次运行提示登录，怎么办？**
A: 程序会打开浏览器，弹出登录页面，用手机扫码登录即可。登录状态会保存在浏览器中。

**Q: 如何真实发布而不是模拟？**
A: 修改 `utils/xiaohongshu_bot.py` 中的 `publish_post` 方法，取消注释 `await publish_button.click()` 这行代码。

**Q: 无头模式和可见模式有什么区别？**
A: 可见模式（HEADLESS=false）会显示浏览器窗口，你可以看到所有操作；无头模式（HEADLESS=true）在后台运行，看不到界面。

## 注意事项

1. 首次使用需要扫码登录
2. 建议先用可见模式测试，确认无误后再切换到无头模式
3. 模拟真人操作速度，不要设置太快的输入速度
4. 小红书有反爬虫机制，请合理使用

## License

MIT
