"""测试翻译模块"""
from __future__ import annotations

import pytest
from unittest.mock import Mock, patch

from aicut.translator import Translator, TranslatedSegment, _sleep_backoff
from aicut.config import TranslationConfig


def test_translated_segment_dataclass():
    """测试TranslatedSegment数据类"""
    seg = TranslatedSegment(index=1, src_text="Hello", dst_text="你好")
    assert seg.index == 1
    assert seg.src_text == "Hello"
    assert seg.dst_text == "你好"


def test_translator_initialization():
    """测试翻译器初始化"""
    config = TranslationConfig(target_lang="ja", batch_size=20)
    translator = Translator(config)
    
    assert translator.config.target_lang == "ja"
    assert translator.config.batch_size == 20


def test_sleep_backoff():
    """测试退避策略"""
    import time
    
    start = time.time()
    _sleep_backoff(0.01, 1)  # 很小的时间避免测试太慢
    end = time.time()
    
    assert end - start >= 0.01


def test_translator_skip_if_no_segments():
    """测试空段落时跳过翻译"""
    config = TranslationConfig()
    translator = Translator(config)
    
    result = translator.translate_if_needed([], "/tmp", force=False)
    assert result == []


@patch('aicut.translator._translate_deepseek')
def test_translator_deepseek_integration(mock_translate_deepseek, tmp_path):
    """测试DeepSeek翻译集成"""
    config = TranslationConfig(provider="deepseek", batch_size=2)
    translator = Translator(config)
    
    # 模拟段落
    class MockSegment:
        def __init__(self, idx, text):
            self.index = idx
            self.text = text
    
    segments = [
        MockSegment(1, "Hello"),
        MockSegment(2, "World")
    ]
    
    # 模拟翻译结果
    mock_translate_deepseek.return_value = ["你好", "世界"]
    
    result = translator.translate_if_needed(segments, tmp_path, force=True)
    
    assert len(result) == 2
    assert result[0].dst_text == "你好"
    assert result[1].dst_text == "世界"

