# AICUT V2.0 使用指南

## 概述

AICUT V2.0 提供了全新的面向对象架构，支持配置文件驱动，使用更简单，扩展更容易。

## 快速开始

### 1. 生成配置文件

```bash
python -m aicut --generate-config
```

这将在当前目录生成 `aicut.yaml` 配置文件模板。

### 2. 编辑配置文件

```yaml
# aicut.yaml
transcribe:
  model: "base"          # whisper模型: tiny/base/small/medium/large
  device: "auto"         # 设备: auto/cpu/cuda
  language: null         # 语言: null(自动检测)/en/zh等

translation:
  target_lang: "zh"      # 目标语言
  provider: "google"     # 翻译服务: google/deepl/openai/deepseek
  
subtitle:
  make_srt: "all"        # 生成字幕: none/en/zh/bi/all
  mux: "none"           # 软字幕封装: none/en/zh/bi
  hardsub: "none"       # 硬字幕烧录: none/en/zh/bi
  font_size: 24         # 字体大小
  color: "white"        # 字体颜色
  stroke_color: "black" # 描边颜色
  
bgm:
  mode: "truncate"      # BGM模式: truncate/loop
  gain_db: -14.0        # 音量增益(dB)
  
slides:
  interval_seconds: 8.0  # 切换间隔
  fit_mode: "contain"   # 适配模式: contain/cover
  background_color: "#000000"
  
chapter:
  marker: "Chapter"     # 章节标记
  min_gap_seconds: 60.0 # 最小间隔
```

### 3. 运行处理

```bash
# 使用配置文件
python -m aicut --config aicut.yaml --input video.mp4

# 覆盖特定参数
python -m aicut --config aicut.yaml --input video.mp4 --out-dir custom_output
```

## 配置详解

### 转写配置 (transcribe)

```yaml
transcribe:
  model: "base"          # Whisper模型选择
    # tiny    - 最快，质量一般 (~39MB)
    # base    - 平衡选择 (~74MB) 
    # small   - 更好质量 (~244MB)
    # medium  - 高质量 (~769MB)
    # large   - 最佳质量 (~1550MB)
    
  device: "auto"         # 设备选择
    # auto - 自动检测GPU，优先使用CUDA
    # cpu  - 强制使用CPU
    # cuda - 强制使用GPU
    
  language: null         # 源语言
    # null - 自动检测
    # "en" - 英语
    # "zh" - 中文
    # 更多语言代码见Whisper文档
    
  force: false          # 是否强制重新转写
```

### 翻译配置 (translation)

```yaml
translation:
  target_lang: "zh"     # 目标语言
    # "zh" - 中文简体
    # "zh-TW" - 中文繁体  
    # "ja" - 日语
    # "ko" - 韩语
    # 更多语言代码见各翻译服务文档
    
  provider: "google"    # 翻译服务提供商
    # "google" - Google Translate (免费)
    # "deepl" - DeepL (需要API key)
    # "openai" - OpenAI GPT (需要API key) 
    # "deepseek" - DeepSeek (需要API key)
    
  # OpenAI配置
  openai_model: "gpt-3.5-turbo"
  openai_api_key: "${OPENAI_API_KEY}"
  
  # DeepL配置  
  deepl_api_key: "${DEEPL_API_KEY}"
  deepl_formality: "default"  # default/formal/informal
  
  # DeepSeek配置
  deepseek_model: "deepseek-chat"
  deepseek_api_key: "${DEEPSEEK_API_KEY}"
  
  batch_size: 10        # 批量翻译大小
  glossary_path: null   # 术语表路径
```

### 字幕配置 (subtitle)

```yaml
subtitle:
  make_srt: "all"       # 生成SRT文件类型
    # "none" - 不生成
    # "en"   - 仅英文
    # "zh"   - 仅中文  
    # "bi"   - 仅双语
    # "all"  - 全部生成
    
  mux: "none"          # 软字幕封装
    # "none" - 不封装
    # "en"   - 英文轨
    # "zh"   - 中文轨
    # "bi"   - 双语轨
    
  hardsub: "none"      # 硬字幕烧录
    # "none" - 不烧录
    # "en"   - 英文硬字幕
    # "zh"   - 中文硬字幕  
    # "bi"   - 双语硬字幕
    
  # 字幕样式
  font: null           # 字体路径(null=自动选择)
  font_size: 24        # 字体大小
  color: "white"       # 字体颜色
  stroke_color: "black" # 描边颜色
  stroke_width: 2      # 描边宽度
  bg_color: null       # 背景色(null=透明)
  opacity: 1.0         # 透明度
  
  # 字幕位置
  position_x: "center" # 水平位置: left/center/right
  position_y: "bottom" # 垂直位置: top/center/bottom
  margin_y: 2          # 垂直边距
  
  # 双语字幕
  line_spacing: 10     # 行间距
  wrap_width_ratio: 0.86 # 文本宽度比例
```

