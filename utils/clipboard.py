"""
剪贴板工具模块
提供从剪贴板获取图片和文本的功能
"""

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
from PIL import Image
import io


def get_image_from_clipboard() -> Image.Image | None:
    """
    从剪贴板获取图片，返回 PIL Image 对象
    
    Returns:
        PIL Image 对象，如果剪贴板中没有图片则返回 None
    """
    app = QApplication.instance()
    if app is None:
        return None
    
    clipboard = app.clipboard()
    mime_data = clipboard.mimeData()
    
    if mime_data.hasImage():
        qimage = clipboard.image()
        if not qimage.isNull():
            return qimage_to_pil(qimage)
    
    return None


def get_text_from_clipboard() -> str:
    """
    从剪贴板获取文本
    
    Returns:
        剪贴板中的文本，如果没有则返回空字符串
    """
    app = QApplication.instance()
    if app is None:
        return ""
    return app.clipboard().text()


def qimage_to_pil(qimage: QImage) -> Image.Image:
    """
    将 QImage 转换为 PIL Image
    
    Args:
        qimage: Qt QImage 对象
        
    Returns:
        PIL Image 对象
    """
    # 使用 QBuffer（QIODevice）作为中间桥梁
    byte_array = QByteArray()
    buffer = QBuffer(byte_array)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    qimage.save(buffer, "PNG")
    buffer.close()
    
    # 从 QByteArray 转为 PIL Image
    png_data = bytes(byte_array)
    return Image.open(io.BytesIO(png_data)).convert("RGB")


def pil_to_qpixmap(pil_image: Image.Image) -> QPixmap:
    """
    将 PIL Image 转换为 QPixmap
    
    Args:
        pil_image: PIL Image 对象
        
    Returns:
        QPixmap 对象
    """
    # PIL Image -> bytes -> QByteArray -> QImage -> QPixmap
    byte_buffer = io.BytesIO()
    pil_image.save(byte_buffer, format="PNG")
    png_data = byte_buffer.getvalue()
    
    qimage = QImage()
    qimage.loadFromData(QByteArray(png_data))
    return QPixmap.fromImage(qimage)


def set_text_to_clipboard(text: str):
    """
    将文本复制到剪贴板
    
    Args:
        text: 要复制的文本
    """
    app = QApplication.instance()
    if app is not None:
        app.clipboard().setText(text)
