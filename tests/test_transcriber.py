"""测试转写模块"""
from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from aicut.transcriber import Transcriber, Segment
from aicut.config import TranscribeConfig


def test_segment_dataclass():
    """测试Segment数据类"""
    seg = Segment(index=1, start=0.0, end=1.5, text="Hello world")
    assert seg.index == 1
    assert seg.start == 0.0
    assert seg.end == 1.5
    assert seg.text == "Hello world"


def test_transcriber_initialization():
    """测试转写器初始化"""
    config = TranscribeConfig(model="base", device="cpu")
    transcriber = Transcriber(config)
    
    assert transcriber.config.model == "base"
    assert transcriber.config.device == "cpu"
    assert transcriber._model is None


def test_check_skip_transcription_bgm_only():
    """测试BGM模式跳过转写"""
    config = TranscribeConfig()
    transcriber = Transcriber(config)
    
    context = {
        'bgm_input': '/path/to/bgm.mp3',
        'make_srt': 'none',
        'mux': 'none',
        'hardsub': 'none',
        'slides_input': None,
    }
    
    should_skip = transcriber.check_skip_transcription(context)
    assert should_skip is True


def test_check_skip_transcription_subtitle_needed():
    """测试需要字幕时不跳过转写"""
    config = TranscribeConfig()
    transcriber = Transcriber(config)
    
    context = {
        'bgm_input': '/path/to/bgm.mp3',
        'make_srt': 'en',  # 需要字幕
        'mux': 'none',
        'hardsub': 'none',
        'slides_input': None,
    }
    
    should_skip = transcriber.check_skip_transcription(context)
    assert should_skip is False


def test_get_or_create_segments_existing_file(tmp_path):
    """测试从现有文件恢复段落"""
    config = TranscribeConfig(force=False)
    transcriber = Transcriber(config)
    
    # 创建现有的SRT文件
    en_srt = tmp_path / "en.srt"
    srt_content = """1
00:00:00,000 --> 00:00:01,500
Hello world

2
00:00:01,500 --> 00:00:03,000
How are you?
"""
    en_srt.write_text(srt_content, encoding="utf-8")
    
    fake_input = tmp_path / "fake_input.mp4"
    
    segments = transcriber.get_or_create_segments(fake_input, tmp_path)
    
    assert len(segments) == 2
    assert segments[0].text == "Hello world"
    assert segments[1].text == "How are you?"
    assert segments[0].start == 0.0
    assert segments[1].end == 3.0


@patch('aicut.transcriber.whisper')
def test_get_or_create_segments_transcribe(mock_whisper, tmp_path):
    """测试执行转写"""
    config = TranscribeConfig(model="tiny", force=True)
    transcriber = Transcriber(config)
    
    # 模拟whisper模型和结果
    mock_model = Mock()
    mock_whisper.load_model.return_value = mock_model
    
    mock_result = {
        'segments': [
            {'id': 0, 'start': 0.0, 'end': 1.5, 'text': 'Hello world'},
            {'id': 1, 'start': 1.5, 'end': 3.0, 'text': 'How are you?'}
        ]
    }
    mock_model.transcribe.return_value = mock_result
    
    fake_input = tmp_path / "fake_input.mp4"
    fake_input.write_bytes(b"fake audio data")
    
    segments = transcriber.get_or_create_segments(fake_input, tmp_path)
    
    assert len(segments) == 2
    assert segments[0].text == "Hello world"
    assert segments[1].text == "How are you?"
    
    # 验证模型被正确加载和调用（whisper在新版本中需要device参数）
    mock_whisper.load_model.assert_called_once_with("tiny", device=None)
    mock_model.transcribe.assert_called_once()


def test_transcriber_model_lazy_loading():
    """测试模型懒加载"""
    config = TranscribeConfig()
    transcriber = Transcriber(config)
    
    # 初始时模型应该是None
    assert transcriber._model is None