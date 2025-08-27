from __future__ import annotations

import logging
import contextlib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional, Sequence
import os
from moviepy import ColorClip, CompositeAudioClip, CompositeVideoClip, TextClip, VideoFileClip  # type: ignore
from .subtitles import parse_srt_to_segments
from .exceptions import VideoProcessingError, SubtitleError
from .slides import SlideOptions, SlidesProcessor
from .bgm import BgmOptions, BgmProcessor
from .noize import NoizeProcessor
from .config import SubtitleConfig, BgmConfig, SlidesConfig, NoizeConfig

logger = logging.getLogger(__name__)


@contextlib.contextmanager
def managed_video_clip(file_path: str | Path):
    """视频文件的上下文管理器，确保资源正确释放"""
    clip = None
    try:
        clip = VideoFileClip(str(file_path))
        yield clip
    finally:
        if clip is not None:
            clip.close()


@dataclass
class SubtitleStyle:
    font: Optional[str] = None
    font_size: int = 18
    color: str = "white"
    stroke_color: Optional[str] = "black"
    stroke_width: int = 2
    method: str = "caption"  # caption wraps long lines
    bg_color: Optional[str] = None
    opacity: float = 1.0
    position: tuple[str, str] = ("center", "bottom")
    wrap_width_ratio: float = 0.86  # relative to video width
    margin_y: int = 2
    auto_font: bool = True
    # bilingual layout
    font2: Optional[str] = None
    font_size2: Optional[int] = None
    line_spacing: int = 10
    bg_opacity: float = 0.6
    bg_pad_x: int = 1
    bg_pad_y: int = 2


