from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import Mock

from aicut.subtitles import SubtitleManager, AlignedSegment, ParsedSegment, parse_srt_to_segments
from aicut.config import SubtitleConfig


class MockSegment:
    def __init__(self, i: int, st: float, et: float, txt: str) -> None:
        self.index = i
        self.start = st
        self.end = et
        self.text = txt


class MockTranslated:
    def __init__(self, src: str, dst: str) -> None:
        self.src_text = src
        self.dst_text = dst


def test_aligned_segment_dataclass():
    """测试AlignedSegment数据类"""
    seg = AlignedSegment(
        index=1,
        start=0.0,
        end=1.5,
        src_text="Hello",
        dst_text="你好"
    )
    assert seg.index == 1
    assert seg.start == 0.0
    assert seg.dst_text == "你好"


def test_subtitle_manager_generate_srt_files(tmp_path):
    """测试字幕管理器生成SRT文件"""
    config = SubtitleConfig(make_srt="all")
    manager = SubtitleManager(config)
    
    segments = [
        MockSegment(1, 0.0, 1.2, "Hello"),
        MockSegment(2, 1.3, 2.0, "World"),
    ]
    
    zh_segments = [
        MockTranslated("Hello", "你好"),
        MockTranslated("World", "世界"),
    ]
    
    srt_paths = manager.generate_srt_files(segments, zh_segments, tmp_path)
    
    # 检查生成的文件
    assert "en" in srt_paths
    assert "zh" in srt_paths
    assert "bi" in srt_paths
    
    # 检查文件存在
    assert srt_paths["en"].exists()
    assert srt_paths["zh"].exists()
    assert srt_paths["bi"].exists()
    
    # 检查内容
    en_content = srt_paths["en"].read_text()
    assert "Hello" in en_content
    assert "World" in en_content


def test_subtitle_manager_with_aligned_segments(tmp_path):
    """测试使用AlignedSegment的字幕生成"""
    config = SubtitleConfig(make_srt="bi")
    manager = SubtitleManager(config)
    
    segments = [MockSegment(1, 0.0, 1.5, "Test")]
    zh_segments = [MockTranslated("Test", "测试")]
    
    srt_paths = manager.generate_srt_files(segments, zh_segments, tmp_path)
    
    bi_content = srt_paths["bi"].read_text()
    assert "测试" in bi_content
    assert "Test" in bi_content


def test_parse_srt_to_segments(tmp_path):
    """测试SRT文件解析"""
    srt_file = tmp_path / "test.srt"
    srt_content = """1
00:00:00,000 --> 00:00:01,200
Hello

2
00:00:01,300 --> 00:00:02,000
World
"""
    srt_file.write_text(srt_content, encoding="utf-8")
    
    segments = parse_srt_to_segments(srt_file)
    assert len(segments) == 2
    assert segments[0].text == "Hello"
    assert segments[1].text == "World"
    assert segments[0].start == 0.0
    assert segments[1].end == 2.0


def test_subtitle_config_skip_generation(tmp_path):
    """测试跳过字幕生成的配置"""
    config = SubtitleConfig(make_srt="none")
    manager = SubtitleManager(config)
    
    segments = [MockSegment(1, 0.0, 1.0, "Test")]
    srt_paths = manager.generate_srt_files(segments, None, tmp_path)
    
    # make_srt="none" 时应该不生成任何文件
    assert len(srt_paths) == 0

