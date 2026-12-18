"""
OCR 文字识别模块
直接调用 Tesseract 命令行，避免 pytesseract 临时文件问题
"""

import subprocess
import os
import logging
from PIL import Image
from dataclasses import dataclass
from typing import List, Optional

logger = logging.getLogger("screenshot-translator")


@dataclass
class TextBlock:
    """识别到的文本块，包含位置信息"""
    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float
    font_size: int = 0

    @property
    def bbox(self):
        """返回边界框 (left, top, right, bottom)"""
        return (self.x, self.y, self.x + self.width, self.y + self.height)


class OCREngine:
    """OCR 识别引擎 - 直接调用 Tesseract"""

    def __init__(self, tesseract_path: Optional[str] = None, lang: str = "eng"):
        """
        初始化 OCR 引擎
        
        Args:
            tesseract_path: Tesseract 可执行文件路径
            lang: 识别语言，默认英文
        """
        if tesseract_path and os.path.exists(tesseract_path):
            self.tesseract_cmd = tesseract_path
        elif os.name == "nt":
            default_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            ]
            self.tesseract_cmd = None
            for path in default_paths:
                if os.path.exists(path):
                    self.tesseract_cmd = path
                    break
            if self.tesseract_cmd is None:
                # 尝试 PATH 中查找
                try:
                    result = subprocess.run(
                        ["where", "tesseract"],
                        capture_output=True, text=True, timeout=5
                    )
                    if result.returncode == 0:
                        self.tesseract_cmd = result.stdout.strip().split("\n")[0].strip()
                except Exception:
                    pass
        else:
            self.tesseract_cmd = "tesseract"
        
        self.lang = lang
        
        # 使用项目内的临时目录
        self.temp_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "temp_ocr"
        )
        os.makedirs(self.temp_dir, exist_ok=True)
        
        logger.info(f"OCR 引擎: tesseract={self.tesseract_cmd}, temp={self.temp_dir}")

    def recognize(self, image: Image.Image) -> List[TextBlock]:
        """
        识别图片中的文字，返回带位置信息的文本块列表
        直接调用 tesseract 命令行，避免 pytesseract 的临时文件问题
        使用 stdout=DEVNULL 避免命名管道问题
        """
        # 验证 tesseract 是否已配置
        if self.tesseract_cmd is None:
            raise RuntimeError(
                "Tesseract OCR 未找到。请确保：\n"
                "1. 已安装 Tesseract OCR 到 C:\\Program Files\\Tesseract-OCR\\\n"
                "2. 或者在 config.json 中设置正确的 tesseract_path\n"
                "3. 或者将 tesseract.exe 添加到系统 PATH 环境变量"
            )
        
        # 保存临时输入图片到项目临时目录
        input_path = os.path.join(self.temp_dir, "ocr_input.png")
        image.save(input_path)
        
        # TSV 输出路径（不含扩展名，tesseract 会自动加）
        output_base = os.path.join(self.temp_dir, "ocr_output")
        tsv_path = output_base + ".tsv"
        
        # 设置环境变量：TESSDATA_PREFIX 指向 tessdata 目录的父目录
        env = os.environ.copy()
        tesseract_dir = os.path.dirname(self.tesseract_cmd)
        env['TESSDATA_PREFIX'] = tesseract_dir
        
        # 构建命令 - 使用绝对路径，不设置 cwd
        cmd = [
            self.tesseract_cmd,
            input_path,
            output_base,
            "-l", self.lang,
            "tsv",  # 输出 TSV 格式
        ]
        
        logger.debug(f"Running: {' '.join(cmd)}")
        
        try:
            # 使用 DEVNULL 避免管道捕获问题，tesseract 的 stderr 输出到文件
            err_path = os.path.join(self.temp_dir, "tesseract_err.txt")
            with open(os.devnull, "w") as devnull, open(err_path, "w") as err_file:
                result = subprocess.run(
                    cmd,
                    stdout=devnull,
                    stderr=err_file,
                    timeout=30,
                )
            
            if result.returncode != 0:
                try:
                    with open(err_path, "r", encoding="utf-8", errors="replace") as f:
                        err_msg = f.read()
                    logger.error(f"Tesseract error (code {result.returncode}): {err_msg}")
                except Exception:
                    logger.error(f"Tesseract error (code {result.returncode})")
                return []
            
            # 读取 TSV 文件
            if not os.path.exists(tsv_path):
                logger.error(f"TSV file not found: {tsv_path}")
                return []
            
            with open(tsv_path, "r", encoding="utf-8") as f:
                tsv_data = f.read()
            
            return self._parse_tsv(tsv_data)
            
        except subprocess.TimeoutExpired:
            logger.error("Tesseract timeout")
            return []
        except Exception as e:
            logger.error(f"Tesseract exception: {e}")
            return []
        finally:
            # 清理临时文件
            for f in [input_path, tsv_path, os.path.join(self.temp_dir, "tesseract_err.txt")]:
                try:
                    if os.path.exists(f):
                        os.remove(f)
                except Exception:
                    pass

    def _parse_tsv(self, tsv_data: str) -> List[TextBlock]:
        """解析 Tesseract TSV 输出"""
        lines = tsv_data.strip().split("\n")
        if len(lines) < 2:
            return []
        
        # 解析表头
        headers = lines[0].split("\t")
        
        # 找到关键列的索引
        col_map = {h.lower(): i for i, h in enumerate(headers)}
        
        try:
            idx_level = col_map.get("level", 0)
            idx_block = col_map.get("block_num", 1)
            idx_par = col_map.get("par_num", 2)
            idx_line = col_map.get("line_num", 4)
            idx_left = col_map.get("left", 6)
            idx_top = col_map.get("top", 7)
            idx_width = col_map.get("width", 8)
            idx_height = col_map.get("height", 9)
            idx_conf = col_map.get("conf", 10)
            idx_text = col_map.get("text", 11)
        except Exception as e:
            logger.error(f"TSV column mapping error: {e}")
            return []
        
        # 按行分组
        lines_dict = {}
        for line in lines[1:]:
            fields = line.split("\t")
            if len(fields) <= max(idx_text, idx_conf):
                continue
            
            text = fields[idx_text].strip()
            try:
                conf = float(fields[idx_conf])
            except (ValueError, IndexError):
                continue
            
            if not text or conf < 30:
                continue
            
            try:
                block_num = int(fields[idx_block])
                par_num = int(fields[idx_par])
                line_num = int(fields[idx_line])
                left = int(fields[idx_left])
                top = int(fields[idx_top])
                width = int(fields[idx_width])
                height = int(fields[idx_height])
            except (ValueError, IndexError):
                continue
            
            line_key = (block_num, par_num, line_num)
            if line_key not in lines_dict:
                lines_dict[line_key] = []
            
            lines_dict[line_key].append({
                "text": text,
                "left": left,
                "top": top,
                "width": width,
                "height": height,
                "conf": conf,
            })
        
        # 合并同行文字块
        text_blocks = []
        for line_key, words in lines_dict.items():
            if not words:
                continue
            
            full_text = " ".join(w["text"] for w in words)
            left = min(w["left"] for w in words)
            top = min(w["top"] for w in words)
            right = max(w["left"] + w["width"] for w in words)
            bottom = max(w["top"] + w["height"] for w in words)
            avg_conf = sum(w["conf"] for w in words) / len(words)
            
            block = TextBlock(
                text=full_text,
                x=left,
                y=top,
                width=right - left,
                height=bottom - top,
                confidence=avg_conf,
                font_size=bottom - top,
            )
            text_blocks.append(block)
        
        logger.info(f"OCR 识别完成，找到 {len(text_blocks)} 个文本块")
        return text_blocks

    def _fallback_pytesseract(self, image: Image.Image) -> List[TextBlock]:
        """回退方案：使用 pytesseract（如果可用）"""
        try:
            import pytesseract
            import tempfile
            
            # 强制设置临时目录
            tempfile.tempdir = self.temp_dir
            os.environ["TMPDIR"] = self.temp_dir
            os.environ["TEMP"] = self.temp_dir
            os.environ["TMP"] = self.temp_dir
            
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
            
            data = pytesseract.image_to_data(
                image,
                lang=self.lang,
                output_type=pytesseract.Output.DICT
            )
            
            # 使用 pytesseract 返回的数据
            lines_dict = {}
            for i in range(len(data["text"])):
                text = data["text"][i].strip()
                conf = float(data["conf"][i])
                
                if not text or conf < 30:
                    continue
                
                line_key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
                if line_key not in lines_dict:
                    lines_dict[line_key] = []
                
                lines_dict[line_key].append({
                    "text": text,
                    "left": data["left"][i],
                    "top": data["top"][i],
                    "width": data["width"][i],
                    "height": data["height"][i],
                    "conf": conf,
                })
            
            text_blocks = []
            for line_key, words in lines_dict.items():
                if not words:
                    continue
                full_text = " ".join(w["text"] for w in words)
                left = min(w["left"] for w in words)
                top = min(w["top"] for w in words)
                right = max(w["left"] + w["width"] for w in words)
                bottom = max(w["top"] + w["height"] for w in words)
                avg_conf = sum(w["conf"] for w in words) / len(words)
                
                text_blocks.append(TextBlock(
                    text=full_text,
                    x=left, y=top,
                    width=right - left,
                    height=bottom - top,
                    confidence=avg_conf,
                    font_size=bottom - top,
                ))
            
            logger.info(f"pytesseract 回退成功，找到 {len(text_blocks)} 个文本块")
            return text_blocks
            
        except Exception as e:
            logger.error(f"pytesseract 回退也失败了: {e}")
            return []

    def recognize_text_only(self, image: Image.Image) -> str:
        """仅识别文字，返回纯文本"""
        blocks = self.recognize(image)
        return "\n".join(b.text for b in blocks)
