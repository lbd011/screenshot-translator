"""简单的 OCR 测试脚本"""
import sys
from pathlib import Path
from PIL import Image

# 确保临时目录存在
temp_dir = Path("temp_ocr")
temp_dir.mkdir(exist_ok=True)

# 测试图片路径
test_image = Path(r"C:\Users\18146\Desktop\6f18f2bc-a789-45e1-8192-ed79f14bff66.png")

if not test_image.exists():
    print(f"测试图片不存在: {test_image}")
    sys.exit(1)

print(f"加载测试图片: {test_image}")
img = Image.open(test_image)
print(f"图片尺寸: {img.size}")

# 测试 OCR 引擎
from core.ocr import OCREngine

try:
    ocr = OCREngine(tesseract_path=r'D:\develop\python.project\tesseract.exe')
    print("OCR 引擎初始化成功")
    
    result = ocr.recognize(img)
    print(f"\n识别结果:")
    print(f"检测到 {len(result)} 个文本块")
    
    for i, block in enumerate(result, 1):
        print(f"\n文本块 {i}:")
        print(f"  位置: ({block.x}, {block.y})")
        print(f"  尺寸: {block.width}x{block.height}")
        print(f"  置信度: {block.confidence:.2f}")
        print(f"  文本: {block.text}")
    
    print("\n测试成功!")
    
except Exception as e:
    print(f"测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
