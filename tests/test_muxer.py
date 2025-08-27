from __future__ import annotations

from aicut.muxer import build_soft_mux_command, build_hard_sub_command


def test_build_commands_smoke(tmp_path, monkeypatch):
    # 不要求系统安装 ffmpeg：模拟可用
    monkeypatch.setattr("aicut.muxer._ensure_ffmpeg", lambda: "ffmpeg")

    in_v = tmp_path / "in.mp4"
    srt = tmp_path / "x.srt"
    out_v = tmp_path / "out.mp4"
    in_v.write_bytes(b"fake")
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nHi\n", encoding="utf-8")

    # we don't run ffmpeg in CI; only check args shape
    soft = build_soft_mux_command(in_v, srt, out_v)
    # hard = build_hard_sub_command(in_v, srt, out_v)
    assert soft[0].endswith("ffmpeg") or soft[0] == "ffmpeg"
    # assert hard[0].endswith("ffmpeg") or hard[0] == "ffmpeg"

