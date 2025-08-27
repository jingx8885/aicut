## 项目PRD：视频自动转写、翻译与字幕服务（aicut）

### 1. 背景与目标
为长短视频自动完成语音识别（ASR）、翻译为中文，并生成/封装中英文字幕，降低人工成本，提升生产效率。

### 2. 目标用户
- 视频创作者、剪辑师、自媒体运营
- 课程/会议记录整理人员

### 3. 功能范围
- 语音识别：基于 Whisper（支持自动语言检测），输出时间轴分段文本
- 翻译：将原文翻译为中文（默认 `zh-CN`），可配置
- 字幕生成：
  - 生成英文（原文） `.srt`
  - 生成中文（译文） `.srt`
  - 生成双语（原文 + 译文） `.srt`（同条目两行：第一行为原文，第二行为中文）
- 字幕封装/烧录（利用 MoviePy/ffmpeg 能力）：
  - 软字幕封装（推荐）：将 `.srt` 以 `mov_text` 轨封装到 `.mp4`，不改变画面，播放器可开关字幕；实现方式为调用 ffmpeg（MoviePy 底层即依赖 ffmpeg）进行复用：`-c copy -c:s mov_text`
  - 硬字幕烧录（可选）：将 `.srt` 文本渲染到画面上，产物不可关闭字幕；实现方式优先通过 MoviePy 的 `write_videofile` 传入 `ffmpeg` 滤镜参数（如 `-vf subtitles=...`）进行再编码；当需要更复杂样式时直接调用 ffmpeg 完成
 - 图片替代画面（Slides）（新增）：
   - 用多张图片替代原视频画面，默认约每 5 分钟更换一张
   - 切换节点尽量对齐字幕的“句末”（目标点附近，优先选择最近的段落结束时间）
   - 每张图片显示期添加轻微闪烁效果（soft blink），图片切换使用过渡效果（如 crossfade）
   - 保留音频（原音轨或硬字幕/BGM 后的音轨），输出 `<name>.slides.mp4`
 - 背景音乐混音（新增）：
   - 从另一段视频中抽取音频（mp3/wav），或直接输入音频文件
   - 根据主视频时长对 BGM 进行截断或循环（默认截断）
   - 以不干扰原则进行混音：BGM 总体音量较低（默认 -14 dBFS，相对主轨降低约 10-15 dB）；可选侧链压缩（后续迭代）
   - 产物不改变视频画面，仅替换/叠加音频轨，输出 `<name>.bgm.mp4`

### 4. 非功能需求
- 易用 CLI；默认输出到 `outputs/<视频名>/`
- 稳定与可恢复：失败时不破坏已有输出；对网络翻译异常重试
- 清晰日志与进度条
- 运行环境：Python 3.11+，需 `ffmpeg` 可执行程序在 PATH

### 5. 关键参数与CLI
```
python -m aicut.cli \
  --input data/video.mp4 \
  --model base \
  --device auto \
  --language auto \
  --translate zh-CN \
  --make-srt all \
  --mux bi \
  --out-dir outputs
```
- `--model`：Whisper 模型（tiny/base/small/medium/large 等）
- `--device`：`auto`/`cpu`/`cuda`
- `--language`：显式指定或 `auto`
- `--translate`：目标语言（默认 `zh-CN`），`none` 关闭翻译
- `--make-srt`：`none`/`en`/`zh`/`bi`/`all`
- `--mux`：将哪种字幕封装到 mp4：`none`/`en`/`zh`/`bi`
- `--hardsub`：是否输出硬字幕视频：`none`/`en`/`zh`/`bi`（将对应 `.srt` 烧录到画面）
- BGM（新增）：
  - `--bgm-input`: BGM 输入（视频或音频路径）
  - `--bgm-mode`: `truncate`（截断，默认）| `loop`（循环填满）
  - `--bgm-gain`: 背景音乐增益（dB，负值降低音量，默认 `-14`）
  - `--bgm-out`: 输出文件名后缀（默认 `.bgm.mp4`）
 - Slides（新增）：
   - `--slides-input`: 图片目录路径（按文件名排序，数量不足则循环使用）
   - `--slides-interval`: 目标切换间隔秒（默认 300）
   - `--slides-align-window`: 与字幕句末对齐窗口（±秒，默认 60）
  - `--slides-align-mode`: `window`（默认，落在窗口外回退固定间隔）| `strict`（只在句末切换，落在窗口外则延后到下一个句末）
   - `--slides-fit`: `contain` | `cover`（默认 contain）
   - `--slides-bg`: 背景色（contain 留边时使用，如 `#000000`）
   - `--slides-blink`: `none` | `soft`（默认 soft）
  - `--slides-fade-dur`: 淡入淡出时长（秒；`soft` 下生效）
   - `--slides-blink-rate`: 闪烁频率 Hz（默认 1.0）
   - `--slides-blink-amp`: 闪烁幅度 0~1（默认 0.15）
   - `--slides-transition`: `none` | `crossfade`（默认 crossfade）
   - `--slides-trans-dur`: 过渡时长秒（默认 0.5）
   - `--slides-out-suffix`: 输出后缀（默认 `.slides.mp4`）
- `--out-dir`：输出目录根

### 6. 输出物
- `outputs/<视频名>/en.srt`、`zh.srt`、`bi.srt`
- `outputs/<视频名>/<视频名>.mux.<en|zh|bi>.mp4`（如选择封装软字幕）
- `outputs/<视频名>/<视频名>.hard.<en|zh|bi>.mp4`（如选择硬字幕烧录）
- `outputs/<视频名>/<视频名>.bgm.mp4`（如选择添加背景音乐）
 - `outputs/<视频名>/<视频名>.slides.mp4`（如选择图片替代画面）

### 7. 质量与性能
- Whisper 模型可配置，兼顾速度与准确率
- 翻译采用 `deep-translator`（Google Translate），失败自动重试与退避

### 8. 边界与约束
- 已安装 `ffmpeg` 并在 PATH 中；MoviePy 是对 ffmpeg 的高级封装，读写与再编码通过 ffmpeg 完成（参考项目主页 `Zulko/moviepy`）。
- 软字幕封装不会二次压制视频（`-c copy`），速度快、无损；硬字幕烧录会触发再编码，耗时更长。
- Deep Translator 依赖公网；若离线/被墙需自备代理或替代翻译服务

### 9. 验收标准
- 给定样例视频，能生成时间轴正确的 `en.srt`、`zh.srt` 与 `bi.srt`
- 选择 `--mux bi` 时，产出可在常见播放器中选择字幕轨的 mp4（软字幕，`mov_text`）
- 选择 `--hardsub zh` 时，产出的视频显示中文字幕且不可关闭
- 选择 `--bgm-*` 参数时，产出的视频整体音量平衡、语音清晰、背景音乐不干扰语音（以 LUFS 或主观听感为标准，默认 -14 dB BGM 增益）
 - 选择 Slides 参数时：图片切换点基本靠近目标间隔并尽量对齐字幕句末；闪烁与切换过渡平滑；画面不变形；整体时长一致且音频保持清晰

### 10. 参考
- MoviePy 项目主页与文档：`https://github.com/Zulko/moviepy`
 - 音频混音与响度标准参考（LUFS/EBU R128）：可在实现时进一步校准
 - 图片过渡与特效：基于 MoviePy 的 `ImageClip`、`CompositeVideoClip`、`crossfadein` 等能力


