# aicut 项目上下文 (Gemini Context)

## 项目概述

**aicut** 是一个用于自动化处理音视频文件的 Python 工具。它的核心功能包括：

1.  **自动语音识别 (ASR)**：使用 OpenAI 的 Whisper 模型将视频或音频中的语音转写为文本。
2.  **翻译**：利用 `deep-translator` 库（默认使用 Google 翻译）将转写的文本翻译成目标语言（如中文）。
3.  **字幕生成**：根据转写和翻译结果，生成 `.srt` 字幕文件（英文、中文或双语）。
4.  **字幕封装/烧录**：
    *   **软字幕 (Soft Subtitles)**：使用 `ffmpeg` 将生成的 `.srt` 文件作为独立轨道封装到 MP4 视频中。
    *   **硬字幕 (Hard Subtitles/Burn-in)**：使用 `MoviePy` 或 `ffmpeg` 将字幕直接渲染到视频画面上，生成新的视频文件。

该项目旨在提供一个一体化的解决方案，方便用户为视频添加字幕。

## 核心技术栈

*   **Python 3.11+**: 项目的基础编程语言。
*   **Whisper (`whisper`)**: 用于语音识别和转写。
*   **MoviePy (`moviepy`)**: 用于视频编辑，特别是硬字幕烧录（作为 `TextClip` 的后备方案）。
*   **FFmpeg (`ffmpeg`)**: 必需的外部依赖，用于软字幕封装和硬字幕烧录（滤镜方式）。
*   **deep-translator (`deep-translator`)**: 用于文本翻译。
*   **srt (`srt`)**: 用于解析和生成 `.srt` 字幕文件。
*   **tqdm (`tqdm`)**: 在处理过程中提供进度条。
*   **yt-dlp (`yt-dlp.exe`)**: 项目目录中包含的可执行文件，可用于下载视频，作为输入源。

## 项目结构

```
D:\aicode\aicut\ (项目根目录)
├── aicut\ (核心 Python 包)
│   ├── __init__.py
│   ├── cli.py (命令行接口和主流程)
│   ├── transcriber.py (Whisper 转写逻辑)
│   ├── translator.py (文本翻译逻辑)
│   ├── subtitles.py (SRT 字幕生成和解析)
│   ├── muxer.py (软字幕封装和硬字幕烧录)
├── data\ (示例或输入数据存放目录)
├── docs\ (文档目录)
├── outputs\ (程序输出目录，包含 SRT 文件和处理后的视频)
├── tests\ (单元测试目录)
├── main.py (程序入口点)
├── pyproject.toml (项目配置和依赖)
├── README.md (项目说明)
├── yt-dlp.exe (外部工具)
├── .gitignore, .python-version, uv.lock 等配置文件
```

## 构建、运行和测试

### 安装

1.  **FFmpeg**: 确保本地已安装 `ffmpeg` 并将其路径添加到系统环境变量 `PATH` 中。
2.  **Python 依赖**: 在项目根目录下运行 `pip install -e .` 安装项目及其依赖。`-e` 标志表示以可编辑模式安装，便于开发。

### 运行

项目主要通过命令行接口 (`aicut.cli`) 运行。

**基本命令格式:**

```bash
python -m aicut.cli --input <视频/音频文件路径> [选项...]
```

**关键选项:**

*   `--input`: (必需) 输入的视频或音频文件路径。
*   `--model`: Whisper 模型大小 (如 `tiny`, `base`, `small`, `medium`, `large`)。默认 `base`。
*   `--device`: 指定推理设备 (`auto`, `cpu`, `cuda`)。默认 `auto`。
*   `--language`: 指定源语言代码 (如 `en`)。留空则自动检测。
*   `--translate`: 目标翻译语言 (如 `zh-CN`)。设置为 `none` 可关闭翻译。默认 `zh-CN`。
*   `--make-srt`: 控制生成哪些 `.srt` 文件 (`none`, `en`, `zh`, `bi`, `all`)。默认 `all`。
*   `--mux`: 封装软字幕 (`none`, `en`, `zh`, `bi`)。默认 `none`。
*   `--hardsub`: 生成硬字幕视频 (`none`, `en`, `zh`, `bi`)。默认 `none`。
*   `--out-dir`: 指定输出根目录。默认为项目根目录下的 `outputs/`。
*   `--force`: 强制重新执行各个阶段，忽略已存在的中间文件。
*   `--verbose`: 输出更详细的日志。

### 示例

```bash
# 基本用法：转写英文、翻译为中文、生成所有字幕、软封装双语字幕、硬烧录双语字幕
python -m aicut.cli --input data/sample.mp4 --model base --device auto --make-srt all --mux bi --hardsub bi
```

**产物:**

*   `outputs/<视频名>/en.srt`, `zh.srt`, `bi.srt`
*   `outputs/<视频名>/<视频名>.mux.bi.mp4` (软字幕)
*   `outputs/<视频名>/<视频名>.hard.bi.mp4` (硬字幕)

### 测试

项目使用 `pytest` 进行测试。

1.  安装测试依赖：`pip install -e '.[test]'`
2.  运行测试：`pytest` (默认运行非 `slow` 标记的测试)
3.  运行所有测试（包括慢速测试）：`pytest -m ""` 或 `pytest -m "slow"`

## 开发约定

*   **Python 版本**: 项目要求 Python 3.11 或更高版本 (`requires-python = ">=3.11"` in `pyproject.toml`)。
*   **包管理**: 使用 `pyproject.toml` 和 `setuptools` 进行包构建和依赖管理。
*   **入口点**: 主程序入口在 `main.py`，它调用了 `aicut.cli` 模块的 `main` 函数。
*   **模块化**: 核心功能分布在 `aicut` 包内的不同模块中：
    *   `cli.py`: 参数解析、流程编排。
    *   `transcriber.py`: 与 Whisper 交互进行转写。
    *   `translator.py`: 调用翻译 API。
    *   `subtitles.py`: SRT 文件的生成和解析。
    *   `muxer.py`: 视频处理（软封装、硬烧录）。
*   **日志**: 使用 Python 标准库 `logging` 记录日志。
*   **类型提示**: 代码中广泛使用了类型提示 (`typing` 模块) 以提高可读性和健壮性。
*   **错误处理**: 关键操作（如模型加载、转写、翻译、FFmpeg 调用）包含 `try...except` 块进行错误捕获和处理。
