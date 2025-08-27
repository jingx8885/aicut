from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

from .transcriber import Segment, Transcriber
from .translator import TranslatedSegment, Translator
from .subtitles import SubtitleManager
from .muxer import VideoProcessor
from .chapters import ChapterProcessor
from .config import (
    PipelineConfig, 
    generate_args_config
)


@dataclass
class PipelineResult:
    segments: list[Segment]
    zh_segments: list[TranslatedSegment] | None


def _default_out_dir(input_path: Path, root: Optional[Path]) -> Path:
    base = root or Path("outputs")
    name = input_path.stem
    out_dir = base / name
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def run_pipeline_with_config(config: PipelineConfig) -> PipelineResult:
    """
    使用配置对象运行主处理流程（新的对象接口）。
    """
    ip = config.input_media
    out = _default_out_dir(ip, config.output_dir)
    
    # 测试模式处理
    if config.test_mode:
        from .test_utils import extract_test_segment, extract_test_bgm_noize
        
        logger.info(f"🧪 测试模式已启用，只处理前{config.test_duration_minutes}分钟内容")
        
        # 创建测试目录
        test_dir = out / "test_segments"
        test_dir.mkdir(parents=True, exist_ok=True)
        
        # 提取主音频测试片段
        test_main = extract_test_segment(ip, config.test_duration_minutes, test_dir)
        
        # 提取BGM和白噪音测试片段（如果存在）
        test_bgm, test_noize = extract_test_bgm_noize(
            config.bgm.input_path, 
            config.noize.input_path if config.noize.enabled else None,
            config.test_duration_minutes, 
            test_dir
        )
        
        # 更新配置为测试片段
        ip = test_main
        if test_bgm:
            config.bgm.input_path = str(test_bgm)
        if test_noize:
            config.noize.input_path = str(test_noize)
        
        logger.info(f"测试模式：将使用测试片段 {ip} (时长 {config.test_duration_minutes}分钟)")
    
    # 1) 转写或恢复现有段落
    transcriber = Transcriber(config.transcribe)
    
    # 检查是否为纯BGM模式
    context = {
        'bgm_input': config.bgm.input_path,
        'make_srt': config.subtitle.make_srt,
        'mux': config.subtitle.mux,
        'hardsub': config.subtitle.hardsub,
        'slides_input': config.slides.input_dir,
    }
    
    if transcriber.check_skip_transcription(context):
        segments = []
    else:
        segments = transcriber.get_or_create_segments(ip, out)
    
    # 2) 翻译处理
    translator = Translator(config.translation)
    zh_translated = translator.translate_if_needed(segments, out, config.force)
    
    # 3) 生成SRT文件
    subtitle_manager = SubtitleManager(config.subtitle)
    srt_paths = subtitle_manager.generate_srt_files(segments, zh_translated, out)
    
    # 4) 视频处理流程
    video_processor = VideoProcessor(config.subtitle, config.bgm, config.slides, config.noize)
    final_product = video_processor.process_video_pipeline(ip, segments, srt_paths, out)
    
    # 5) 章节分割
    chapter_processor = ChapterProcessor(config.chapter)
    chapter_processor.handle_chapter_splitting(final_product, srt_paths, ip.stem)

    return PipelineResult(segments=segments, zh_segments=zh_translated)


def main(argv: Optional[list[str]] = None) -> None:
    config = generate_args_config(argv)
    
    run_pipeline_with_config(config)


if __name__ == "__main__":
    main()