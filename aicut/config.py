from __future__ import annotations

import os
import yaml
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional, Literal, Dict, Any

from .states import MakeSrtOpt, TrackOpt





@dataclass
class TranscribeConfig:
    """转写配置"""
    model: str = "base"
    device: str = "auto"
    language: Optional[str] = None
    force: bool = False


@dataclass
class TranslationConfig:
    """翻译配置"""
    target_lang: Optional[str] = "zh-CN"
    provider: str = field(default_factory=lambda: os.getenv("AICUT_TR_PROVIDER", "google"))
    openai_model: str = field(default_factory=lambda: os.getenv("AICUT_TR_OPENAI_MODEL", "gpt-4o-mini"))
    deepseek_model: str = field(default_factory=lambda: os.getenv("AICUT_TR_DEEPSEEK_MODEL", "deepseek-chat"))
    deepl_formality: Optional[str] = field(default_factory=lambda: os.getenv("AICUT_TR_DEEPL_FORMALITY"))
    glossary_path: Optional[str] = field(default_factory=lambda: os.getenv("AICUT_TR_GLOSSARY"))
    batch_size: int = field(default_factory=lambda: int(os.getenv("AICUT_TR_BATCH", "30")))


@dataclass
class SubtitleConfig:
    """字幕配置"""
    # 生成选项
    make_srt: MakeSrtOpt = "all"
    mux: TrackOpt = "none"
    hardsub: TrackOpt = "none"
    
    # 样式配置
    font: str = "SimHei"
    font_size: int = 18
    color: str = "white"
    stroke_color: str = "black"
    stroke_width: int = 2
    method: str = "caption"
    bg_color: str = "transparent"
    opacity: float = 1.0
    position_x: str = "center"  # left, center, right
    position_y: str = "bottom"  # top, center, bottom
    wrap_width_ratio: float = 0.86
    margin_y: int = 28
    line_spacing: int = 14
    force: bool = False


@dataclass
class BgmConfig:
    """背景音乐配置"""
    input_path: Optional[str | Path] = None
    mode: str = "truncate"  # truncate, loop
    gain_db: float = -14.0


@dataclass
class SlidesConfig:
    """图片序列配置"""
    input_dir: Optional[str | Path] = None
    interval_seconds: float = 300.0
    align_window_seconds: float = 60.0
    fit_mode: str = "smart_fit"  # contain, cover, smart_fit, smart_crop
    background_color: str = "#000000"
    # 智能适配参数
    auto_crop: bool = True  # 自动裁剪过大的图片
    preserve_aspect: bool = True  # 保持宽高比
    crop_focus: str = "center"  # 裁剪焦点: center, top, bottom, left, right
    min_fill_ratio: float = 0.8  # 最小填充比例，避免图片过小
    # 视觉效果
    blink: str = "soft"  # none, soft
    blink_rate_hz: float = 1.0
    blink_amp: float = 0.15
    transition: str = "crossfade"  # none, crossfade
    transition_duration: float = 0.5
    fade_duration: Optional[float] = None


@dataclass
class ChapterConfig:
    """章节分割配置"""
    marker: Optional[str] = field(default_factory=lambda: os.getenv("AICUT_CHAPTER_MARKER"))
    min_gap_seconds: float = field(default_factory=lambda: float(os.getenv("AICUT_CHAPTER_MIN_GAP", "60")))


@dataclass
class NoizeConfig:
    """白噪音配置"""
    enabled: bool = False
    input_path: Optional[str] = None
    mode: str = "loop"  # "truncate" | "loop"
    gain_db: float = -25.0
    mix_with_bgm: bool = True


@dataclass
class PipelineConfig:
    """主流程配置"""
    # 输入输出
    input_media: str | Path
    output_dir: Optional[str | Path] = None
    force: bool = False
    verbose: bool = True
    
    # 测试模式
    test_mode: bool = False
    test_duration_minutes: float = 2.0  # 测试模式时长（分钟）
    
    # 子配置
    transcribe: TranscribeConfig = field(default_factory=TranscribeConfig)
    translation: TranslationConfig = field(default_factory=TranslationConfig)
    subtitle: SubtitleConfig = field(default_factory=SubtitleConfig)
    bgm: BgmConfig = field(default_factory=BgmConfig)
    noize: NoizeConfig = field(default_factory=NoizeConfig)
    slides: SlidesConfig = field(default_factory=SlidesConfig)
    chapter: ChapterConfig = field(default_factory=ChapterConfig)

    def __post_init__(self):
        """后处理：将路径转换为Path对象"""
        self.input_media = Path(self.input_media)
        if self.output_dir:
            self.output_dir = Path(self.output_dir)
        if self.bgm.input_path:
            self.bgm.input_path = Path(self.bgm.input_path)
        if self.slides.input_dir:
            self.slides.input_dir = Path(self.slides.input_dir)


