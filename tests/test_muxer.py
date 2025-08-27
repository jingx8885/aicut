from __future__ import annotations

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from aicut.muxer import VideoProcessor, SubtitleStyle, managed_video_clip
from aicut.config import SubtitleConfig, BgmConfig, SlidesConfig, NoizeConfig
from aicut.exceptions import VideoProcessingError, SubtitleError


def test_subtitle_style_creation():
    """测试字幕样式创建"""
    config = SubtitleConfig(font_size=20, color="red")
    processor = VideoProcessor(config, BgmConfig(), SlidesConfig(), NoizeConfig())
    
    style = processor._create_subtitle_style()
    assert style.font_size == 20
    assert style.color == "red"
    assert style.method == "caption"


def test_resolve_font_linux(monkeypatch):
    """测试Linux字体解析"""
    config = SubtitleConfig()
    processor = VideoProcessor(config, BgmConfig(), SlidesConfig(), NoizeConfig())
    
    # 模拟Linux环境
    monkeypatch.setattr("os.name", "posix")
    
    # 模拟字体文件存在
    def mock_exists(self):
        return str(self) == "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    
    with patch("pathlib.Path.exists", mock_exists):
        font = processor._resolve_font(None)
        assert font == "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def test_resolve_font_fallback():
    """测试字体名称回退"""
    config = SubtitleConfig()
    processor = VideoProcessor(config, BgmConfig(), SlidesConfig(), NoizeConfig())
    
    # 模拟所有文件都不存在
    with patch("pathlib.Path.exists", return_value=False):
        font = processor._resolve_font(None)
        assert font in ["Arial", "DejaVu Sans", "Liberation Sans"]


def test_hardsub_clip_none_video():
    """测试视频为None时的错误处理"""
    config = SubtitleConfig()
    processor = VideoProcessor(config, BgmConfig(), SlidesConfig(), NoizeConfig())
    
    style = SubtitleStyle()
    srt_file = Path("/fake/path.srt")
    
    with pytest.raises(SubtitleError, match="Cannot add hardsub: video_clip is None"):
        processor._make_hardsub_clip(None, srt_file, style)


def test_managed_video_clip_context_manager(tmp_path):
    """测试视频文件上下文管理器"""
    # 创建一个假的视频文件
    fake_video = tmp_path / "test.mp4"
    fake_video.write_bytes(b"fake video data")
    
    mock_clip = Mock()
    mock_clip.close = Mock()
    
    with patch("aicut.muxer.VideoFileClip", return_value=mock_clip):
        with managed_video_clip(fake_video) as clip:
            assert clip == mock_clip
    
    # 验证资源被正确清理
    mock_clip.close.assert_called_once()

