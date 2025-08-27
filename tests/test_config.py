"""测试配置模块"""
from __future__ import annotations

import pytest
from pathlib import Path
import tempfile
import yaml

from aicut.config import (
    TranscribeConfig, 
    TranslationConfig, 
    SubtitleConfig, 
    BgmConfig,
    PipelineConfig,
    load_config_from_yaml
)


def test_transcribe_config_defaults():
    """测试转写配置的默认值"""
    config = TranscribeConfig()
    assert config.model == "base"
    assert config.device == "auto"
    assert config.language is None
    assert not config.force


def test_translation_config_defaults():
    """测试翻译配置的默认值"""
    config = TranslationConfig()
    assert config.target_lang == "zh-CN"
    assert config.batch_size == 30


def test_subtitle_config_defaults():
    """测试字幕配置的默认值"""
    config = SubtitleConfig()
    assert config.make_srt == "all"
    assert config.hardsub == "none"
    assert config.font == "SimHei"
    assert config.font_size == 18
    assert config.color == "white"


def test_bgm_config_defaults():
    """测试BGM配置的默认值"""
    config = BgmConfig()
    assert config.input_path is None
    assert config.mode == "truncate"  # 修复：实际默认值是truncate
    assert config.gain_db == -14.0


def test_load_config_from_yaml(tmp_path):
    """测试从YAML文件加载配置"""
    config_data = {
        "transcribe": {
            "model": "large",
            "device": "cpu"
        },
        "translation": {
            "target_lang": "ja",
            "batch_size": 20
        },
        "subtitle": {
            "hardsub": "bi",
            "font_size": 24
        }
    }
    
    config_file = tmp_path / "test_config.yaml"
    with open(config_file, 'w') as f:
        yaml.dump(config_data, f)
    
    config_dict = load_config_from_yaml(config_file)
    
    assert config_dict["transcribe"]["model"] == "large"
    assert config_dict["transcribe"]["device"] == "cpu"
    assert config_dict["translation"]["target_lang"] == "ja" 
    assert config_dict["translation"]["batch_size"] == 20
    assert config_dict["subtitle"]["hardsub"] == "bi"
    assert config_dict["subtitle"]["font_size"] == 24


def test_config_with_input_media():
    """测试带输入媒体的配置"""
    media_path = Path("/fake/video.mp4")
    config = PipelineConfig(input_media=media_path)
    
    assert config.input_media == media_path
    assert not config.force
    assert not config.test_mode


def test_config_environment_variables(monkeypatch):
    """测试环境变量配置"""
    # 设置环境变量
    monkeypatch.setenv("AICUT_TR_BATCH", "50")
    monkeypatch.setenv("AICUT_TR_PROVIDER", "openai")
    
    # 创建新配置应该读取环境变量
    config = TranslationConfig()
    assert config.batch_size == 50
    assert config.provider == "openai"