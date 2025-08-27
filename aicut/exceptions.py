"""AICUT 自定义异常类"""
from __future__ import annotations


class AicutError(Exception):
    """AICUT 基础异常"""
    pass


class ProcessingError(AicutError):
    """处理过程中的错误"""
    pass


class ConfigError(AicutError):
    """配置相关错误"""
    pass


class TranscriptionError(ProcessingError):
    """转写过程中的错误"""
    pass


class TranslationError(ProcessingError):
    """翻译过程中的错误"""
    pass


class VideoProcessingError(ProcessingError):
    """视频处理过程中的错误"""
    pass


class SubtitleError(ProcessingError):
    """字幕处理过程中的错误"""
    pass