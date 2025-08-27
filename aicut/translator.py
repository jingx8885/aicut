from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Iterable, List, Optional, Literal
from pathlib import Path
from .exceptions import TranslationError


logger = logging.getLogger(__name__)


Provider = Literal["deepseek"]


@dataclass
class TranslatedSegment:
    index: int
    src_text: str
    dst_text: str


def _sleep_backoff(base_seconds: float, attempt: int) -> None:
    delay = base_seconds * (2 ** max(0, attempt - 1))
    time.sleep(delay)


def _apply_glossary(text: str, glossary: dict[str, str] | None) -> str:
    if not glossary:
        return text
    out = text
    for k, v in glossary.items():
        try:
            out = out.replace(k, v)
        except Exception:  # noqa: BLE001
            continue
    return out


def _translate_deepseek(
    texts: List[str],
    target_lang: str,
    model: str = "deepseek-chat",
    system_prompt: Optional[str] = None,
) -> List[str]:
    # DeepSeek 提供 OpenAI 兼容接口
    from openai import OpenAI  # type: ignore

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY 未设置")
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    client = OpenAI(api_key=api_key, base_url=base_url)

    prompt = (
        system_prompt
        or f"你是专业字幕译者。将输入列表逐条精准翻译为{target_lang}，保持口语自然、简洁，不要添加解释。按原顺序逐行输出，每行仅包含译文。"
    )
    content = "\n".join(f"{i+1}. {t}" for i, t in enumerate(texts))
    messages = [
        {"role": "system", "content": prompt},
        {
            "role": "user",
            "content": (
                "逐条翻译以下内容，仅输出译文，每行一条，不要数字编号：\n" + content
            ),
        },
    ]
    resp = client.chat.completions.create(model=model, messages=messages, temperature=0.2)
    out = resp.choices[0].message.content or ""
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if len(lines) != len(texts):
        while len(lines) < len(texts):
            lines.append("")
        lines = lines[: len(texts)]
    return lines


def _chunk_list(items: List[str], chunk_size: int) -> List[List[str]]:
    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


def _augment_prompt(base: Optional[str], target_lang: str) -> str:
    core = (
        f"你是专业字幕译者。严格逐条翻译为{target_lang}，保持口语自然精炼。\n"
        "必须满足：\n"
        "1) 输出行数必须与输入行数完全一致；\n"
        "2) 每行只输出译文本身，不要编号/符号/解释；\n"
        "3) 不要添加空行；\n"
        "4) 不要合并或拆分句子。\n"
    )
    if base:
        return core + "\n" + base
    return core


def translate_texts(
    texts: Iterable[str],
    target_lang: str = "zh-CN",
    source_lang: Optional[str] = None,
    max_retries: int = 3,
    base_backoff_seconds: float = 1.0,
    provider: Provider = "google",
    openai_model: str = "gpt-4o-mini",
    deepseek_model: str = "deepseek-chat",
    deepl_formality: Optional[str] = None,
    glossary: dict[str, str] | None = None,
    batch_size: int = 30,
) -> List[str]:
    """
    可选 Provider：google（默认）| deepl | openai
    支持重试与术语表后置应用。
    """
    texts_list = list(texts)
    outputs_all: List[str] = []
    chunks = _chunk_list(texts_list, max(1, int(batch_size)))

    # choose provider func
    def call_provider(batch: List[str], sys_prompt: Optional[str] = None) -> List[str]:
        return _translate_deepseek(batch, target_lang, model=deepseek_model, system_prompt=_augment_prompt(sys_prompt, target_lang))
        

    for batch in chunks:
        last_exc: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                outs = call_provider(batch)
                outs = [_apply_glossary(t, glossary) for t in outs]
                if len(outs) != len(batch) or any(not s for s in outs):
                    raise RuntimeError("lines_mismatch_or_empty")
                outputs_all.extend(outs)
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                logger.warning(
                    "Translate batch failed (attempt %d/%d, size=%d): %s",
                    attempt,
                    max_retries,
                    len(batch),
                    exc,
                )
                if attempt < max_retries:
                    _sleep_backoff(base_backoff_seconds, attempt)
        else:
            # 增强调教提示词后再重试一次（仅 openai/deepseek），强调行数对齐
            if provider in ("openai", "deepseek"):
                augmented = (
                    "严格校稿：输出行数与输入一致；若不一致、存在空行或包含编号/解释，立即纠正并重新完整输出。"
                )
                try:
                    outs = call_provider(batch, sys_prompt=augmented)
                    outs = [_apply_glossary(t, glossary) for t in outs]
                    if len(outs) != len(batch) or any(not s for s in outs):
                        raise RuntimeError("lines_mismatch_or_empty")
                    outputs_all.extend(outs)
                    continue
                except Exception as exc2:  # noqa: BLE001
                    last_exc = exc2
            logger.error("Translate permanently failed for a batch: %s", last_exc)
            raise RuntimeError(f"翻译失败（provider={provider}）: {last_exc}")

    return outputs_all