@dataclass
class AutoPipelineConfig:
    """自动流程配置（约定模式）"""
    auto_dir: str | Path
    output_dir: Optional[str | Path] = None
    
    # 基本配置
    transcribe: TranscribeConfig = field(default_factory=TranscribeConfig)
    translation: TranslationConfig = field(default_factory=TranslationConfig)
    subtitle: SubtitleConfig = field(default_factory=lambda: SubtitleConfig(
        make_srt="all", hardsub="bi"
    ))
    bgm: BgmConfig = field(default_factory=BgmConfig)
    slides: SlidesConfig = field(default_factory=SlidesConfig)
    chapter: ChapterConfig = field(default_factory=ChapterConfig)

    def __post_init__(self):
        """后处理：将路径转换为Path对象"""
        self.auto_dir = Path(self.auto_dir)
        if self.output_dir:
            self.output_dir = Path(self.output_dir)


def load_config_from_yaml(config_path: str | Path) -> Dict[str, Any]:
    """从YAML文件加载配置"""
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def save_config_to_yaml(config: PipelineConfig, config_path: str | Path) -> None:
    """保存配置到YAML文件"""
    config_path = Path(config_path)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 转换为字典，并移除不需要保存的字段
    config_dict = asdict(config)
    # 移除路径相关字段，这些通过命令行参数指定
    config_dict.pop('input_media', None)
    config_dict.pop('output_dir', None)
    config_dict.pop('force', None)
    config_dict.pop('verbose', None)
    
    # 移除子配置中的路径字段
    if 'bgm' in config_dict and config_dict['bgm']:
        config_dict['bgm'].pop('input_path', None)
    if 'slides' in config_dict and config_dict['slides']:
        config_dict['slides'].pop('input_dir', None)
    
    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config_dict, f, default_flow_style=False, allow_unicode=True)


def create_pipeline_config(
    input_media: str | Path,
    output_dir: Optional[str | Path] = None,
    config_file: Optional[str | Path] = None,
    force: bool = False,
    verbose: bool = False,
    test_mode: bool = False,
    test_duration_minutes: float = 2.0,
    # 路径覆盖参数
    bgm_input: Optional[str | Path] = None,
    noize_input: Optional[str | Path] = None,
    slides_input: Optional[str | Path] = None,
    **overrides
) -> PipelineConfig:
    """
    创建管道配置，支持从YAML文件加载基础配置，然后用路径参数覆盖。
    
    Args:
        input_media: 输入媒体文件路径（必需）
        output_dir: 输出目录（可选）
        config_file: YAML配置文件路径（可选）
        force: 强制重新处理
        verbose: 详细日志
        bgm_input: BGM输入路径（覆盖配置文件）
        slides_input: 图片目录路径（覆盖配置文件）
        **overrides: 其他覆盖参数
    """
    # 1. 加载基础配置
    if config_file and Path(config_file).exists():
        yaml_config = load_config_from_yaml(config_file)
    else:
        yaml_config = {}
    
    # 2. 创建默认配置对象
    config = PipelineConfig(
        input_media=input_media,
        output_dir=output_dir,
        force=force,
        verbose=verbose,
        test_mode=test_mode,
        test_duration_minutes=test_duration_minutes,
    )
    
    # 3. 从YAML配置更新
    if yaml_config:
        _update_config_from_dict(config, yaml_config)
    
    # 4. 路径参数覆盖
    if bgm_input is not None:
        config.bgm.input_path = bgm_input
    if noize_input is not None:
        config.noize.input_path = noize_input
        config.noize.enabled = True  # 如果提供了白噪音文件，自动启用
    if slides_input is not None:
        config.slides.input_dir = slides_input
    
    # 5. 其他参数覆盖
    for key, value in overrides.items():
        if hasattr(config, key):
            setattr(config, key, value)
        else:
            # 尝试设置到子配置
            _set_nested_config(config, key, value)
    
    return config


def _update_config_from_dict(config: PipelineConfig, config_dict: Dict[str, Any]) -> None:
    """从字典更新配置对象"""
    for section_name, section_data in config_dict.items():
        if hasattr(config, section_name) and isinstance(section_data, dict):
            section_obj = getattr(config, section_name)
            for key, value in section_data.items():
                if hasattr(section_obj, key):
                    setattr(section_obj, key, value)


def _set_nested_config(config: PipelineConfig, key: str, value: Any) -> None:
    """设置嵌套配置项"""
    parts = key.split('_', 1)
    if len(parts) == 2:
        section_name, field_name = parts
        if hasattr(config, section_name):
            section_obj = getattr(config, section_name)
            if hasattr(section_obj, field_name):
                setattr(section_obj, field_name, value)


