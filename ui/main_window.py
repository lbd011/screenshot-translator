"""
主窗口 UI 模块
基于 PyQt6 构建的截图翻译工具主界面
"""

import sys
import os
from typing import List, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QLabel, QPushButton, QTextEdit, QFileDialog, QStatusBar,
    QToolBar, QMessageBox, QProgressBar, QApplication, QScrollArea,
    QComboBox, QCheckBox, QGroupBox, QSizePolicy, QTabWidget,
)
from PyQt6.QtGui import (
    QPixmap, QImage, QAction, QDragEnterEvent, QDropEvent,
    QKeySequence, QShortcut, QFont, QIcon, QPainter, QColor,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QByteArray

from PIL import Image

from core.ocr import OCREngine, TextBlock
from core.translator import TranslatorEngine
from core.image_overlay import overlay_translations, create_comparison_image
from utils.clipboard import (
    get_image_from_clipboard, pil_to_qpixmap, set_text_to_clipboard,
)
from utils.config import ConfigManager


class TranslateWorker(QThread):
    """后台翻译线程，避免阻塞 UI"""
    
    progress = pyqtSignal(int, str)   # (进度百分比, 状态文本)
    finished = pyqtSignal(list, list, object)  # (text_blocks, translations, overlay_image)
    error = pyqtSignal(str)

    def __init__(self, image: Image.Image, ocr_engine: OCREngine, translator: TranslatorEngine, config: ConfigManager):
        super().__init__()
        self.image = image
        self.ocr_engine = ocr_engine
        self.translator = translator
        self.config = config

    def run(self):
        try:
            self.progress.emit(10, "正在识别文字...")
            
            # OCR 识别
            text_blocks = self.ocr_engine.recognize(self.image)
            
            if not text_blocks:
                self.progress.emit(100, "未检测到文字")
                self.finished.emit([], [], None)
                return
            
            self.progress.emit(40, f"检测到 {len(text_blocks)} 段文字，正在翻译...")
            
            # 合并翻译：将所有文本拼成一段发送，只需 1 次 API 请求
            original_texts = [block.text for block in text_blocks]
            translations = self.translator.translate_merged(original_texts)
            
            self.progress.emit(92, "正在生成覆盖图片...")
            
            # 生成覆盖翻译的图片
            overlay_img = overlay_translations(
                self.image, text_blocks, translations,
                bg_color=self.config.get("overlay_bg_color", "#FFFFFF"),
                text_color=self.config.get("overlay_text_color", "#000000"),
                padding=self.config.get("overlay_padding", 2),
            )
            
            self.progress.emit(100, "翻译完成！")
            self.finished.emit(text_blocks, translations, overlay_img)
            
        except Exception as e:
            self.error.emit(str(e))


class ImageDisplayWidget(QLabel):
    """图片显示控件，支持拖放"""
    
    image_dropped = pyqtSignal(object)  # 传递 PIL Image
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #888;
                border-radius: 8px;
                background-color: #f5f5f5;
                color: #888;
                font-size: 14px;
            }
            QLabel:hover {
                border-color: #4A90D9;
                background-color: #eef5ff;
            }
        """)
        self.setText("📋 拖放图片到此处\n或点击上方按钮粘贴/打开图片")
        self._pixmap = None
        self._pil_image = None

    def set_pil_image(self, pil_image: Image.Image):
        """设置 PIL 图片并自适应缩放"""
        self._pil_image = pil_image
        self._pixmap = pil_to_qpixmap(pil_image)
        self._update_display()

    def _update_display(self):
        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_display()

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls() or event.mimeData().hasImage():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        mime = event.mimeData()
        
        if mime.hasImage():
            qimage = mime.imageData()
            if isinstance(qimage, QImage) and not qimage.isNull():
                from utils.clipboard import qimage_to_pil
                pil_img = qimage_to_pil(qimage)
                self.image_dropped.emit(pil_img)
                event.acceptProposedAction()
                return
        
        if mime.hasUrls():
            for url in mime.urls():
                path = url.toLocalFile()
                if path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.tiff')):
                    try:
                        pil_img = Image.open(path).convert("RGB")
                        self.image_dropped.emit(pil_img)
                        event.acceptProposedAction()
                        return
                    except Exception:
                        continue


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("📷 截图翻译工具 - Screenshot Translator")
        self.setMinimumSize(1000, 700)
        
        # 初始化配置
        self.config = ConfigManager()
        
        # 初始化引擎
        self.ocr_engine = OCREngine(
            tesseract_path=self.config.get("tesseract_path"),
            lang="eng",
        )
        self.translator = TranslatorEngine(
            source=self.config.get("source_lang", "en"),
            target=self.config.get("target_lang", "zh-CN"),
        )
        
        # 状态变量
        self.current_image: Optional[Image.Image] = None
        self.overlay_image: Optional[Image.Image] = None
        self.text_blocks: List[TextBlock] = []
        self.translations: List[str] = []
        self.worker: Optional[TranslateWorker] = None
        
        # 翻译历史
        self.history = []
        
        self._init_ui()
        self._init_shortcuts()
        
        # 恢复窗口大小
        w = self.config.get("window_width", 1200)
        h = self.config.get("window_height", 800)
        self.resize(w, h)

    def _init_ui(self):
        """初始化 UI 布局"""
        # ─── 工具栏 ───────────────────────────────────
        toolbar = QToolBar("工具栏")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(24, 24))
        toolbar.setStyleSheet("""
            QToolBar {
                spacing: 6px;
                padding: 4px;
                background-color: #fafafa;
                border-bottom: 1px solid #ddd;
            }
            QPushButton {
                padding: 6px 14px;
                border-radius: 4px;
                font-size: 13px;
                background-color: #fff;
                border: 1px solid #ccc;
            }
            QPushButton:hover {
                background-color: #e8f0fe;
                border-color: #4A90D9;
            }
            QPushButton:pressed {
                background-color: #d0e0f0;
            }
        """)
        self.addToolBar(toolbar)
        
        # 工具栏按钮
        self.btn_paste = QPushButton("📋 粘贴截图")
        self.btn_paste.setToolTip("从剪贴板粘贴截图 (Ctrl+V)")
        self.btn_paste.clicked.connect(self.on_paste)
        toolbar.addWidget(self.btn_paste)
        
        self.btn_open = QPushButton("📁 打开图片")
        self.btn_open.setToolTip("从文件打开图片")
        self.btn_open.clicked.connect(self.on_open_file)
        toolbar.addWidget(self.btn_open)
        
        toolbar.addSeparator()
        
        self.btn_translate = QPushButton("🔄 开始翻译")
        self.btn_translate.setToolTip("对当前图片进行 OCR 识别并翻译")
        self.btn_translate.setStyleSheet("""
            QPushButton {
                background-color: #4A90D9;
                color: white;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover { background-color: #3A7BC8; }
            QPushButton:pressed { background-color: #2A6BB8; }
            QPushButton:disabled { background-color: #aaa; }
        """)
        self.btn_translate.clicked.connect(self.on_translate)
        toolbar.addWidget(self.btn_translate)
        
        toolbar.addSeparator()
        
        self.btn_copy_text = QPushButton("📝 复制翻译文本")
        self.btn_copy_text.setToolTip("将所有翻译结果复制到剪贴板")
        self.btn_copy_text.clicked.connect(self.on_copy_text)
        self.btn_copy_text.setEnabled(False)
        toolbar.addWidget(self.btn_copy_text)
        
        self.btn_save = QPushButton("💾 保存翻译图")
        self.btn_save.setToolTip("保存覆盖翻译后的图片")
        self.btn_save.clicked.connect(self.on_save_overlay)
        self.btn_save.setEnabled(False)
        toolbar.addWidget(self.btn_save)
        
        # ─── 主内容区域 ─────────────────────────────────
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(8, 8, 8, 8)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # ─── 左侧：图片显示 ───────────────────────────
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 图片切换标签
        self.image_tabs = QTabWidget()
        self.image_tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #ccc; border-radius: 4px; }
            QTabBar::tab { padding: 6px 16px; font-size: 13px; }
            QTabBar::tab:selected { background-color: #e8f0fe; font-weight: bold; }
        """)
        
        self.img_original = ImageDisplayWidget()
        self.img_original.image_dropped.connect(self.on_image_loaded)
        
        self.img_overlay = ImageDisplayWidget()
        self.img_overlay.setAcceptDrops(False)
        self.img_overlay.setText("翻译覆盖图将显示在此处")
        
        self.image_tabs.addTab(self.img_original, "📷 原图")
        self.image_tabs.addTab(self.img_overlay, "🈶 翻译覆盖")
        
        left_layout.addWidget(self.image_tabs)
        
        splitter.addWidget(left_panel)
        
        # ─── 右侧：翻译结果 ───────────────────────────
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # 翻译结果标签页
        self.result_tabs = QTabWidget()
        self.result_tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #ccc; border-radius: 4px; }
            QTabBar::tab { padding: 6px 16px; font-size: 13px; }
            QTabBar::tab:selected { background-color: #e8f0fe; font-weight: bold; }
        """)
        
        # 对照视图
        comparison_widget = QWidget()
        comp_layout = QVBoxLayout(comparison_widget)
        
        self.txt_comparison = QTextEdit()
        self.txt_comparison.setReadOnly(True)
        self.txt_comparison.setFont(QFont("Microsoft YaHei", 11))
        self.txt_comparison.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                background-color: #fff;
            }
        """)
        comp_layout.addWidget(self.txt_comparison)
        
        self.result_tabs.addTab(comparison_widget, "📖 中英对照")
        
        # 纯翻译文本
        self.txt_translation = QTextEdit()
        self.txt_translation.setFont(QFont("Microsoft YaHei", 11))
        self.txt_translation.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                background-color: #fff;
            }
        """)
        self.result_tabs.addTab(self.txt_translation, "📝 纯翻译")
        
        # 原文
        self.txt_original = QTextEdit()
        self.txt_original.setReadOnly(True)
        self.txt_original.setFont(QFont("Consolas", 11))
        self.txt_original.setStyleSheet("""
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                background-color: #f9f9f9;
            }
        """)
        self.result_tabs.addTab(self.txt_original, "🔤 原文")
        
        right_layout.addWidget(self.result_tabs)
        
        splitter.addWidget(right_panel)
        
        # 设置左右比例
        splitter.setSizes([600, 400])
        
        # ─── 状态栏 ─────────────────────────────────
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        self.status_bar.showMessage("就绪 | 快捷键: Ctrl+V 粘贴截图, Ctrl+T 开始翻译")

    def _init_shortcuts(self):
        """初始化快捷键"""
        QShortcut(QKeySequence("Ctrl+V"), self, self.on_paste)
        QShortcut(QKeySequence("Ctrl+T"), self, self.on_translate)
        QShortcut(QKeySequence("Ctrl+O"), self, self.on_open_file)
        QShortcut(QKeySequence("Ctrl+S"), self, self.on_save_overlay)

    # ─── 事件处理 ─────────────────────────────────────

    def on_paste(self):
        """从剪贴板粘贴图片"""
        pil_img = get_image_from_clipboard()
        if pil_img:
            self.on_image_loaded(pil_img)
        else:
            self.status_bar.showMessage("⚠️ 剪贴板中没有图片", 3000)

    def on_open_file(self):
        """打开文件对话框选择图片"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图片文件", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff);;所有文件 (*)"
        )
        if file_path:
            try:
                pil_img = Image.open(file_path).convert("RGB")
                self.on_image_loaded(pil_img)
            except Exception as e:
                QMessageBox.warning(self, "打开失败", f"无法打开图片:\n{e}")

    def on_image_loaded(self, pil_image: Image.Image):
        """加载图片到显示区域"""
        self.current_image = pil_image
        self.img_original.set_pil_image(pil_image)
        self.image_tabs.setCurrentIndex(0)
        self.status_bar.showMessage(f"图片已加载: {pil_image.width}x{pil_image.height} px")

    def on_translate(self):
        """执行翻译"""
        if self.current_image is None:
            QMessageBox.information(self, "提示", "请先粘贴或打开一张图片")
            return
        
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "提示", "翻译正在进行中，请稍候...")
            return
        
        # 禁用翻译按钮
        self.btn_translate.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # 启动后台翻译线程
        self.worker = TranslateWorker(
            self.current_image, self.ocr_engine, self.translator, self.config
        )
        self.worker.progress.connect(self._on_translate_progress)
        self.worker.finished.connect(self._on_translate_finished)
        self.worker.error.connect(self._on_translate_error)
        self.worker.start()

    def _on_translate_progress(self, pct: int, msg: str):
        """翻译进度更新"""
        self.progress_bar.setValue(pct)
        self.status_bar.showMessage(msg)

    def _on_translate_finished(self, text_blocks: List[TextBlock], translations: List[str], overlay_img):
        """翻译完成回调"""
        self.text_blocks = text_blocks
        self.translations = translations
        self.overlay_image = overlay_img
        
        self.btn_translate.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if not text_blocks:
            self.status_bar.showMessage("⚠️ 未检测到英文文字", 5000)
            return
        
        # 显示翻译覆盖图
        if overlay_img:
            self.img_overlay.set_pil_image(overlay_img)
        
        # 填充翻译结果
        self._update_result_texts(text_blocks, translations)
        
        # 启用相关按钮
        self.btn_copy_text.setEnabled(True)
        self.btn_save.setEnabled(True)
        
        # 添加到历史
        self.history.append({
            "blocks": text_blocks,
            "translations": translations,
        })
        
        self.status_bar.showMessage(
            f"✅ 翻译完成！识别 {len(text_blocks)} 段文字", 5000
        )

    def _on_translate_error(self, error_msg: str):
        """翻译出错回调"""
        self.btn_translate.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.status_bar.showMessage(f"❌ 翻译失败: {error_msg}", 5000)
        QMessageBox.critical(self, "翻译错误", f"翻译过程中出现错误:\n\n{error_msg}")

    def _update_result_texts(self, text_blocks: List[TextBlock], translations: List[str]):
        """更新翻译结果文本"""
        # 中英对照
        comparison_html = ""
        for i, (block, trans) in enumerate(zip(text_blocks, translations)):
            comparison_html += (
                f'<div style="margin-bottom: 12px; padding: 8px; '
                f'border-left: 3px solid #4A90D9; background: #f8f9fa;">'
                f'<p style="color: #666; font-size: 11px; margin: 0;">段落 {i+1}</p>'
                f'<p style="color: #333; margin: 4px 0;"><b>EN:</b> {block.text}</p>'
                f'<p style="color: #1a73e8; margin: 4px 0;"><b>中:</b> {trans}</p>'
                f'</div>'
            )
        self.txt_comparison.setHtml(comparison_html)
        
        # 纯翻译
        pure_text = "\n".join(translations)
        self.txt_translation.setPlainText(pure_text)
        
        # 原文
        original_text = "\n".join(block.text for block in text_blocks)
        self.txt_original.setPlainText(original_text)

    def on_copy_text(self):
        """复制翻译文本到剪贴板"""
        if self.translations:
            text = "\n".join(self.translations)
            set_text_to_clipboard(text)
            self.status_bar.showMessage("✅ 翻译文本已复制到剪贴板", 3000)

    def on_save_overlay(self):
        """保存翻译覆盖图片"""
        if self.overlay_image is None:
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存翻译图片", "translated_image.png",
            "PNG 图片 (*.png);;JPEG 图片 (*.jpg);;所有文件 (*)"
        )
        if file_path:
            try:
                self.overlay_image.save(file_path)
                self.status_bar.showMessage(f"✅ 图片已保存: {file_path}", 5000)
            except Exception as e:
                QMessageBox.warning(self, "保存失败", f"保存图片时出错:\n{e}")

    def closeEvent(self, event):
        """窗口关闭时保存配置"""
        size = self.size()
        self.config.set("window_width", size.width())
        self.config.set("window_height", size.height())
        event.accept()
