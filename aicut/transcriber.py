from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import whisper  # type: ignore
from .subtitles import parse_srt_to_segments

from .config import TranscribeConfig


logger = logging.getLogger(__name__)


@dataclass
class Segment:
    index: int
    start: float  # seconds
    end: float  # seconds
    text: str


class Transcriber:
    """转写器类，封装音频转写逻辑"""
    
    def __init__(self, config: TranscribeConfig):
        self.config = config
        self._model = None
    
    def get_or_create_segments(
        self,
        input_path: str | Path,
        out_dir: str | Path,
    ) -> List[Segment]:
        """
        处理转写或恢复现有段落。
        根据配置和现有文件判断是否需要转写。
        """
        ip = Path(input_path)
        out = Path(out_dir)
        en_srt_path = out / "en.srt"
        
        # 检查是否需要跳过转写（已有文件且不强制重跑）
        if en_srt_path.exists() and not self.config.force:
            logger.info("从现有文件恢复时间轴: %s", en_srt_path)
            parsed = parse_srt_to_segments(en_srt_path)
            return [Segment(index=p.index, start=p.start, end=p.end, text=p.text) for p in parsed]
        else:
            logger.info("开始转写音频...")
            return self._transcribe(ip)
    
    def check_skip_transcription(self, context: dict) -> bool:
        """
        检查是否应该跳过转写（如纯BGM模式）。
        
        Args:
            context: 包含bgm_input, make_srt, mux, hardsub, slides_input等上下文信息
        """
        return (
            context.get('bgm_input') is not None
            and context.get('make_srt') == "none"
            and context.get('mux') == "none"
            and context.get('hardsub') == "none"
            and context.get('slides_input') is None
        )
    
    def _transcribe(self, audio_file: str | Path) -> List[Segment]:
        """转写音频文件"""
        audio_file = Path(audio_file)
        if not audio_file.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_file}")

        logger.info("Loading model %s on device %s", self.config.model, self.config.device)
        
        # 延迟加载模型
        if self._model is None:
            device = self.config.device
            if device == "auto":
                device = None  # Let whisper auto-detect
            self._model = whisper.load_model(self.config.model, device=device)

        logger.info("Transcribing %s", audio_file)
        result = self._model.transcribe(
            str(audio_file),
            language=self.config.language,
            verbose=False,
        )

        segments: List[Segment] = []
        for i, seg in enumerate(result.get("segments", []), start=1):
            start = float(seg.get("start", 0.0))
            end = float(seg.get("end", 0.0))
            text = str(seg.get("text", "")).strip()
            segments.append(Segment(index=i, start=start, end=end, text=text))

        logger.info("Transcription done: %d segments", len(segments))
        return segments