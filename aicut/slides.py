from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Literal, Sequence
from moviepy import (
    VideoFileClip, AudioFileClip, ImageClip, ColorClip, CompositeVideoClip
)
from moviepy.video.fx import Resize, FadeIn, FadeOut, CrossFadeIn
import os

from .config import SlidesConfig

logger = logging.getLogger(__name__)


FitMode = Literal["contain", "cover"]
BlinkMode = Literal["none", "fade"]
TransitionMode = Literal["none", "crossfade"]


@dataclass
class SlideOptions:
    images_dir: Path
    interval_seconds: float = 8.0
    align_window_seconds: float = 2.0
    fit_mode: FitMode = "contain"
    background_color: str = "#000000"
    blink: BlinkMode = "none"
    blink_rate_hz: float = 2.0
    blink_amp: float = 0.3
    transition: TransitionMode = "none"
    transition_duration: float = 0.5
    fade_duration: float = 0.3


class SlidesProcessor:
    """Slides处理器，负责图片序列到视频的转换和合成"""
    
    def __init__(self, config: SlidesConfig):
        self.config = config
    
    def process_slides_overlay(
        self,
        base_video: str | Path,
        segments: Iterable["SegLike"],
    ):
        """
        为基础视频添加slides图片序列，返回合成的MoviePy clip
        """
        # 检查是音频还是视频文件
        base_path = Path(base_video)
        audio_extensions = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'}
        
        if base_path.suffix.lower() in audio_extensions:
            # 音频文件：使用默认视频尺寸
            W, H = 1920, 1080  # 默认1080p
            with AudioFileClip(str(base_video)) as _audio:
                total_duration = float(_audio.duration or 0.0)
        else:
            # 视频文件
            with VideoFileClip(str(base_video)) as _base:
                W, H = _base.w, _base.h
                total_duration = float(_base.duration or 0.0)
        
        # 如果有segments，使用最后一个segment的end时间
        if segments:
            seg_list = list(segments)
            if seg_list:
                total_duration = max(total_duration, seg_list[-1].end)
        print(f"total_duration: {total_duration}")
        # 规划切换时间点
        schedule = self._plan_slide_schedule(segments, total_duration)
        
        # 构建slides视频clip
        slides_clip = self._build_slides_clip(
            images_dir=Path(self.config.input_dir),
            cuts=schedule,
            base_size=(W, H),
        )
        
        # 使用原音频
        if base_path.suffix.lower() in audio_extensions:
            # 音频文件直接使用
            orig_audio = AudioFileClip(str(base_video))
        else:
            # 视频文件提取音频
            orig_audio = AudioFileClip(str(base_video))
        
        composed_clip = slides_clip.with_audio(orig_audio)
        
        return composed_clip
    
    def _plan_slide_schedule(
        self,
        segments: Iterable["SegLike"],
        total_duration: float,
    ) -> List[float]:
        """
        规划slides切换时间点
        """
        if not segments:
            # 无segments时，按固定间隔切换
            schedule = []
            t = 0.0
            while t < total_duration:
                schedule.append(t)
                t += self.config.interval_seconds
            schedule.append(total_duration)
            return schedule
        
        schedule = [0.0]
        seg_list = list(segments)
        print(f"self.config.align_window_seconds: {self.config.align_window_seconds},self.config.interval_seconds:{self.config.interval_seconds}")
        for seg in seg_list:
            # 在segment边界附近寻找最佳切换点
            ideal_t = seg.end
            window_start = max(schedule[-1], ideal_t - self.config.align_window_seconds)
            window_end = ideal_t + self.config.align_window_seconds
            if ideal_t > total_duration or window_end > total_duration:
                break
            # 检查是否与上一个时间点间隔足够
            if window_start - schedule[-1] >= self.config.interval_seconds:
                schedule.append(ideal_t)
            elif window_end - schedule[-1] >= self.config.interval_seconds:
                schedule.append(window_end)
        
        # 确保覆盖到总时长
        if schedule[-1] < total_duration:
            schedule.append(total_duration)
        
        return schedule
    
    def _build_slides_clip(
        self,
        images_dir: Path,
        cuts: Sequence[float],
        base_size: tuple[int, int],
    ):
        """
        从图片和时间表构建MoviePy clip
        """
        W, H = base_size
        paths = self._list_images(images_dir)
        if len(cuts) < 2:
            raise ValueError("cuts must contain at least [0, end]")
        clips = []
        for idx in range(len(cuts) - 1):
            start_t = cuts[idx]
            end_t = cuts[idx + 1]
            dur = max(0.0, end_t - start_t)
            if dur <= 0.0:
                continue
            
            img_path = paths[idx % len(paths)]
            img = ImageClip(str(img_path))
            final_clip = self._smart_fit_image(img, (W, H), dur)
            
            final_clip = final_clip.with_duration(dur).with_start(start_t)
            
            # 添加效果
            if self.config.blink == "fade" and dur > 2 * self.config.fade_duration:
                final_clip = final_clip.with_effects([
                    FadeIn(self.config.fade_duration),
                    FadeOut(self.config.fade_duration)
                ])
            
            if self.config.transition == "crossfade" and idx > 0 and self.config.transition_duration > 0:
                try:
                    final_clip = final_clip.with_effects([CrossFadeIn(self.config.transition_duration)])
                except Exception:
                    pass  # crossfade可能不可用
            
            clips.append(final_clip)
        
        if not clips:
            # fallback: 创建一个黑色clip
            return ColorClip(size=base_size, color=(0, 0, 0)).with_duration(cuts[-1] if cuts else 1.0)
        
        return CompositeVideoClip(clips)
    
    def _list_images(self, images_dir: Path) -> List[Path]:
        """列出目录中的图片文件"""
        if not images_dir.exists():
            logger.warning("Images directory does not exist: %s", images_dir)
            return []
        
        extensions = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".webp"}
        paths = []
        for item in images_dir.iterdir():
            if item.is_file() and item.suffix.lower() in extensions:
                paths.append(item)
        
        # 按文件名排序
        paths.sort(key=lambda p: p.name.lower())
        return paths
    
    def _smart_fit_image(self, img_clip, target_size: tuple[int, int], duration: float):
        """
        智能适配图片到目标尺寸，不变形且美观
        
        支持多种模式：
        - smart_fit: 智能填充，优先不变形，必要时轻微裁剪
        - smart_crop: 智能裁剪，保证填满，选择最佳裁剪区域
        - contain: 完整显示，可能有黑边
        - cover: 填满屏幕，可能裁剪
        """
        target_w, target_h = target_size
        iw, ih = img_clip.w, img_clip.h
        
        if self.config.fit_mode == "contain":
            return self._fit_contain(img_clip, target_w, target_h)
        elif self.config.fit_mode == "cover":
            return self._fit_cover(img_clip, target_w, target_h)
        elif self.config.fit_mode == "smart_fit":
            return self._fit_smart(img_clip, target_w, target_h)
        elif self.config.fit_mode == "smart_crop":
            return self._fit_smart_crop(img_clip, target_w, target_h)
        else:
            # 默认使用smart_fit
            return self._fit_smart(img_clip, target_w, target_h)
    
    def _fit_contain(self, img_clip, target_w: int, target_h: int):
        """完整显示模式：保持宽高比，完整显示图片，可能有黑边"""
        iw, ih = img_clip.w, img_clip.h
        scale = min(target_w / iw, target_h / ih)
        
        new_w = int(iw * scale)
        new_h = int(ih * scale)
        
        try:
            resized_img = img_clip.with_effects([Resize((new_w, new_h))])
        except Exception:
            resized_img = img_clip
            new_w, new_h = iw, ih
        
        # 创建背景并居中
        bg = ColorClip(size=(target_w, target_h), color=self._hex_to_rgb(self.config.background_color))
        x = (target_w - new_w) // 2
        y = (target_h - new_h) // 2
        
        return CompositeVideoClip([bg, resized_img.with_position((x, y))])
    
    def _fit_cover(self, img_clip, target_w: int, target_h: int):
        """覆盖模式：保持宽高比，填满屏幕，可能裁剪"""
        iw, ih = img_clip.w, img_clip.h
        scale = max(target_w / iw, target_h / ih)
        
        new_w = int(iw * scale)
        new_h = int(ih * scale)
        
        try:
            resized_img = img_clip.with_effects([Resize((new_w, new_h))])
        except Exception:
            resized_img = img_clip
        
        # 如果需要裁剪，居中裁剪
        if new_w > target_w or new_h > target_h:
            x_offset = max(0, (new_w - target_w) // 2)
            y_offset = max(0, (new_h - target_h) // 2)
            
            try:
                # 使用crop效果裁剪
                from moviepy.video.fx import Crop
                resized_img = resized_img.with_effects([
                    Crop(x1=x_offset, y1=y_offset, 
                         x2=x_offset + target_w, y2=y_offset + target_h)
                ])
            except Exception:
                # 降级为resize
                try:
                    resized_img = resized_img.with_effects([Resize((target_w, target_h))])
                except Exception:
                    pass
        
        return resized_img
    
    def _fit_smart(self, img_clip, target_w: int, target_h: int):
        """
        智能适配模式：
        1. 优先保持宽高比不变形
        2. 如果图片太小，放大到合适尺寸
        3. 如果差异不大，优先填满屏幕
        4. 如果差异很大，优先完整显示
        """
        iw, ih = img_clip.w, img_clip.h
        
        # 计算宽高比
        img_ratio = iw / ih
        target_ratio = target_w / target_h
        
        # 计算两种缩放比例
        scale_to_width = iw / target_w   # 按宽度缩放
        scale_to_height = ih / target_h   # 按高度缩放
        scale_contain = min(scale_to_width, scale_to_height)  # contain模式的比例
        scale_cover = max(scale_to_width, scale_to_height)    # cover模式的比例
        print(f"scale_contain: {scale_contain},scale_cover: {scale_cover}")
        if scale_contain > 1.0:
            # 填充比例足够，使用contain模式（完整显示）
            return self._fit_contain(img_clip, target_w, target_h)
        else:
            # 填充比例不够，使用cover模式（填满屏幕）
            return self._fit_cover(img_clip, target_w, target_h)
    
    def _fit_smart_crop(self, img_clip, target_w: int, target_h: int):
        """
        智能裁剪模式：
        1. 总是填满屏幕
        2. 智能选择裁剪区域（支持焦点设置）
        3. 保持宽高比不变形
        """
        iw, ih = img_clip.w, img_clip.h
        
        # 计算缩放比例（确保填满）
        scale = max(target_w / iw, target_h / ih)
        
        new_w = int(iw * scale)
        new_h = int(ih * scale)
        
        # 先缩放
        try:
            resized_img = img_clip.with_effects([Resize((new_w, new_h))])
        except Exception:
            resized_img = img_clip
            new_w, new_h = iw, ih
        
        # 如果需要裁剪
        if new_w > target_w or new_h > target_h:
            x_offset, y_offset = self._calculate_crop_offset(
                new_w, new_h, target_w, target_h, self.config.crop_focus
            )
            
            try:
                from moviepy.video.fx import Crop
                resized_img = resized_img.with_effects([
                    Crop(x1=x_offset, y1=y_offset,
                         x2=x_offset + target_w, y2=y_offset + target_h)
                ])
            except Exception:
                # 降级处理
                logger.warning("裁剪失败，使用resize")
                try:
                    resized_img = resized_img.with_effects([Resize((target_w, target_h))])
                except Exception:
                    pass
        
        return resized_img
    
    def _calculate_crop_offset(self, img_w: int, img_h: int, target_w: int, target_h: int, focus: str) -> tuple[int, int]:
        """根据焦点计算裁剪偏移"""
        x_excess = max(0, img_w - target_w)
        y_excess = max(0, img_h - target_h)
        
        if focus == "center":
            x_offset = x_excess // 2
            y_offset = y_excess // 2
        elif focus == "top":
            x_offset = x_excess // 2
            y_offset = 0
        elif focus == "bottom":
            x_offset = x_excess // 2
            y_offset = y_excess
        elif focus == "left":
            x_offset = 0
            y_offset = y_excess // 2
        elif focus == "right":
            x_offset = x_excess
            y_offset = y_excess // 2
        else:
            # 默认居中
            x_offset = x_excess // 2
            y_offset = y_excess // 2
        
        return x_offset, y_offset
    
    def _hex_to_rgb(self, hex_color: str) -> tuple[int, int, int]:
        """将十六进制颜色转换为RGB元组"""
        s = hex_color.lstrip("#")
        if len(s) == 3:
            s = "".join(ch * 2 for ch in s)
        if len(s) != 6:
            return (0, 0, 0)
        try:
            r = int(s[0:2], 16)
            g = int(s[2:4], 16)
            b = int(s[4:6], 16)
            return (r, g, b)
        except Exception:
            return (0, 0, 0)


# typing helpers
class SegLike:  # pragma: no cover
    end: float