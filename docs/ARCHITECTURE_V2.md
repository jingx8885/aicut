# AICUT 架构设计 V2.0

## 架构概览

AICUT V2.0 采用面向对象的设计模式，通过配置注入的方式实现松耦合、高内聚的模块化架构。

```
┌─────────────────────────────────────────────────────────┐
│                    CLI Layer                             │
│  ┌─────────────────┐  ┌─────────────────────────────────┐ │
│  │ Argument Parser │  │     Config Manager              │ │
│  │                 │  │ ┌─────────────┐ ┌─────────────┐ │ │
│  │ --input         │  │ │ YAML Config │ │ CLI Override│ │ │
│  │ --config        │  │ │   Loader    │ │   Manager   │ │ │
│  │ --force         │  │ └─────────────┘ └─────────────┘ │ │
│  └─────────────────┘  └─────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│                Pipeline Layer                            │
│  ┌─────────────────────────────────────────────────────┐ │
│  │              PipelineConfig                          │ │
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────────┐ │ │
│  │ │ Transcribe  │ │ Translation │ │    Subtitle     │ │ │
│  │ │   Config    │ │   Config    │ │     Config      │ │ │
│  │ └─────────────┘ └─────────────┘ └─────────────────┘ │ │
│  │ ┌─────────────┐ ┌─────────────┐ ┌─────────────────┐ │ │
│  │ │ BGM Config  │ │ Slides      │ │   Chapter       │ │ │
│  │ │             │ │ Config      │ │   Config        │ │ │
│  │ └─────────────┘ └─────────────┘ └─────────────────┘ │ │
│  └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│                Processor Layer                           │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│  │ Transcriber │ │ Translator  │ │ SubtitleManager     │ │
│  │             │ │             │ │                     │ │
│  │ - Whisper   │ │ - Google    │ │ - SRT Generation    │ │
│  │ - Model     │ │ - DeepL     │ │ - Bilingual Format  │ │
│  │   Cache     │ │ - OpenAI    │ │ - Parse & Validate  │ │
│  └─────────────┘ └─────────────┘ └─────────────────────┘ │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│  │VideoProcessor│ │BgmProcessor │ │  SlidesProcessor    │ │
│  │             │ │             │ │                     │ │
│  │ - Hardsub   │ │ - Audio     │ │ - Image Sequence    │ │
│  │ - Compose   │ │   Mixing    │ │ - Transition FX     │ │
│  │ - Output    │ │ - Volume    │ │ - Timeline Sync     │ │
│  └─────────────┘ └─────────────┘ └─────────────────────┘ │
│  ┌─────────────────────────────────────────────────────┐ │
│  │              ChapterProcessor                        │ │
│  │                                                     │ │
│  │ - Cue Detection   - Video Splitting                 │ │
│  │ - Timeline Analysis - FFmpeg Integration            │ │
│  └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────┐
│                 Data Layer                               │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────┐ │
│  │ Segment     │ │ Translated  │ │ ParsedSegment       │ │
│  │             │ │ Segment     │ │                     │ │
│  │ - index     │ │ - src_text  │ │ - index             │ │
│  │ - start     │ │ - dst_text  │ │ - start             │ │
│  │ - end       │ │ - timing    │ │ - end               │ │
│  │ - text      │ │             │ │ - text              │ │
│  └─────────────┘ └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## 核心设计原则

### 1. 配置驱动设计

所有处理器通过配置对象初始化，避免参数爆炸：

```python
# 传统方式（参数多、难维护）
process_video(input, output, font="Arial", font_size=24, color="white", 
              bgm_path=None, bgm_gain=-14, slides_dir=None, ...)

# 新架构（配置驱动）
config = VideoConfig(font="Arial", font_size=24, color="white")
processor = VideoProcessor(config)
processor.process(input, output)
```

### 2. 关注点分离

每个处理器专注于单一职责：

- **Transcriber**: 专注音频转写
- **Translator**: 专注文本翻译  
- **SubtitleManager**: 专注字幕生成
- **VideoProcessor**: 专注视频合成
- **BgmProcessor**: 专注音频混音
- **SlidesProcessor**: 专注图片序列处理
- **ChapterProcessor**: 专注章节分割

### 3. 依赖注入

通过构造函数注入配置，便于测试和扩展：

```python
class Transcriber:
    def __init__(self, config: TranscribeConfig):
        self.config = config
        self._model = None  # 延迟加载
    
    def transcribe(self, audio_file):
        # 使用 self.config 而不是传参
        if self._model is None:
            self._model = whisper.load_model(self.config.model)
