"""CLI集成测试"""
from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from aicut.cli import PipelineResult, run_pipeline_with_config
from aicut.config import PipelineConfig, TranscribeConfig, SubtitleConfig


@pytest.mark.slow
def test_pipeline_result_dataclass():
    """测试PipelineResult数据类"""
    from aicut.transcriber import Segment
    from aicut.translator import TranslatedSegment
    
    segments = [Segment(1, 0.0, 1.5, "Hello")]
    zh_segments = [TranslatedSegment(1, "Hello", "你好")]
    
    result = PipelineResult(segments=segments, zh_segments=zh_segments)
    
    assert len(result.segments) == 1
    assert len(result.zh_segments) == 1
    assert result.segments[0].text == "Hello"
    assert result.zh_segments[0].dst_text == "你好"


def test_default_out_dir():
    """测试默认输出目录创建"""
    from aicut.cli import _default_out_dir
    
    input_path = Path("/fake/video.mp4")
    out_dir = _default_out_dir(input_path, None)
    
    expected = Path("outputs/video")
    assert out_dir == expected


def test_default_out_dir_with_root():
    """测试带根目录的输出目录"""
    from aicut.cli import _default_out_dir
    
    input_path = Path("/fake/video.mp4")
    root = Path("/custom/output")
    out_dir = _default_out_dir(input_path, root)
    
    expected = Path("/custom/output/video")
    assert out_dir == expected


@patch('aicut.cli.Transcriber')
@patch('aicut.cli.Translator')
@patch('aicut.cli.SubtitleManager')
@patch('aicut.cli.VideoProcessor')
@patch('aicut.cli.ChapterProcessor')
def test_run_pipeline_basic_flow(
    mock_chapter, mock_video, mock_subtitle, mock_translator, mock_transcriber, tmp_path
):
    """测试基本流水线流程"""
    # 创建假输入文件
    input_file = tmp_path / "test.mp4"
    input_file.write_bytes(b"fake video")
    
    config = PipelineConfig(
        input_media=input_file,
        transcribe=TranscribeConfig(),
        subtitle=SubtitleConfig(make_srt="en")
    )
    
    # 模拟各组件
    mock_transcriber_instance = Mock()
    mock_transcriber.return_value = mock_transcriber_instance
    mock_transcriber_instance.check_skip_transcription.return_value = False
    mock_transcriber_instance.get_or_create_segments.return_value = []
    
    mock_translator_instance = Mock()
    mock_translator.return_value = mock_translator_instance
    mock_translator_instance.translate_if_needed.return_value = []
    
    mock_subtitle_instance = Mock()
    mock_subtitle.return_value = mock_subtitle_instance
    mock_subtitle_instance.generate_srt_files.return_value = {}
    
    mock_video_instance = Mock()
    mock_video.return_value = mock_video_instance
    mock_video_instance.process_video_pipeline.return_value = tmp_path / "final.mp4"
    
    mock_chapter_instance = Mock()
    mock_chapter.return_value = mock_chapter_instance
    
    # 运行流水线
    result = run_pipeline_with_config(config)
    
    # 验证各组件被正确调用
    mock_transcriber_instance.get_or_create_segments.assert_called_once()
    mock_translator_instance.translate_if_needed.assert_called_once()
    mock_subtitle_instance.generate_srt_files.assert_called_once()
    mock_video_instance.process_video_pipeline.assert_called_once()
    mock_chapter_instance.handle_chapter_splitting.assert_called_once()
    
    assert result.segments == []
    assert result.zh_segments == []


def test_pipeline_config_dataclass():
    """测试流水线配置数据类"""
    from aicut.config import PipelineConfig
    
    config = PipelineConfig(
        input_media=Path("/fake/video.mp4"),
        test_mode=True,
        test_duration_minutes=1.5
    )
    
    assert config.input_media == Path("/fake/video.mp4")
    assert config.test_mode is True
    assert config.test_duration_minutes == 1.5