### BGM配置 (bgm)

```yaml
bgm:
  input_path: null      # BGM文件路径
    # 支持格式: mp3, wav, m4a, mp4等
    
  mode: "truncate"      # 时长处理模式
    # "truncate" - 截断到视频长度
    # "loop"     - 循环播放填满视频
    
  gain_db: -14.0       # 音量增益(分贝)
    # 负值 = 降低音量
    # 0    = 原始音量
    # 正值 = 提高音量
```

### 幻灯片配置 (slides)

```yaml
slides:
  input_dir: null       # 图片目录路径
    # 支持格式: jpg, png, gif, bmp等
    
  interval_seconds: 8.0 # 切换间隔(秒)
  align_window_seconds: 2.0 # 对齐窗口(秒)
  
  # 图片适配
  fit_mode: "contain"   # 适配模式
    # "contain" - 完整显示，可能有黑边
    # "cover"   - 填满屏幕，可能裁剪
    
  background_color: "#000000" # 背景颜色(十六进制)
  
  # 视觉效果
  blink: "none"        # 闪烁效果
    # "none" - 无效果
    # "fade" - 淡入淡出
    
  blink_rate_hz: 2.0   # 闪烁频率
  blink_amp: 0.3       # 闪烁幅度
  
  # 过渡效果
  transition: "none"   # 过渡类型
    # "none"      - 无过渡
    # "crossfade" - 交叉淡化
    
  transition_duration: 0.5 # 过渡时长
  fade_duration: 0.3       # 淡化时长
```

### 章节配置 (chapter)

```yaml
chapter:
  marker: null         # 章节标记文本
    # null        - 不检测章节
    # "Chapter"   - 检测"Chapter"标记
    # "第.*章"    - 支持正则表达式
    
  min_gap_seconds: 60.0 # 最小章节间隔(秒)
```

## 命令行参数

### 基本参数

```bash
# 必需参数
--input PATH            # 输入视频/音频文件

# 配置相关
--config PATH           # 配置文件路径
--generate-config       # 生成配置文件模板

# 输出控制
--out-dir PATH          # 输出目录
--force                 # 强制重新处理
--verbose               # 详细日志

# 自动模式
--auto-dir PATH         # 自动处理目录下所有文件
```

### 覆盖参数

即使使用了配置文件，也可以通过命令行覆盖特定参数：

```bash
# 覆盖转写模型
--model small

# 覆盖设备
--device cuda

# 覆盖目标语言
--translate zh

# 覆盖BGM
--bgm-input bgm.mp3

# 覆盖slides
--slides-input images/
```

## 使用场景

### 场景1: 简单转写和翻译

```yaml
# minimal.yaml
transcribe:
  model: "base"
translation:
  target_lang: "zh"
subtitle:
  make_srt: "all"
```

```bash
python -m aicut --config minimal.yaml --input lecture.mp4
```

**输出**: 
- `outputs/lecture/en.srt` - 英文字幕
- `outputs/lecture/zh.srt` - 中文字幕  
- `outputs/lecture/bi.srt` - 双语字幕

### 场景2: 制作硬字幕视频

```yaml
# hardsub.yaml
transcribe:
  model: "small"
translation:
  target_lang: "zh"
subtitle:
  make_srt: "all"
  hardsub: "bi"          # 双语硬字幕
  font_size: 28
  color: "yellow"
```

```bash
python -m aicut --config hardsub.yaml --input video.mp4
```

**输出**:
- SRT文件 + `outputs/video/video.hard.bi.mp4` (硬字幕视频)

### 场景3: 添加BGM和幻灯片

```yaml
# complete.yaml
transcribe:
  model: "base"
translation:
  target_lang: "zh"
subtitle:
  make_srt: "all"
  hardsub: "zh"
bgm:
  mode: "loop"
  gain_db: -16.0
slides:
  interval_seconds: 10.0
  fit_mode: "contain"
```

```bash
python -m aicut --config complete.yaml --input audio.mp3 \
  --bgm-input bgm.mp3 --slides-input slides/
```

**输出**: 完整的视频，包含幻灯片、硬字幕和BGM

### 场景4: 批量处理

