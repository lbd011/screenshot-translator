"""
测试脚本：验证 OCR -> 翻译 -> 覆盖 全流程
"""
import sys
import os
import time
import logging

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("test")

TEST_IMAGE = r"D:\develop\python.project\screenshot-translator\bdc18945-9fe7-4251-b269-ff537bc2bc12.png"
TESSERACT_PATH = r"D:\develop\python.project\tesseract.exe"

def main():
    from PIL import Image
    from core.ocr import OCREngine
    from core.translator import TranslatorEngine
    from core.image_overlay import overlay_translations

    # 1. 加载图片
    logger.info("加载测试图片...")
    img = Image.open(TEST_IMAGE).convert("RGB")
    logger.info(f"图片尺寸: {img.width}x{img.height}")

    # 2. OCR 识别
    logger.info("开始 OCR 识别...")
    ocr = OCREngine(tesseract_path=TESSERACT_PATH, lang="eng")
    start = time.time()
    blocks = ocr.recognize(img)
    ocr_time = time.time() - start
    logger.info(f"OCR 完成，耗时: {ocr_time:.2f}s，识别到 {len(blocks)} 段文字")
    
    for i, block in enumerate(blocks):
        logger.info(f"  [{i+1}] \"{block.text}\" (置信度: {block.confidence:.0f}%)")

    if not blocks:
        logger.warning("没有识别到任何文字！")
        return

    # 3. 翻译（合并方式）
    logger.info("开始翻译（合并模式）...")
    translator = TranslatorEngine(source="en", target="zh-CN")
    texts = [b.text for b in blocks]
    
    start = time.time()
    translations = translator.translate_merged(texts)
    trans_time = time.time() - start
    logger.info(f"翻译完成，耗时: {trans_time:.2f}s")
    
    for i, (orig, trans) in enumerate(zip(texts, translations)):
        logger.info(f"  [{i+1}] EN: {orig}")
        logger.info(f"       CN: {trans}")

    # 4. 生成覆盖图片
    logger.info("生成翻译覆盖图片...")
    overlay_img = overlay_translations(
        img, blocks, translations,
        bg_color="#FFFFFF",
        text_color="#000000",
        padding=2,
    )
    
    output_path = os.path.join(os.path.dirname(TEST_IMAGE), "test_output_overlay.png")
    overlay_img.save(output_path)
    logger.info(f"覆盖图片已保存: {output_path}")

    # 5. 总结
    total_time = ocr_time + trans_time
    logger.info(f"总耗时: {total_time:.2f}s (OCR: {ocr_time:.2f}s, 翻译: {trans_time:.2f}s)")
    logger.info("测试完成!")


if __name__ == "__main__":
    main()