def translate_segments(
    segments: Iterable["SegmentLike"],
    target_lang: str = "zh-CN",
    source_lang: Optional[str] = None,
    max_retries: int = 3,
    base_backoff_seconds: float = 1.0,
    provider: Provider = "google",
    openai_model: str = "gpt-4o-mini",
    deepseek_model: str = "deepseek-chat",
    deepl_formality: Optional[str] = None,
    glossary_path: Optional[str] = None,
    checkpoint_path: Optional[str] = None,
    batch_size: int = 30,
) -> List[TranslatedSegment]:
    texts = [getattr(s, "text") for s in segments]
    glossary = None
    if glossary_path and os.path.exists(glossary_path):
        try:
            glossary = json.loads(Path(glossary_path).read_text(encoding="utf-8"))  # type: ignore[name-defined]
        except Exception:  # noqa: BLE001
            glossary = None
    # 加载 checkpoint（如有）
    existing: dict[int, str] = {}
    cp_path = Path(checkpoint_path) if checkpoint_path else None
    if cp_path and cp_path.exists():
        try:
            with cp_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        i = int(data.get("index"))
                        t = str(data.get("dst", ""))
                        existing[i] = t
                    except Exception:
                        continue
        except Exception:
            existing = {}

    # 构造未翻译索引批次
    idx_texts = [(i + 1, t) for i, t in enumerate(texts)]
    pending = [(i, t) for (i, t) in idx_texts if i not in existing]

    # 批量翻译并实时追加保存
    if pending:
        pending_texts = [t for (_, t) in pending]
        pending_indices = [i for (i, _) in pending]
        # translate_texts 会按顺序返回对应数量
        outs = translate_texts(
            pending_texts,
            target_lang=target_lang,
            source_lang=source_lang,
            max_retries=max_retries,
            base_backoff_seconds=base_backoff_seconds,
            provider=provider,
            openai_model=openai_model,
            deepseek_model=deepseek_model,
            deepl_formality=deepl_formality,
            glossary=glossary,
            batch_size=batch_size,
        )
        # 写入 checkpoint
        if cp_path:
            cp_path.parent.mkdir(parents=True, exist_ok=True)
            with cp_path.open("a", encoding="utf-8") as f:
                for i, dst in zip(pending_indices, outs, strict=False):
                    f.write(json.dumps({"index": i, "dst": dst}, ensure_ascii=False) + "\n")
                    existing[i] = dst

    # 汇总结果（若仍有空缺，以空字符串占位）
    result: List[TranslatedSegment] = []
    for i, src in idx_texts:
        result.append(TranslatedSegment(index=i, src_text=src, dst_text=existing.get(i, "")))
    return result


class Translator:
    """翻译器类，封装翻译逻辑"""
    
    def __init__(self, config):
        self.config = config
    
    def translate_if_needed(
        self,
        segments: list["SegmentLike"],
        out_dir: str | Path,
        force: bool = False,
    ) -> list[TranslatedSegment] | None:
        """
        根据配置检查是否需要翻译，如需要则执行翻译。
        返回翻译结果或None（如果不需要翻译或已存在）。
        """
        from pathlib import Path
        
        if not self.config.target_lang:
            return None
            
        out = Path(out_dir)
        zh_srt_path = out / "zh.srt"
        
        if zh_srt_path.exists() and not force:
            logger.info("跳过翻译: %s 已存在", zh_srt_path)
            return None
            
        logger.info("正在翻译到 %s", self.config.target_lang)
        cp_file = out / "translate.checkpoint.ndjson"
        
        raw_trans = translate_segments(
            segments,
            target_lang=self.config.target_lang,
            provider=self.config.provider,
            openai_model=self.config.openai_model,
            deepseek_model=self.config.deepseek_model,
            deepl_formality=self.config.deepl_formality,
            glossary_path=self.config.glossary_path,
            checkpoint_path=str(cp_file),
            batch_size=self.config.batch_size,
        )
        
        return [
            TranslatedSegment(index=seg.index, src_text=seg.text, dst_text=t.dst_text)
            for seg, t in zip(segments, raw_trans, strict=False)
        ]


# Protocol-like hint to avoid importing transcriber just for typing
class SegmentLike:  # pragma: no cover - doc typing helper
    index: int
    text: str