```bash
# 处理目录下所有视频
python -m aicut --config batch.yaml --auto-dir videos/
```

自动处理`videos/`目录下的所有媒体文件。

### 场景5: 章节分割

```yaml
# chapter.yaml
transcribe:
  model: "base"
translation:
  target_lang: "zh"
subtitle:
  make_srt: "all"
chapter:
  marker: "Chapter"      # 检测"Chapter"标记
  min_gap_seconds: 120.0 # 最小2分钟间隔
```

如果字幕中包含"Chapter 1", "Chapter 2"等标记，会自动分割成多个视频片段。

## 程序化使用

### 基本用法

```python
from aicut import (
    PipelineConfig, TranscribeConfig, TranslationConfig,
    Transcriber, Translator, SubtitleManager
)

# 创建配置
config = PipelineConfig(
    input_media=Path("video.mp4"),
    transcribe=TranscribeConfig(model="base"),
    translation=TranslationConfig(target_lang="zh")
)

# 运行流程
from aicut.cli import run_pipeline_with_config
result = run_pipeline_with_config(config)

print(f"Generated {len(result.segments)} segments")
if result.zh_segments:
    print(f"Translated {len(result.zh_segments)} segments")
```

### 单独使用处理器

```python
from aicut import Transcriber, TranscribeConfig

# 只转写
config = TranscribeConfig(model="small", device="cuda")
transcriber = Transcriber(config)
segments = transcriber.get_or_create_segments("audio.mp3", "output/")

for seg in segments:
    print(f"{seg.start:.1f}s-{seg.end:.1f}s: {seg.text}")
```

### 自定义处理流程

```python
from aicut import *

# 1. 转写
transcriber = Transcriber(TranscribeConfig(model="base"))
segments = transcriber.get_or_create_segments("video.mp4", "output/")

# 2. 翻译
translator = Translator(TranslationConfig(target_lang="zh"))
zh_segments = translator.translate_if_needed(segments, "output/")

# 3. 生成字幕
subtitle_manager = SubtitleManager(SubtitleConfig(make_srt="all"))
srt_paths = subtitle_manager.generate_srt_files(segments, zh_segments, "output/")

# 4. 制作硬字幕视频
video_processor = VideoProcessor(
    SubtitleConfig(hardsub="bi"),
    BgmConfig(),
    SlidesConfig()
)
final_video = video_processor.process_video_pipeline(
    "video.mp4", segments, srt_paths, "output/"
)
```

## 环境变量

```bash
# API Keys
export OPENAI_API_KEY="your-openai-key"
export DEEPL_API_KEY="your-deepl-key"  
export DEEPSEEK_API_KEY="your-deepseek-key"

# 字体路径
export AICUT_FONT="/path/to/font.ttf"

# 日志级别
export AICUT_LOG_LEVEL="INFO"  # DEBUG/INFO/WARNING/ERROR
```

## 故障排除

### 常见问题

1. **Whisper加载失败**
   ```
   解决: 检查网络连接，确保能下载模型
   ```

2. **GPU内存不足**
   ```yaml
   transcribe:
     device: "cpu"  # 改用CPU
     model: "tiny"  # 或使用更小的模型
   ```

3. **翻译失败**
   ```yaml
   translation:
     batch_size: 5  # 减少批量大小
     provider: "google"  # 换用其他服务
   ```

4. **字体渲染问题**
   ```yaml
   subtitle:
     font: "/path/to/chinese-font.ttf"  # 指定字体
   ```

5. **FFmpeg错误**
   ```
   确保已安装FFmpeg并在PATH中
   ```

### 调试技巧

```bash
# 开启详细日志
python -m aicut --verbose --config config.yaml --input video.mp4

# 生成调试配置
python -m aicut --generate-config > debug.yaml
# 编辑debug.yaml，设置较小的参数进行测试
```

## 性能优化

### 硬件建议

- **CPU**: 多核心处理器，推荐8核以上
- **内存**: 16GB以上，大模型需要更多
- **GPU**: NVIDIA GPU with CUDA支持（可选，显著提升转写速度）
- **存储**: SSD，加快文件读写

### 配置优化

```yaml
# 快速模式（牺牲质量换速度）
transcribe:
  model: "tiny"
  device: "cuda"

# 高质量模式（速度较慢）
transcribe:
  model: "large"
  device: "cuda"

# 批量处理优化
translation:
  batch_size: 20    # 增加批量大小
  provider: "google" # Google相对较快
```

这个使用指南应该能帮助用户快速上手AICUT V2.0的所有功能。