def create_default_config(input_media: str | Path) -> PipelineConfig:
    """创建默认配置"""
    return PipelineConfig(input_media=input_media)

import argparse
import logging
from dataclasses import dataclass
from dotenv import load_dotenv  # type: ignore
from pathlib import Path


def _resolve_convention_paths(root: Path) -> tuple[Path, Path | None, Path | None, Path | None]:
    """按照约定查找 main.mp3、bgm.mp3、slides 目录和 noize.mp3。"""
    # 支持多种主文件格式
    main_candidates = ["main.mp3", "main.mp4", "main.wav", "main.m4a"]
    main = None
    for candidate in main_candidates:
        candidate_path = root / candidate
        if candidate_path.exists():
            main = candidate_path
            break
    
    if main is None:
        raise FileNotFoundError(f"未找到主音频文件，尝试了: {main_candidates}")
    
    bgm = root / "bgm.mp3"
    slides = root / "slide"  # 注意这里是slide不是slides
    noize = root / "noize.mp3"
    
    return (
        main, 
        bgm if bgm.exists() else None, 
        slides if slides.exists() else None, 
        noize if noize.exists() else None
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser("aicut", description="AI视频处理工具 - 支持YAML配置文件")
    
    # === 核心路径参数（经常变化） ===
    p.add_argument("--input", "-i", required=False, default=None, 
                   help="输入视频或音频文件路径；在 --auto-dir 模式下可省略")
    p.add_argument("--out-dir", "-o", default=None, 
                   help="输出根目录，默认 outputs/")
    p.add_argument("--bgm-input", default=None, 
                   help="背景音乐输入（视频或音频文件）")
    p.add_argument("--noize-input", default=None,
                   help="白噪音文件路径（视频或音频文件）")
    p.add_argument("--slides-input", default=None, 
                   help="图片目录路径（按文件名排序）")
    
    # === 配置文件支持 ===
    p.add_argument("--config", "-c", default=None, 
                   help="YAML配置文件路径，大部分参数从此文件读取")
    p.add_argument("--generate-config", action="store_true",
                   help="生成示例配置文件到当前目录")
    
    # === 控制参数 ===
    p.add_argument("--force", action="store_true", help="强制重跑各阶段")
    p.add_argument("--verbose", "-v", action="store_true", help="更详细日志")
    p.add_argument("--test", action="store_true",
                   help="测试模式：只处理前几分钟内容，快速验证配置")
    p.add_argument("--test-duration", type=float, default=2.0,
                   help="测试模式时长（分钟），默认2分钟")
    
    # === Auto模式 ===
    p.add_argument("--auto-dir", default=None,
                   help="自动模式：约定同目录下存在 main.mp4（主视频）、可选 bgm.mp4（BGM）、slides/（图片）")
    
    # === 可选覆盖参数（偶尔需要改变） ===
    overrides = p.add_argument_group("覆盖参数", "覆盖配置文件中的特定设置")
    overrides.add_argument("--model", help="Whisper模型名 (覆盖配置)")
    overrides.add_argument("--device", choices=["auto", "cpu", "cuda"], help="推理设备 (覆盖配置)")
    overrides.add_argument("--language", help="语种代码 (覆盖配置)")
    overrides.add_argument("--translate", help="目标语言，none关闭翻译 (覆盖配置)")
    overrides.add_argument("--hardsub", choices=["none", "en", "zh", "bi"], help="硬字幕类型 (覆盖配置)")
    return p


def generate_args_config(argv: Optional[list[str]] = None) -> str:
    load_dotenv()  # 优先加载 .env 覆盖环境变量
    parser = build_parser()
    args = parser.parse_args(argv)

    # 生成示例配置文件
    if args.generate_config:
        config_content = generate_example_config()
        config_path = Path("aicut.yaml")
        config_path.write_text(config_content, encoding='utf-8')
        print(f"已生成示例配置文件: {config_path.absolute()}")
        print("请根据需要修改配置文件，然后使用 --config 参数指定配置文件路径")
        return

    if args.auto_dir:
        # Auto模式：使用约定配置 (保持向后兼容)
        auto_dir = Path(args.auto_dir)
        main_video, bgm_media, slides_dir, noize_media = _resolve_convention_paths(auto_dir)
        
        # 使用新的配置系统
        config = create_pipeline_config(
            input_media=str(main_video),
            output_dir=args.out_dir,
            config_file=args.config,
            force=args.force,
            verbose=args.verbose,
            test_mode=getattr(args, 'test', False),
            test_duration_minutes=getattr(args, 'test_duration', 2.0),
            bgm_input=str(bgm_media) if bgm_media else None,
            slides_input=str(slides_dir) if (slides_dir and any(slides_dir.glob("*"))) else None,
            noize_input=str(noize_media) if noize_media else None,
            # 为Auto模式设置合理默认值
            subtitle_make_srt="all",
            subtitle_hardsub="bi",
        )
    else:
        # 标准模式：使用配置文件 + 路径参数
        if not args.input:
            parser.error("--input 必须提供（除非使用 --auto-dir）")
        
        # 构建覆盖参数
        overrides = {}
        if args.model:
            overrides['transcribe_model'] = args.model
        if args.device:
            overrides['transcribe_device'] = args.device
        if args.language:
            overrides['transcribe_language'] = args.language
        if args.translate:
            translate_to = None if args.translate.lower() == "none" else args.translate
            overrides['translation_target_lang'] = translate_to
        if args.hardsub:
            overrides['subtitle_hardsub'] = args.hardsub
        
        config = create_pipeline_config(
            input_media=args.input,
            output_dir=args.out_dir,
            config_file=args.config,
            force=args.force,
            verbose=args.verbose,
            test_mode=getattr(args, 'test', False),
            test_duration_minutes=getattr(args, 'test_duration', 2.0),
            bgm_input=args.bgm_input,
            noize_input=getattr(args, 'noize_input', None),
            slides_input=args.slides_input,
            **overrides
        )
    return config


def generate_example_config() -> str:
    """生成示例配置文件内容"""
    return '''# aicut 配置文件示例
# 大部分稳定参数在这里配置，路径参数通过命令行指定

# 转写配置
transcribe:
  model: "base"          # Whisper模型: tiny, base, small, medium, large
  device: "auto"         # 设备: auto, cpu, cuda
  language: null         # 语言代码，null为自动检测
  force: false          # 是否强制重新转写

# 翻译配置  
translation:
  target_lang: "zh-CN"   # 目标语言
  provider: "google"     # 翻译提供商: google, deepl, openai, deepseek
  openai_model: "gpt-4o-mini"
  deepseek_model: "deepseek-chat"
  deepl_formality: null  # DeepL文体: default, more, less
  glossary_path: null    # 术语表路径
  batch_size: 30         # 批处理大小

# 字幕配置
subtitle:
  make_srt: "all"        # 生成SRT: none, en, zh, bi, all
  mux: "none"           # 软字幕封装: none, en, zh, bi
  hardsub: "bi"         # 硬字幕: none, en, zh, bi
  
  # 字幕样式
  font: "SimHei"            # 字体路径，null使用系统默认
  font_size: 18         # 字号
  color: "white"        # 字体颜色
  stroke_color: "black" # 描边颜色
  stroke_width: 2       # 描边宽度
  method: "caption"     # 渲染方法
  bg_color: "transparent"  # 背景色，null为透明
  opacity: 1.0          # 不透明度 0-1
  position_x: "center"  # 水平位置: left, center, right
  position_y: "bottom"  # 垂直位置: top, center, bottom
  wrap_width_ratio: 0.86 # 换行宽度比例
  margin_y: 28          # 垂直边距
  line_spacing: 14      # 行间距

# BGM配置
bgm:
  # input_path: null    # BGM路径通过命令行指定
  mode: "truncate"      # 时长模式: truncate, loop
  gain_db: -14.0        # 音量调整(dB)

# 白噪音配置
noize:
  enabled: false        # 是否启用白噪音
  # input_path: null    # 白噪音文件路径通过命令行指定
  mode: "loop"          # 时长模式: truncate, loop
  gain_db: -25.0        # 音量调整(dB) - 建议很低
  mix_with_bgm: true    # 是否与BGM混合

# 图片序列配置
slides:
  # input_dir: null     # 图片目录通过命令行指定
  interval_seconds: 300.0      # 切换间隔秒
  align_window_seconds: 60.0   # 对齐窗口秒
  fit_mode: "smart_fit"        # 适配模式: contain, cover, smart_fit, smart_crop
  background_color: "#000000"  # 背景色
  # 智能适配参数
  auto_crop: true             # 自动裁剪过大图片
  preserve_aspect: true       # 保持宽高比
  crop_focus: "center"        # 裁剪焦点: center, top, bottom, left, right
  min_fill_ratio: 0.8         # 最小填充比例
  blink: "soft"               # 闪烁效果: none, soft
  blink_rate_hz: 1.0          # 闪烁频率
  blink_amp: 0.15             # 闪烁幅度
  transition: "crossfade"     # 过渡效果: none, crossfade
  transition_duration: 0.5    # 过渡时长
  fade_duration: null         # 淡入淡出时长

# 章节分割配置
chapter:
  marker: null          # 章节标记关键词，null禁用
  min_gap_seconds: 60.0 # 最小间隔秒数
'''
