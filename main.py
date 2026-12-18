"""
截图翻译工具 - Screenshot Translator
=====================================
一款基于 Python + PyQt6 的桌面截图翻译工具。

功能:
- 从剪贴板粘贴截图 / 打开图片文件 / 拖放图片
- OCR 自动识别图片中的英文文字
- 使用 Google Translate 翻译为中文
- 翻译结果覆盖在原图上 + 文本对照显示
- 支持复制翻译文本、保存翻译图片

快捷键:
- Ctrl+V: 粘贴截图
- Ctrl+T: 开始翻译
- Ctrl+O: 打开图片文件
- Ctrl+S: 保存翻译图片

依赖:
- Python 3.10+
- Tesseract OCR (需单独安装)
- PyQt6, Pillow, pytesseract, deep-translator
"""

import sys
import os
import traceback
import logging

# 将项目根目录加入 path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ─── 日志配置 ─────────────────────────────────────────
log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_path, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("screenshot-translator")


def global_exception_hook(exc_type, exc_value, exc_tb):
    """全局异常钩子，防止程序静默崩溃"""
    error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    logger.critical(f"未捕获的异常:\n{error_msg}")
    
    # 尝试弹出错误对话框
    try:
        from PyQt6.QtWidgets import QMessageBox, QApplication
        app = QApplication.instance()
        if app:
            QMessageBox.critical(
                None, "程序错误",
                f"发生了未预期的错误:\n\n{exc_value}\n\n详细信息已保存到 app.log"
            )
    except Exception:
        pass


# 安装全局异常钩子
sys.excepthook = global_exception_hook


def main():
    """应用入口"""
    logger.info("应用程序启动...")
    
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont
    
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei", 10))
    
    # 全局样式表
    app.setStyleSheet("""
        QMainWindow {
            background-color: #ffffff;
        }
        QStatusBar {
            background-color: #f0f0f0;
            color: #333;
            font-size: 12px;
            padding: 2px 8px;
        }
        QTabWidget::pane {
            border: 1px solid #ddd;
        }
        QTabBar::tab {
            padding: 6px 16px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background-color: #e8f0fe;
            border-bottom: 2px solid #4A90D9;
            font-weight: bold;
        }
        QScrollBar:vertical {
            width: 10px;
            background: #f5f5f5;
        }
        QScrollBar::handle:vertical {
            background: #ccc;
            border-radius: 5px;
            min-height: 30px;
        }
        QScrollBar::handle:vertical:hover {
            background: #aaa;
        }
    """)
    
    try:
        from ui.main_window import MainWindow
        window = MainWindow()
        window.show()
        logger.info("主窗口已显示，进入事件循环")
    except Exception as e:
        logger.error(f"创建主窗口失败: {e}")
        traceback.print_exc()
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(None, "启动失败", f"无法创建主窗口:\n{e}")
        sys.exit(1)
    
    exit_code = app.exec()
    logger.info(f"应用程序退出，退出码: {exit_code}")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