class VideoProcessor:
    """视频处理器，负责硬字幕、slides和BGM的合成"""
    
    def __init__(self, subtitle_config: SubtitleConfig, bgm_config: BgmConfig, slides_config: SlidesConfig, noize_config: NoizeConfig):
        self.subtitle_config = subtitle_config
        self.bgm_config = bgm_config
        self.slides_config = slides_config
        self.noize_config = noize_config
    
    def process_video_pipeline(
        self,
        input_path: str | Path,
        segments: Sequence["SegmentLike"],
        srt_paths: dict[str, Path],
        out_dir: str | Path,
    ) -> Path | None:
        """
        执行完整的视频处理流水线：slides → 硬字幕 → BGM
        """
        ip = Path(input_path)
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        
        video_name = ip.stem
        composed_clip = None
        base_fps = 24
        
        # 1) 构建slides基底或视频基底
        if self.slides_config.input_dir:
            slides_processor = SlidesProcessor(self.slides_config)
            composed_clip = slides_processor.process_slides_overlay(ip, segments)
        else:
            # 如果没有slides，直接加载原视频作为基底
            composed_clip = VideoFileClip(str(ip))
        
        # 2) 添加硬字幕
        if self.subtitle_config.hardsub in ("en", "zh", "bi"):
            srt_file = srt_paths[self.subtitle_config.hardsub]
            style = self._create_subtitle_style()
            composed_clip = self._make_hardsub_clip(composed_clip, srt_file, style)

        # 初始化处理器
        bgm_processor = BgmProcessor(self.bgm_config) if self.bgm_config.input_path else None
        noize_processor = NoizeProcessor(self.noize_config)
        
        # clip级处理：使用合成的clip
        if composed_clip is not None:
            try:
                out_fp = out / f"{video_name}.final.mp4"
                final_clip = self._process_clip_level_audio(composed_clip, bgm_processor, noize_processor)
                final_clip.write_videofile(str(out_fp), codec="libx264", audio_codec="aac", fps=base_fps)
                logger.info("✅ Successfully created final video: %s", out_fp)
                return out_fp
            except Exception as e:
                logger.error("Failed to process video: %s", e)
                raise VideoProcessingError(f"Video processing failed: {e}") from e
            finally:
                # 清理资源
                if composed_clip is not None:
                    try:
                        composed_clip.close()
                    except Exception as cleanup_error:
                        logger.warning("Failed to cleanup composed_clip: %s", cleanup_error)
        else:
            logger.error("No composed clip available for final video output")
            return None
    
    def _create_subtitle_style(self) -> SubtitleStyle:
        """根据配置创建字幕样式对象"""
        return SubtitleStyle(
            font=self.subtitle_config.font,
            font_size=self.subtitle_config.font_size,
            color=self.subtitle_config.color,
            stroke_color=self.subtitle_config.stroke_color,
            stroke_width=self.subtitle_config.stroke_width,
            method=self.subtitle_config.method,
            bg_color=self.subtitle_config.bg_color,
            opacity=self.subtitle_config.opacity,
            position=(self.subtitle_config.position_x, self.subtitle_config.position_y),
            wrap_width_ratio=self.subtitle_config.wrap_width_ratio,
            margin_y=self.subtitle_config.margin_y,
            line_spacing=self.subtitle_config.line_spacing,
        )
    
    def _make_hardsub_clip(self, video_clip: "VideoFileClip", srt_file: Path, style: SubtitleStyle) -> "CompositeVideoClip":
        """创建硬字幕视频clip"""
        logger.info("Adding hardsub from %s", srt_file)
        
        if video_clip is None:
            logger.error("video_clip is None, cannot add hardsub")
            raise SubtitleError("Cannot add hardsub: video_clip is None")
            
        # 解析SRT文件
        segments = parse_srt_to_segments(srt_file)
        if not segments:
            logger.warning("No segments found in SRT file %s", srt_file)
            return video_clip
        
        logger.info("🎬 Found %d subtitle segments to render", len(segments))
        
        # 获取视频尺寸
        w, h = video_clip.size
        
        # 创建字幕clips
        subtitle_clips = []
        for seg in segments:
            if not seg.text.strip():
                continue
            
            # 检查是否为双语字幕（包含换行）
            lines = seg.text.strip().split('\n')
            if len(lines) > 1:
                # 双语字幕处理
                txt_clip = self._create_bilingual_text_clip(lines, w, h, style, seg.start, seg.end)
            else:
                # 单语字幕处理
                txt_clip = self._create_single_text_clip(seg.text, w, h, style, seg.start, seg.end)
            
            if txt_clip:
                subtitle_clips.append(txt_clip)
        
        if not subtitle_clips:
            return video_clip
        # 合成所有clips
        return CompositeVideoClip([video_clip] + subtitle_clips)
    
    def _create_single_text_clip(self, text: str, video_w: int, video_h: int, style: SubtitleStyle, start: float, end: float) -> Optional["TextClip"]:
        """创建单语字幕clip"""
        txt_clip,bg = self._make_text_with_bg(text, video_w, style)
        # 设置位置
        txt_clip = txt_clip.with_duration(end - start).with_start(start)
        if style.position == ("center", "bottom"):
            txt_clip = txt_clip.set_position(('center', video_h - style.margin_y - txt_clip.h))
        else:
            txt_clip = txt_clip.set_position(style.position)
        
        return txt_clip
    
    def _make_text_with_bg(
        self,
        content: str,
        max_width: int,
        style
    ):
        chosen_font = self._resolve_font(style.font) if style.auto_font else style.font
        txt = TextClip(
            text=content,
            font=chosen_font or None,
            font_size=style.font_size,
            color=style.color,
            stroke_color=style.stroke_color,
            stroke_width=style.stroke_width,
            method=style.method or 'caption',
            size=(max_width, None),
            bg_color=style.bg_color,
        )
        # background box
        bg_w = txt.w + style.bg_pad_x * 2
        bg_h = txt.h + style.bg_pad_y * 2
        bg = ColorClip(size=(bg_w, bg_h), color=(0, 0, 0)).with_opacity(style.bg_opacity)
        return txt, bg
    
    def _create_bilingual_text_clip(self, lines: list[str], video_w: int, video_h: int, style: SubtitleStyle, start: float, end: float) -> Optional["CompositeVideoClip"]:
        """创建双语字幕clip"""
        if len(lines) < 2:
            return self._create_single_text_clip(lines[0], video_w, video_h, style, start, end)
        
        zh_text = lines[0].strip()  # 中文在上
        en_text = lines[1].strip()  # 英文在下
        max_w = int(video_w * style.wrap_width_ratio)
        zh_clip,zh_bg = self._make_text_with_bg(zh_text, max_w, style)
        en_clip,en_bg = self._make_text_with_bg(en_text, max_w, style)
        print(f'end:{end},start:{start}')
        zh_clip =zh_clip.with_duration(end - start).with_start(start)
        en_clip =en_clip.with_duration(end - start).with_start(start)
        # 计算位置（中文在上，英文在下）
        # total_height = zh_clip.h + en_clip.h + style.line_spacing
        # base_y = video_h - style.margin_y - total_height
        
        # zh_clip = zh_clip.with_position(('center', base_y))
        # en_clip = en_clip.with_position(('center', base_y + zh_clip.h + style.line_spacing))
        # print(f"base_y: {base_y},base_y + zh_clip.h + style.line_spacing:{base_y + zh_clip.h + style.line_spacing}")
        # positions centered
        x_bottom = int((video_w - zh_clip.w) / 2)
        y_bottom = int(video_h - zh_clip.h - style.margin_y)
        x_top = int((video_w - en_clip.w) / 2)
        y_top = int(y_bottom - style.line_spacing - en_clip.h)
        print(f"x_bottom: {x_bottom},y_bottom: {y_bottom},x_top: {x_top},y_top: {y_top}")
        # # background positions
        # # zh_bg = zh_bg.with_position((x_bottom - style.bg_pad_x, y_bottom - style.bg_pad_y))
        # # en_bg = en_bg.with_position((x_top - style.bg_pad_x, y_top - style.bg_pad_y))

        zh_clip = zh_clip.with_position((x_bottom, y_bottom)).with_opacity(style.opacity)
        en_clip = en_clip.with_position((x_top, y_top)).with_opacity(style.opacity)

        return CompositeVideoClip([zh_clip, en_clip])
    
    def _resolve_font(self, preferred: Optional[str]) -> Optional[str]:
        """解析字体路径"""
        # 如果提供了明确路径且存在，使用它
        if preferred:
            p = Path(preferred)
            if p.exists():
                return str(p)
                # 允许使用字体族名称
            if not any(preferred.lower().endswith(ext) for ext in (".ttf", ".otf", ".ttc")):
                return preferred

        # 尝试环境变量覆盖
        env_font = Path(str(os.environ.get("AICUT_FONT", ""))) if os.environ.get("AICUT_FONT") else None
        if env_font and env_font.exists():
            return str(env_font)
            
        # 跨平台字体候选
        candidates = []
        
        # Windows系统中文字体
        if os.name == 'nt':
            candidates.extend([
                "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/msyhl.ttc",
                "C:/Windows/Fonts/msyhbd.ttc",
                "C:/Windows/Fonts/simhei.ttf",
                "C:/Windows/Fonts/simsun.ttc",
                "C:/Windows/Fonts/simkai.ttf",
                "C:/Windows/Fonts/simfang.ttf",
                "C:/Windows/Fonts/NotoSansCJK-Regular.ttc",
                "C:/Windows/Fonts/SourceHanSansCN-Regular.otf",
            ])
        else:
            # Linux/macOS字体路径
            candidates.extend([
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 
                "/usr/share/fonts/truetype/noto-cjk/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.otf",
                "/System/Library/Fonts/Arial.ttf",  # macOS
                "/Library/Fonts/Arial.ttf",  # macOS
                "Arial",  # 系统字体名称
                "DejaVu Sans",  # Linux常见字体
                "Liberation Sans",  # Linux常见字体
            ])
        
        for font_path in candidates:
            # 如果是文件路径，检查存在性
            if font_path.startswith('/') or font_path.count(':') > 0:
                if Path(font_path).exists():
                    return font_path
            else:
                # 如果是字体名称，直接返回
                return font_path
        
        return None
    
    def _process_clip_level_audio(
        self, 
        video_clip, 
        bgm_processor: Optional[BgmProcessor], 
        noize_processor: NoizeProcessor
    ):
        """clip级三层音频处理"""
        voice_audio = video_clip.audio  # 主音轨
        duration = float(getattr(voice_audio, "duration", 0.0))
        bgm_audio = bgm_processor.get_audio(duration)
        noize_audio = noize_processor.get_audio(duration)
        return video_clip.with_audio(CompositeAudioClip([voice_audio, bgm_audio, noize_audio]))
    
    def _get_video_duration(self, video_path: Path) -> float:
        """获取视频时长"""
        with VideoFileClip(str(video_path)) as v:
            return float(v.duration or 0.0)


# 类型提示
class SegmentLike:  # pragma: no cover
    end: float