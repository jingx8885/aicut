"""AI视频剪辑工具包"""

# 主要接口
from .cli import main as cli_main
from .config import (
    PipelineConfig,
    TranscribeConfig,
    TranslationConfig,
    SubtitleConfig,
    BgmConfig,
    SlidesConfig,
    ChapterConfig
)

# 处理器类
from .transcriber import Transcriber, Segment
from .translator import Translator, TranslatedSegment
from .subtitles import SubtitleManager, ParsedSegment
from .muxer import VideoProcessor, SubtitleStyle
from .bgm import BgmProcessor, BgmOptions
from .noize import NoizeProcessor, NoizeOptions
from .slides import SlidesProcessor, SlideOptions
from .chapters import ChapterProcessor

__all__ = [
    # CLI接口
    "cli_main",
    
    # 配置类
    "PipelineConfig",
    "TranscribeConfig",
    "TranslationConfig", 
    "SubtitleConfig",
    "BgmConfig",
    "SlidesConfig",
    "ChapterConfig",
    
    # 处理器类
    "Transcriber",
    "Translator",
    "SubtitleManager",
    "VideoProcessor",
    "BgmProcessor",
    "SlidesProcessor",
    "ChapterProcessor",
    "NoizeProcessor",
    
    # 数据类
    "Segment",
    "TranslatedSegment",
    "ParsedSegment",
    "SubtitleStyle",
    "BgmOptions",
    "SlideOptions",
    "NoizeOptions",
]