"""测试异常模块"""
from __future__ import annotations

import pytest

from aicut.exceptions import (
    AicutError,
    ProcessingError,
    ConfigError,
    TranscriptionError,
    TranslationError,
    VideoProcessingError,
    SubtitleError
)


def test_base_exception():
    """测试基础异常"""
    with pytest.raises(AicutError):
        raise AicutError("Base error")


def test_processing_error_inheritance():
    """测试处理错误继承关系"""
    assert issubclass(ProcessingError, AicutError)
    assert issubclass(TranscriptionError, ProcessingError)
    assert issubclass(TranslationError, ProcessingError)
    assert issubclass(VideoProcessingError, ProcessingError)
    assert issubclass(SubtitleError, ProcessingError)


def test_config_error():
    """测试配置错误"""
    with pytest.raises(ConfigError):
        raise ConfigError("Invalid configuration")


def test_video_processing_error():
    """测试视频处理错误"""
    with pytest.raises(VideoProcessingError) as exc_info:
        raise VideoProcessingError("Video processing failed")
    
    assert "Video processing failed" in str(exc_info.value)


def test_error_chaining():
    """测试错误链"""
    original = ValueError("Original error")
    
    with pytest.raises(TranslationError) as exc_info:
        try:
            raise original
        except ValueError as e:
            raise TranslationError("Translation failed") from e
    
    assert exc_info.value.__cause__ == original