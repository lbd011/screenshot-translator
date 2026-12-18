#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试 OCR 模块
"""
import sys
from pathlib import Path
from PIL import Image
from core.ocr import OCREngine

def main():
    # 创建 OCR 引擎
    tesseract_path = r"D:\develop\python.project\tesseract.exe"
    tessdata_path = r"D:\develop\python.project\tessdata"
    
    engine = OCREngine(tesseract_path, tessdata_path)
    
    # 测试图片路径
    test_image_path = Path(r"C:\Users\18146\Desktop\6f18f2bc-a789-45e1-8192-ed79f14bff66.png")
    
    if not test_image_path.exists():
        print(f"测试图片不存在: {test_image_path}")
        print("请提供一个测试图片路径")
        return
    
    print(f"加载图片: {test_image_path}")
    image = Image.open(test_image_path)
    
    print("开始 OCR 识别...")
    text_blocks = engine.recognize(image)
    
    print(f"\n识别结果 (共 {len(text_blocks)} 个文本块):")
    print("-" * 50)
    
    for i, block in enumerate(text_blocks, 1):
        print(f"[{i}] 位置: ({block.x}, {block.y}), 大小: {block.width}x{block.height}")
        print(f"    置信度: {block.confidence:.2f}")
        print(f"    文本: {block.text}")
        print()

if __name__ == "__main__":
    main()
