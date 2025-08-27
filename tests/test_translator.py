from __future__ import annotations

import builtins
from aicut.translator import translate_texts


def test_translate_texts_retry(monkeypatch):
    class DummyTranslator:
        def __init__(self, *a, **k):
            self.calls = 0

        def translate(self, text: str) -> str:
            self.calls += 1
            if self.calls < 2:
                raise RuntimeError("temp")
            return f"ZH:{text}"

    monkeypatch.setattr("aicut.translator.GoogleTranslator", DummyTranslator)
    outs = translate_texts(["a", "b"], target_lang="zh-CN", max_retries=2, base_backoff_seconds=0)
    assert outs == ["ZH:a", "ZH:b"]

