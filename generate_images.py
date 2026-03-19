"""
使用 PIL 生成小红书风格卡片图片
"""

import os
import sys

# 确保可以导入 PIL
try:
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
except ImportError:
    print("需要安装 Pillow: pip install Pillow")
    sys.exit(1)

# 图片保存目录
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data", "images")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 配色方案
COLOR_SCHEMES = [
    {"bg": (255, 182, 193), "text": (80, 60, 80)},     # 粉色
    {"bg": (173, 216, 230), "text": (60, 80, 100)},    # 浅蓝
    {"bg": (255, 218, 185), "text": (100, 70, 50)},    # 桃色
    {"bg": (221, 160, 221), "text": (80, 50, 80)},     # 紫色
    {"bg": (144, 238, 144), "text": (50, 80, 50)},     # 浅绿
    {"bg": (255, 228, 181), "text": (120, 80, 40)},    # 杏色
    {"bg": (176, 224, 230), "text": (60, 80, 90)},     # 粉蓝
]

# 文章数据
ARTICLES = [
    {"day": 1, "title": "我感觉我的工资有点不对劲...", "keyword": "工资"},
    {"day": 2, "title": "我感觉我们部门的KPI有点不对劲...", "keyword": "KPI"},
    {"day": 3, "title": "我感觉我的同事有点不对劲...", "keyword": "同事"},
    {"day": 4, "title": "我感觉请假这件事有点不对劲...", "keyword": "请假"},
    {"day": 5, "title": "我感觉我们公司的会有点不对劲...", "keyword": "开会"},
    {"day": 6, "title": "我感觉加班这件事有点不对劲...", "keyword": "加班"},
    {"day": 7, "title": "我感觉离职这件事有点不对劲...", "keyword": "离职"},
]

def create_card_image(article, card_num, scheme):
    """创建单张卡片图片"""
    width, height = 1080, 1440  # 小红书推荐尺寸 3:4

    # 创建图片
    img = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # 绘制背景渐变效果
    bg_color = scheme["bg"]
    text_color = scheme["text"]

    for y in range(height):
        ratio = y / height
        r = int(bg_color[0] * (1 - ratio * 0.3))
        g = int(bg_color[1] * (1 - ratio * 0.3))
        b = int(bg_color[2] * (1 - ratio * 0.3))
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # 绘制装饰边框
    draw.rectangle([(30, 30), (width - 30, height - 30)], outline=(255, 255, 255), width=4)

    # 绘制内部装饰线
    draw.line([(60, 120), (width - 60, 120)], fill=(255, 255, 255, 180), width=2)
    draw.line([(60, height - 180), (width - 60, height - 180)], fill=(255, 255, 255, 180), width=2)

    # 加载字体
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 56)
        font_subtitle = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 40)
        font_text = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 36)
        font_small = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 28)
    except:
        font_title = ImageFont.load_default()
        font_subtitle = font_title
        font_text = font_title
        font_small = font_title

    # 绘制顶部标签
    tag = "#不对劲文学"
    tag_bbox = draw.textbbox((0, 0), tag, font=font_subtitle)
    tag_width = tag_bbox[2] - tag_bbox[0]
    draw.rectangle([(50, 50), (tag_width + 80, 100)], fill=(255, 255, 255, 200))
    draw.text((60, 55), tag, fill=text_color, font=font_subtitle)

    # 绘制卡片编号
    card_label = f"DAY {article['day']} - {card_num}/3"
    label_bbox = draw.textbbox((0, 0), card_label, font=font_small)
    label_width = label_bbox[2] - label_bbox[0]
    draw.text((width - label_width - 60, 55), card_label, fill=(255, 255, 255), font=font_small)

    # 绘制主标题
    title = article['title']
    if len(title) > 20:
        title = title[:20] + "..."

    title_bbox = draw.textbbox((0, 0), title, font=font_title)
    title_width = title_bbox[2] - title_bbox[0]

    # 如果标题太长，分行显示
    if title_width > width - 120:
        lines = textwrap.wrap(title, width=15)
        y_pos = 200
        for line in lines:
            line_bbox = draw.textbbox((0, 0), line, font=font_title)
            line_width = line_bbox[2] - line_bbox[0]
            draw.text(((width - line_width) / 2, y_pos), line, fill=text_color, font=font_title)
            y_pos += 70
    else:
        draw.text(((width - title_width) / 2, 200), title, fill=text_color, font=font_title)

    # 绘制关键词
    keyword = article['keyword']
    keyword_bbox = draw.textbbox((0, 0), keyword, font=font_text)
    keyword_width = keyword_bbox[2] - keyword_bbox[0]

    # 关键词背景框
    draw.rectangle(
        [((width - keyword_width) / 2 - 30, 400), ((width + keyword_width) / 2 + 30, 460)],
        fill=(255, 255, 255, 150)
    )
    draw.text(((width - keyword_width) / 2, 410), keyword, fill=text_color, font=font_text)

    # 绘制装饰图案（简单的几何形状）
    # 圆形装饰
    draw.ellipse([(width/2 - 150, 550), (width/2 + 150, 850)], outline=(255, 255, 255), width=3)
    draw.ellipse([(width/2 - 100, 600), (width/2 + 100, 800)], outline=(255, 255, 255, 180), width=2)

    # 绘制中间文字
    middle_text = "细思极恐"
    middle_bbox = draw.textbbox((0, 0), middle_text, font=font_text)
    middle_width = middle_bbox[2] - middle_bbox[0]
    draw.text(((width - middle_width) / 2, 680), middle_text, fill=(255, 255, 255), font=font_text)

    # 绘制底部信息
    footer_text = "职场打工人 | 引发共鸣"
    footer_bbox = draw.textbbox((0, 0), footer_text, font=font_small)
    footer_width = footer_bbox[2] - footer_bbox[0]
    draw.text(((width - footer_width) / 2, height - 150), footer_text, fill=(255, 255, 255, 200), font=font_small)

    # 保存图片
    filename = f"day_{article['day']}_card_{card_num}.png"
    output_path = os.path.join(OUTPUT_DIR, filename)
    img.save(output_path, quality=95)

    return output_path


def main():
    """生成所有图片"""
    print("=" * 50)
    print("开始生成小红书配图...")
    print("=" * 50)

    all_images = []

    for article in ARTICLES:
        print(f"\n生成 Day {article['day']} 图片...")

        for card_num in range(1, 4):
            scheme = COLOR_SCHEMES[(article['day'] + card_num) % len(COLOR_SCHEMES)]
            image_path = create_card_image(article, card_num, scheme)
            print(f"  生成: {image_path}")
            all_images.append(image_path)

    print("\n" + "=" * 50)
    print(f"完成！共生成 {len(all_images)} 张图片")
    print(f"保存位置: {OUTPUT_DIR}")
    print("=" * 50)


if __name__ == "__main__":
    main()