from __future__ import annotations

import re
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence
from loguru import logger
from .transcriber import Segment
from .subtitles import parse_srt_to_segments
from . import muxer
from moviepy import VideoFileClip 

@dataclass
class ChapterCue:
    start: float
    title: str


def _normalize_marker(marker: str) -> str:
    return marker.strip() or "Chapter"


def detect_chapter_cues(
    segments: Iterable[Segment],
    marker: str = "Chapter",
    min_gap: float = 60.0,
) -> List[ChapterCue]:
    """
    从字幕段落中识别章节起点。
    规则：匹配行首包含 marker（不区分大小写），如 "Chapter", "CHAPTER 1", "Chapter: Intro"。
    - 连续过近（< min_gap 秒）的起点会被去重。
    - 起点时间取对应段落的 start。
    """
    marker = _normalize_marker(marker)
    pattern = re.compile(rf"^\s*{re.escape(marker)}\b\s*(.*)$", re.IGNORECASE)

    cues: List[ChapterCue] = []
    last_t = -1e9
    for seg in segments:
        text = (seg.text or "").strip()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not lines:
            continue
        head = lines[0]
        m = pattern.match(head)
        if not m:
            continue
        title = m.group(0).strip()
        if seg.start - last_t >= float(min_gap):
            cues.append(ChapterCue(start=float(seg.start), title=title))
            last_t = float(seg.start)
    return cues


def detect_chapter_cues_from_srt(
    srt_file: Path,
    marker: str = "Chapter",
    min_gap: float = 60.0,
) -> List[ChapterCue]:
    parsed = parse_srt_to_segments(srt_file)
    segs: List[Segment] = [Segment(index=p.index, start=p.start, end=p.end, text=p.text) for p in parsed]
    return detect_chapter_cues(segs, marker=marker, min_gap=min_gap)


def _run_ffmpeg(args: Sequence[str]) -> None:
    proc = subprocess.run(list(args), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg split failed: {proc.stderr.strip()}")


def split_video_by_cues(
    input_video: Path,
    cues: List[ChapterCue],
    out_dir: Path,
    base_name: str,
    total_duration: float | None = None,
) -> List[Path]:
    """
    使用 ffmpeg 无重编码分割视频：每个章节 [cues[i], cues[i+1])，最后一段到 total_duration。
    若未提供 total_duration，将通过 MoviePy 读取。
    """
    if not cues:
        return []

    out_dir.mkdir(parents=True, exist_ok=True)

    # 计算结束时间
    if total_duration is None:
        with VideoFileClip(str(input_video)) as v:
                total_duration = float(v.duration or 0.0)

    # 补上末尾
    boundaries: List[float] = [c.start for c in cues]
    if total_duration and (not boundaries or boundaries[-1] < total_duration):
        boundaries.append(total_duration)
    boundaries.insert(0, 0.0)

    results: List[Path] = []
    # ffmpeg = muxer._ensure_ffmpeg()
    for i in range(len(boundaries) - 1):
        start = float(boundaries[i])
        end = float(boundaries[i + 1])
        if end - start <= 0.01:
            continue
        part = out_dir / f"{base_name}.ch{i+1:02d}.mp4"
        args = [
            "ffmpeg",
            "-y",
            "-ss",
            f"{start:.3f}",
            "-to",
            f"{end:.3f}",
            "-i",
            str(input_video),
            "-c",
            "copy",
            str(part),
        ]
        _run_ffmpeg(args)
        results.append(part)
    return results


class ChapterProcessor:
    """章节处理器，负责检测章节标记并分割视频"""
    
    def __init__(self, config):
        self.config = config
    
    def handle_chapter_splitting(
        self,
        final_product: str | Path | None,
        srt_paths: dict[str, Path],
        video_name: str,
    ) -> None:
        """
        处理章节分割逻辑，从SRT文件检测章节标记并分割视频。
        """
        if not (self.config.marker and final_product):
            return
            
        final_product = Path(final_product)
        if not final_product.exists():
            return
            
        try:
            # 优先使用双语字幕，然后中文，最后英文
            srt_file = (srt_paths.get("bi") or srt_paths.get("zh") or srt_paths.get("en"))
            if not srt_file:
                logger.warning("未找到任何SRT文件用于章节分割")
                return
                
            cues = detect_chapter_cues_from_srt(
                srt_file, 
                self.config.marker, 
                self.config.min_gap_seconds
            )
            if cues:
                logger.info("检测到 %d 个章节标记，开始分割视频", len(cues))
                split_video_by_cues(final_product, cues, final_product.parent, video_name)
            else:
                logger.info("未在字幕中找到章节标记")
        except Exception as exc:  # noqa: BLE001
            logger.warning("章节分割失败：%s", exc)


def handle_chapter_splitting(
    final_product: str | Path | None,
    srt_paths: dict[str, Path],
    chapter_marker: str | None,
    chapter_min_gap: float,
    video_name: str,
) -> None:
    """向后兼容的函数接口"""
    from .config import ChapterConfig
    config = ChapterConfig(marker=chapter_marker, min_gap_seconds=chapter_min_gap)
    processor = ChapterProcessor(config)
    processor.handle_chapter_splitting(final_product, srt_paths, video_name)




