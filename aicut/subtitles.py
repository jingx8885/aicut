from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import srt  # type: ignore

from .config import SubtitleConfig


@dataclass
class Cue:
    index: int
    start: float  # seconds
    end: float  # seconds
    content: str


@dataclass
class ParsedSegment:
    index: int
    start: float
    end: float
    text: str


def _sec_to_td(seconds: float) -> _dt.timedelta:
    return _dt.timedelta(seconds=float(max(0.0, seconds)))


class SubtitleManager:
    """字幕管理器，处理SRT文件的生成和解析"""
    
    def __init__(self, config: SubtitleConfig):
        self.config = config
    
    def generate_srt_files(
        self,
        segments: Iterable["SegmentLike"],
        zh_segments: Iterable["TranslatedLike"] | None,
        out_dir: str | Path,
    ) -> dict[str, Path]:
        """
        根据转写和翻译段落生成SRT文件。
        返回生成的文件路径字典：{"en": Path, "zh": Path, "bi": Path}
        """
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        
        en_srt_path = out_dir / "en.srt"
        zh_srt_path = out_dir / "zh.srt"
        bi_srt_path = out_dir / "bi.srt"
        
        result_paths = {}
        
        # Build EN SRT if required
        if self.config.make_srt in ("en", "all", "bi"):
            if not en_srt_path.exists() or self.config.force:
                en_content = self._build_en_srt(segments)
                self._write_text(en_srt_path, en_content)
            result_paths["en"] = en_srt_path
        
        # Build ZH SRT if required and available
        if self.config.make_srt in ("zh", "all", "bi"):
            if not zh_srt_path.exists() or self.config.force:
                # 构建时间对齐的中文segments
                zh_like = []
                seg_list = list(segments)
                zh_list = list(zh_segments)
                for i, seg in enumerate(seg_list):
                    if i < len(zh_list):
                        zh_seg = zh_list[i]
                        zh_like.append(
                            type("_tmp", (), {
                                "index": seg.index,
                                "start": seg.start,
                                "end": seg.end,
                                "dst_text": zh_seg.dst_text
                            })
                        )
                zh_content = self._build_zh_srt(zh_like)
                self._write_text(zh_srt_path, zh_content)
            result_paths["zh"] = zh_srt_path
        
        # Build bilingual SRT if required
        if self.config.make_srt in ("bi", "all"):
            if not bi_srt_path.exists() or self.config.force:
                # 如果有zh.srt，从文件读取；否则使用zh_segments
                if zh_srt_path.exists() and not self.config.force:
                    zh_parsed = parse_srt_to_segments(zh_srt_path)
                    bi_like = []
                    seg_list = list(segments)
                    for i, seg in enumerate(seg_list):
                        dst_text = zh_parsed[i].text if i < len(zh_parsed) else ""
                        bi_like.append(
                            type("_tmp", (), {
                                "index": seg.index,
                                "start": seg.start,
                                "end": seg.end,
                                "src_text": seg.text,
                                "dst_text": dst_text,
                            })
                        )
                elif zh_segments:
                    bi_like = []
                    seg_list = list(segments)
                    zh_list = list(zh_segments)
                    for i, seg in enumerate(seg_list):
                        dst_text = zh_list[i].dst_text if i < len(zh_list) else ""
                        bi_like.append(
                            type("_tmp", (), {
                                "index": seg.index,
                                "start": seg.start,
                                "end": seg.end,
                                "src_text": seg.text,
                                "dst_text": dst_text,
                            })
                        )
                else:
                    # 没有翻译数据，跳过双语字幕
                    bi_like = []
                    
                if bi_like:
                    bi_content = self._build_bilingual_srt(bi_like)
                    self._write_text(bi_srt_path, bi_content)
            result_paths["bi"] = bi_srt_path
        print(f"result_paths: {result_paths}")
        return result_paths
    
    def _build_srt_from_segments(
        self,
        segments: Iterable["SegmentLike"],
        text_getter: callable,
    ) -> str:
        """
        Build SRT text from segments. `text_getter` receives the segment and returns cue text.
        """
        items: List[srt.Subtitle] = []
        for seg in segments:
            start_td = _sec_to_td(getattr(seg, "start"))
            end_td = _sec_to_td(getattr(seg, "end"))
            content = text_getter(seg)
            items.append(
                srt.Subtitle(
                    index=getattr(seg, "index"),
                    start=start_td,
                    end=end_td,
                    content=content,
                )
            )
        return srt.compose(items)
    
    def _build_en_srt(self, segments: Iterable["SegmentLike"]) -> str:
        return self._build_srt_from_segments(segments, text_getter=lambda s: getattr(s, "text").strip())
    
    def _build_zh_srt(self, segments: Iterable["TranslatedLike"]) -> str:
        return self._build_srt_from_segments(segments, text_getter=lambda s: getattr(s, "dst_text").strip())
    
    def _build_bilingual_srt(self, segments: Iterable["BilingualLike"]) -> str:
        def _getter(seg: "BilingualLike") -> str:
            src = getattr(seg, "src_text").strip()
            dst = getattr(seg, "dst_text").strip()
            if not src:
                return dst
            if not dst:
                return src
            return f"{dst}\n{src}"  # 中文在上，英文在下
        
        return self._build_srt_from_segments(segments, text_getter=_getter)
    
    def _write_text(self, path: str | Path, content: str, encoding: str = "utf-8") -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding=encoding)


# Protocol-like helpers
class SegmentLike:  # pragma: no cover - typing doc helper
    index: int
    start: float
    end: float
    text: str


class TranslatedLike:  # pragma: no cover - typing doc helper
    index: int
    start: float
    end: float
    dst_text: str


class BilingualLike:  # pragma: no cover - typing doc helper
    index: int
    start: float
    end: float
    src_text: str
    dst_text: str


def parse_srt_to_segments(path: str | Path) -> List[ParsedSegment]:
    """Parse SRT file into a list of segments with index/start/end/text."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(str(p))
    data = p.read_text(encoding="utf-8", errors="ignore")
    subs = list(srt.parse(data))
    out: List[ParsedSegment] = []
    for sub in subs:
        out.append(
            ParsedSegment(
                index=int(sub.index or len(out) + 1),
                start=sub.start.total_seconds(),
                end=sub.end.total_seconds(),
                text=sub.content.strip(),
            )
        )
    return out