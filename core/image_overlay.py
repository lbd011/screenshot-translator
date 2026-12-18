"""
图像覆盖翻译模块
将翻译后的中文文字覆盖在原图英文位置上
"""

from PIL import Image, ImageDraw, ImageFont
from typing import List
import os


def find_best_font(size: int) -> ImageFont.FreeTypeFont:
    """
    尝试找到系统中文字体，返回最佳大小的字体
    
    Args:
        size: 期望的字体大小
        
    Returns:
        PIL ImageFont 对象
    """
    # Windows 常见中文字体路径
    font_paths = [
        r"C:\Windows\Fonts\msyh.ttc",       # 微软雅黑
        r"C:\Windows\Fonts\msyhbd.ttc",      # 微软雅黑粗体
        r"C:\Windows\Fonts\simhei.ttf",      # 黑体
        r"C:\Windows\Fonts\simsun.ttc",      # 宋体
        r"C:\Windows\Fonts\arial.ttf",       # Arial
    ]
    
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, max(size, 10))
            except Exception:
                continue
    
    # 回退到默认字体
    try:
        return ImageFont.truetype("arial.ttf", max(size, 10))
    except Exception:
        return ImageFont.load_default()


def overlay_translations(
    image: Image.Image,
    text_blocks: list,
    translations: List[str],
    bg_color: str = "white",
    text_color: str = "black",
    padding: int = 2,
) -> Image.Image:
    """
    将翻译后的文字覆盖在原图的对应位置上
    
    Args:
        image: 原始 PIL Image 对象
        text_blocks: OCR 识别出的 TextBlock 列表
        translations: 对应的翻译文本列表
        bg_color: 覆盖背景色
        text_color: 文字颜色
        padding: 文字内边距
        
    Returns:
        覆盖翻译后的新 Image 对象
    """
    # 创建副本，不修改原图
    result = image.copy()
    draw = ImageDraw.Draw(result)
    
    for block, translation in zip(text_blocks, translations):
        if not translation or not translation.strip():
            continue
        
        x, y = block.x, block.y
        w, h = block.width, block.height
        
        # 在原英文位置绘制半透明/不透明背景覆盖
        overlay_rect = [x - padding, y - padding, x + w + padding, y + h + padding]
        draw.rectangle(overlay_rect, fill=bg_color)
        
        # 根据区域高度自动调整字体大小
        font_size = max(int(h * 0.75), 10)
        font = find_best_font(font_size)
        
        # 绘制翻译文本
        draw.text((x + padding, y + padding), translation, fill=text_color, font=font)
    
    return result


def create_comparison_image(
    original: Image.Image,
    overlay: Image.Image,
    direction: str = "horizontal",
) -> Image.Image:
    """
    创建原图和翻译覆盖图的对比图
    
    Args:
        original: 原始图片
        overlay: 覆盖翻译后的图片
        direction: "horizontal" 左右排列, "vertical" 上下排列
        
    Returns:
        对比图片
    """
    if direction == "horizontal":
        total_width = original.width + overlay.width + 20
        total_height = max(original.height, overlay.height) + 40
        comparison = Image.new("RGB", (total_width, total_height), "white")
        comparison.paste(original, (0, 30))
        comparison.paste(overlay, (original.width + 20, 30))
        
        # 添加标签
        draw = ImageDraw.Draw(comparison)
        label_font = find_best_font(18)
        draw.text((10, 5), "Original / 原图", fill="gray", font=label_font)
        draw.text((original.width + 30, 5), "Translated / 翻译", fill="gray", font=label_font)
    else:
        total_width = max(original.width, overlay.width)
        total_height = original.height + overlay.height + 40
        comparison = Image.new("RGB", (total_width, total_height), "white")
        comparison.paste(original, (0, 30))
        comparison.paste(overlay, (0, original.height + 40))
        
        draw = ImageDraw.Draw(comparison)
        label_font = find_best_font(18)
        draw.text((10, 5), "Original / 原图", fill="gray", font=label_font)
        draw.text((10, original.height + 32), "Translated / 翻译", fill="gray", font=label_font)
    
    return comparison
