from __future__ import annotations

from aicut import subtitles as sb


class _Seg:
    def __init__(self, i: int, st: float, et: float, txt: str) -> None:
        self.index = i
        self.start = st
        self.end = et
        self.text = txt


def test_build_en_srt_basic(tmp_path):
    segs = [
        _Seg(1, 0.0, 1.2, "Hello"),
        _Seg(2, 1.3, 2.0, "World"),
    ]
    s = sb.build_en_srt(segs)
    assert "Hello" in s
    assert "World" in s
    # write & parse back
    p = tmp_path / "en.srt"
    sb.write_text(p, s)
    parsed = sb.parse_srt_to_segments(p)
    assert len(parsed) == 2
    assert parsed[0].text == "Hello"

