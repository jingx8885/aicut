from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from moviepy import VideoFileClip, AudioFileClip, CompositeAudioClip
from moviepy.audio.fx import AudioLoop  # type: ignore
from .config import BgmConfig

logger = logging.getLogger(__name__)


BgmMode = Literal["truncate", "loop"]


@dataclass
class BgmOptions:
    mode: BgmMode = "loop"
    gain_db: float = -14.0


class BgmProcessor:
    """BGM处理器，负责背景音乐的混音"""
    
    def __init__(self, config: BgmConfig):
        self.config = config
    
    # def add_bgm_to_file(
    #     self,
    #     input_video: str | Path,
    #     duration_seconds: float,
    #     out_path: str | Path,
    # ) -> None:
    #     """
    #     使用 MoviePy 将 BGM 与原视频音频混音
    #     """
    #     out_path = Path(out_path)
    #     out_path.parent.mkdir(parents=True, exist_ok=True)

    #     with VideoFileClip(str(input_video)) as vclip:
    #         target_dur = float(duration_seconds or 0.0) or float(vclip.duration or 0.0)
            
    #         # 加载 BGM 音频
    #         bgm_audio = self._load_bgm_audio(target_dur)
            
    #         # 时长匹配
    #         bgm_filled = self._match_duration(bgm_audio, target_dur)
            
    #         # 音量调整
    #         bgm_scaled = self._adjust_volume(bgm_filled)
            
    #         # 混音
    #         voice = vclip.audio
    #         mixed = CompositeAudioClip([voice, bgm_scaled])
            
    #         out_video = vclip.with_audio(mixed)
    #         out_video.write_videofile(
    #             str(out_path),
    #             codec="libx264",
    #             audio_codec="aac",
    #         )
    
    def get_audio(self, duration):
        """
        为MoviePy clip添加BGM，返回混音后的clip
        """
        # 读取BGM源
        bgm_audio = self._load_audio(duration)
        
        # 时长匹配
        bgm_filled = self._match_duration_for_clip(bgm_audio, duration)
        
        # 增益调整
        bgm_adj = self._adjust_volume(bgm_filled)
 
        return bgm_adj
    
    def _load_audio(self, target_duration: float):
        
        """加载BGM音频"""
        return AudioFileClip(str(self.config.input_path)).subclipped(0, target_duration)

    
    def _match_duration(self, bgm_audio, target_duration: float):
        """为文件级处理匹配时长"""
        bgm_dur = float(bgm_audio.duration or 0.0)
        print(f"BGM duration: {bgm_dur}, target duration: {target_duration}")
        if self.config.mode == "loop" and bgm_dur > 0:
            # 循环模式：重复BGM直到覆盖目标时长
            if bgm_dur >= target_duration:
                # BGM够长，直接截断
                return bgm_audio.subclipped(0, target_duration)
            else:
                # BGM需要循环
                repeats = int((target_duration-0.0001 / bgm_dur)) + 1
                layers = [bgm_audio.with_start(k * bgm_dur) for k in range(repeats)]
                return CompositeAudioClip(layers).subclipped(0, target_duration)
        else:
            return bgm_audio.subclipped(0, target_duration)
    
    def _match_duration_for_clip(self, bgm_audio, duration: float):
        """为clip级处理匹配时长"""
        print(f"BGM duration: {duration},bgm_audio.duration: {bgm_audio.duration}")
        if self.config.mode == "loop":
            return bgm_audio.with_effects([AudioLoop(duration=duration)])
        else:
            return bgm_audio.with_duration(duration)
    
    def _adjust_volume(self, bgm_audio):
        """调整BGM音量"""
        gain = self._db_to_linear(self.config.gain_db)
        try:
            return bgm_audio.with_volume_scaled(gain)
        except Exception:
            logger.warning("with_volume_scaled 不可用，BGM 音量未缩放")
            return bgm_audio
    
    def _db_to_linear(self, gain_db: float) -> float:
        """dB转线性倍数"""
        return 10.0 ** (float(gain_db) / 20.0)