```

## 处理器详细设计

### Transcriber（转写处理器）

**职责**: 音频到文本的转换

**核心方法**:
- `get_or_create_segments()`: 转写或恢复段落
- `check_skip_transcription()`: 检查是否需要跳过转写
- `_transcribe()`: 实际转写逻辑

**特性**:
- Whisper模型延迟加载
- 支持GPU/CPU自动选择
- 断点续传（检查existing SRT）

### Translator（翻译处理器）

**职责**: 文本翻译

**核心方法**:
- `translate_if_needed()`: 根据配置决定是否翻译
- 支持多种翻译服务（Google, DeepL, OpenAI, DeepSeek）

**特性**:
- 批量翻译优化
- 重试机制
- 检查点支持

### SubtitleManager（字幕管理器）

**职责**: SRT文件生成和解析

**核心方法**:
- `generate_srt_files()`: 生成各种格式字幕
- `parse_srt_to_segments()`: 解析SRT文件

**特性**:
- 支持英文、中文、双语字幕
- 双语字幕格式：中文在上，英文在下
- 时间轴对齐

### VideoProcessor（视频处理器）

**职责**: 视频合成和硬字幕

**核心方法**:
- `process_video_pipeline()`: 完整视频处理流水线
- `_make_hardsub_clip()`: 硬字幕渲染
- `_create_subtitle_style()`: 字幕样式创建

**特性**:
- 硬字幕支持中英双语
- 集成Slides和BGM处理
- 支持多种输出格式

### BgmProcessor（BGM处理器）

**职责**: 背景音乐混音

**核心方法**:
- `add_bgm_to_file()`: 文件级BGM混音
- `add_bgm_to_clip()`: Clip级BGM混音

**特性**:
- 音量控制（dB）
- 时长匹配（截断/循环）
- 支持多种音频格式

### SlidesProcessor（幻灯片处理器）

**职责**: 图片序列视频合成

**核心方法**:
- `process_slides_overlay()`: 幻灯片叠加
- `_plan_slide_schedule()`: 切换时间规划
- `_build_slides_clip()`: 构建幻灯片clip

**特性**:
- 智能切换时间点
- 多种适配模式（contain/cover）
- 过渡效果支持

### ChapterProcessor（章节处理器）

**职责**: 章节检测和视频分割

**核心方法**:
- `handle_chapter_splitting()`: 章节分割处理
- 依赖现有的检测和分割函数

**特性**:
- 基于字幕的章节标记检测
- FFmpeg视频分割
- 支持自定义章节标记

## 配置系统架构

### 配置层次结构

```
PipelineConfig
├── TranscribeConfig
├── TranslationConfig  
├── SubtitleConfig
├── BgmConfig
├── SlidesConfig
└── ChapterConfig
```

### 配置加载优先级

1. **默认值**: 代码中定义的默认配置
2. **YAML文件**: 从配置文件加载
3. **命令行参数**: 命令行覆盖
4. **环境变量**: 特殊情况下的环境变量

### 配置示例

```yaml
# aicut.yaml
transcribe:
  model: "small"
  device: "auto"
  language: null

translation:
  target_lang: "zh"  
  provider: "google"

subtitle:
  make_srt: "all"
  font_size: 24
  color: "white"
  stroke_color: "black"
  position_x: "center"
  position_y: "bottom"

bgm:
  mode: "truncate" 
  gain_db: -14.0

slides:
  interval_seconds: 8.0
  fit_mode: "contain"
  background_color: "#000000"
  
chapter:
  marker: "Chapter"
  min_gap_seconds: 60.0
```

## 数据流架构

### 主要数据类型

```python
@dataclass
class Segment:
    index: int
    start: float  # 秒
    end: float    # 秒  
    text: str

@dataclass
class TranslatedSegment:
    index: int
    src_text: str
    dst_text: str

@dataclass  
class ParsedSegment:
    index: int
    start: float
    end: float
    text: str
```

### 数据流向

```
Audio/Video Input
       │
       ▼
   Transcriber ────► Segment[]
       │
       ▼
   Translator ────► TranslatedSegment[]
       │
       ▼
SubtitleManager ───► SRT Files
       │
       ▼
 VideoProcessor ───► Final Video
       │
       ▼
ChapterProcessor ──► Split Videos
```

## 错误处理策略

### 分层错误处理

1. **处理器层**: 捕获和包装特定错误
2. **Pipeline层**: 协调错误处理和恢复
3. **CLI层**: 用户友好的错误提示

### 常见错误类型

- **ConfigurationError**: 配置错误
- **ProcessingError**: 处理过程错误  
- **ResourceError**: 资源不足或缺失
- **ExternalServiceError**: 外部服务错误

## 性能优化策略

### 1. 延迟加载

```python
class Transcriber:
    def __init__(self, config):
        self.config = config
        self._model = None  # 延迟到使用时才加载
        
    def _transcribe(self, audio_file):
        if self._model is None:
            self._model = whisper.load_model(self.config.model)
```

### 2. 资源复用

- Whisper模型实例复用
- 翻译服务连接池
- FFmpeg进程复用

### 3. 并行处理

- 翻译批量处理
- 视频处理流水线
- I/O异步操作

## 扩展性设计

### 插件架构

通过继承基类实现新的处理器：

```python
class CustomTranslator(Translator):
    def __init__(self, config):
        super().__init__(config)
        
    def translate_if_needed(self, segments, out_dir, force=False):
        # 自定义翻译逻辑
        pass
```

### 配置扩展

新增配置类型：

```python
@dataclass
class CustomConfig:
    custom_param: str = "default"
    
@dataclass  
class PipelineConfig:
    # 现有配置...
    custom: CustomConfig = field(default_factory=CustomConfig)
```

## 测试架构

### 单元测试

每个处理器可独立测试：

```python
def test_transcriber():
    config = TranscribeConfig(model="tiny")
    transcriber = Transcriber(config)
    
    # Mock音频文件
    segments = transcriber.get_or_create_segments("test.mp4", "output/")
    assert len(segments) > 0
```

### 集成测试

端到端流程测试：

```python
def test_full_pipeline():
    config = PipelineConfig(input_media=Path("test.mp4"))
    result = run_pipeline_with_config(config)
    
    assert result.segments
    assert Path("output/test/en.srt").exists()
```

## 部署和分发

### 包结构

```
aicut/
├── __init__.py          # 导出主要接口
├── cli.py              # 命令行入口
├── config.py           # 配置系统
├── transcriber.py      # 转写处理器
├── translator.py       # 翻译处理器
├── subtitles.py        # 字幕管理器
├── muxer.py           # 视频处理器 
├── bgm.py             # BGM处理器
├── slides.py          # 幻灯片处理器
└── chapters.py        # 章节处理器
```

### 依赖管理

- 核心依赖最小化
- 可选依赖（如GPU支持）
- 版本锁定确保稳定性

这个架构为AICUT提供了良好的可维护性、可扩展性和可测试性基础。
