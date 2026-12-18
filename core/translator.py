"""
翻译模块
使用 deep-translator 进行翻译
主要引擎: MyMemory (免费、无需 API key、限流宽松)
备选引擎: Google Translate (可能被限流)
"""

from deep_translator import MyMemoryTranslator, GoogleTranslator
from typing import List, Optional
import time
import logging

logger = logging.getLogger("screenshot-translator")

# 合并翻译时使用的分隔符
MERGE_DELIMITER = " ||| "


class TranslatorEngine:
    """翻译引擎"""

    # 语言代码映射（MyMemory 需要完整的语言代码如 en-US）
    LANG_MAP = {
        "en": "en-US",
        "zh": "zh-CN",
        "zh-CN": "zh-CN",
        "zh-TW": "zh-TW",
        "ja": "ja-JP",
        "ko": "ko-KR",
        "fr": "fr-FR",
        "de": "de-DE",
        "es": "es-ES",
        "ru": "ru-RU",
        "pt": "pt-PT",
        "it": "it-IT",
        "ar": "ar-SA",
        "hi": "hi-IN",
    }

    def __init__(self, source: str = "en", target: str = "zh-CN"):
        """
        初始化翻译引擎
        
        Args:
            source: 源语言代码
            target: 目标语言代码
        """
        self.source = source
        self.target = target
        
        # MyMemory 需要完整的语言代码
        mm_source = self.LANG_MAP.get(source, source)
        mm_target = self.LANG_MAP.get(target, target)
        
        self.translator = MyMemoryTranslator(source=mm_source, target=mm_target)
        self.engine_name = "MyMemory"
        
        logger.info(f"翻译引擎初始化: {self.engine_name} ({mm_source} -> {mm_target})")

    def _translate_with_retry(self, text: str, max_retries: int = 2) -> str:
        """
        带重试机制的翻译
        
        Args:
            text: 待翻译文本
            max_retries: 最大重试次数
            
        Returns:
            翻译结果
        """
        for attempt in range(max_retries):
            try:
                result = self.translator.translate(text.strip())
                return result if result else text
            except Exception as e:
                error_msg = str(e).lower()
                if "429" in error_msg or "too many" in error_msg or "rate" in error_msg:
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"翻译限流，等待 {wait_time}s 后重试 (第{attempt+1}次)")
                    time.sleep(wait_time)
                else:
                    logger.error(f"翻译错误: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(1)
                        continue
                    raise
        raise Exception("翻译重试次数已用尽")

    def translate(self, text: str) -> str:
        """
        翻译单段文本
        
        Args:
            text: 待翻译的文本
            
        Returns:
            翻译结果
        """
        if not text or not text.strip():
            return ""
        
        try:
            return self._translate_with_retry(text.strip())
        except Exception as e:
            logger.error(f"[翻译错误] {e}")
            return f"[翻译失败: {text}]"

    def translate_merged(self, texts: List[str]) -> List[str]:
        """
        合并翻译：将多段文本拼接成一段发送，减少 API 请求次数
        
        Args:
            texts: 待翻译文本列表
            
        Returns:
            翻译结果列表
        """
        if not texts:
            return []
        
        # 过滤空文本，记录哪些位置是空的
        valid_indices = []
        valid_texts = []
        for i, text in enumerate(texts):
            if text and text.strip():
                valid_indices.append(i)
                valid_texts.append(text.strip())
        
        if not valid_texts:
            return [""] * len(texts)
        
        # 合并所有有效文本
        merged_text = MERGE_DELIMITER.join(valid_texts)
        
        # MyMemory 单次请求限制约 500 字符（免费版）
        # 如果合并后太长，就分批翻译
        if len(merged_text) <= 450:
            return self._do_merged_translate(merged_text, valid_indices, len(texts), valid_texts)
        else:
            # 分批处理
            logger.info(f"合并文本过长 ({len(merged_text)} 字符)，分批翻译")
            return self._batch_merged_translate(valid_texts, valid_indices, len(texts))

    def _do_merged_translate(self, merged_text: str, valid_indices: List[int], total: int, original_texts: List[str]) -> List[str]:
        """执行一次合并翻译并拆分结果"""
        try:
            merged_result = self._translate_with_retry(merged_text)
            logger.info(f"合并翻译结果: {merged_result[:100]}...")
            
            # 尝试按分隔符拆分
            parts = merged_result.split("|||")
            parts = [p.strip() for p in parts if p.strip()]
            
            # 如果拆分数量匹配
            if len(parts) == len(valid_indices):
                # 将结果映射回原始位置
                results = [""] * total
                for idx, translation in zip(valid_indices, parts):
                    results[idx] = translation
                return results
            
            # 拆分数量不匹配，尝试其他分隔方式
            logger.warning(
                f"分隔符拆分数量不匹配: 期望 {len(valid_indices)}, 得到 {len(parts)}。"
                f"回退到逐条翻译"
            )
            return self._fallback_individual_translate(original_texts, valid_indices, total)
            
        except Exception as e:
            logger.error(f"合并翻译失败，回退到逐条翻译: {e}")
            return self._fallback_individual_translate(original_texts, valid_indices, total)

    def _batch_merged_translate(self, valid_texts: List[str], valid_indices: List[int], total: int) -> List[str]:
        """分批合并翻译（用于超长文本）"""
        chunks = []
        current_chunk = []
        current_len = 0
        
        for text in valid_texts:
            added_len = len(text) + len(MERGE_DELIMITER)
            if current_len + added_len > 400 and current_chunk:
                chunks.append(current_chunk)
                current_chunk = []
                current_len = 0
            current_chunk.append(text)
            current_len += added_len
        
        if current_chunk:
            chunks.append(current_chunk)
        
        all_translations = []
        for i, chunk in enumerate(chunks):
            merged = MERGE_DELIMITER.join(chunk)
            logger.info(f"翻译第 {i+1}/{len(chunks)} 批 ({len(merged)} 字符)")
            
            try:
                result = self._translate_with_retry(merged)
                parts = result.split("|||")
                parts = [p.strip() for p in parts if p.strip()]
                
                if len(parts) == len(chunk):
                    all_translations.extend(parts)
                else:
                    # 回退：逐条翻译这个 chunk
                    for text in chunk:
                        all_translations.append(self.translate(text))
                        time.sleep(0.5)
            except Exception:
                for text in chunk:
                    all_translations.append(self.translate(text))
                    time.sleep(0.5)
            
            # 批次间等待
            if i < len(chunks) - 1:
                time.sleep(1)
        
        # 映射回原始位置
        results = [""] * total
        for idx, translation in zip(valid_indices, all_translations):
            results[idx] = translation
        
        return results

    def _fallback_individual_translate(self, texts: List[str], valid_indices: List[int], total: int) -> List[str]:
        """回退方案：逐条翻译（带延迟避免限流）"""
        results = [""] * total
        for i, (idx, text) in enumerate(zip(valid_indices, texts)):
            if not text or not text.strip():
                continue
            results[idx] = self.translate(text)
            if i < len(texts) - 1:
                time.sleep(0.5)  # 每次间隔 0.5 秒
        return results
