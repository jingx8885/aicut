# AICUT 面向对象重构文档

## 重构概述

本次重构将原有的函数式编程架构全面改造为面向对象架构，通过配置注入的方式减少参数传递，提高代码的可维护性和可扩展性。

## 重构目标

1. **减少参数传递**：通过配置对象注入，避免在函数间传递大量参数
2. **提高封装性**：将相关功能封装到对应的类中，增强模块边界
3. **增强可测试性**：面向对象的设计更容易进行单元测试
4. **保持向后兼容**：提供兼容的函数接口，避免破坏现有代码

## 配置系统改造

### 配置类结构 (`aicut/config.py`)

```python
@dataclass
class TranscribeConfig:
    model: str = "base"
    device: str = "auto"
    language: Optional[str] = None
    force: bool = False

@dataclass
class TranslationConfig:
    target_lang: str = "zh"
    provider: str = "google"
    # ... 其他翻译相关配置

@dataclass  
class SubtitleConfig:
    make_srt: MakeSrtOpt = "all"
    mux: TrackOpt = "none"
    hardsub: TrackOpt = "none"
    # ... 字幕样式配置

@dataclass
class BgmConfig:
    input_path: Optional[Path] = None
    mode: str = "truncate"
    gain_db: float = -14.0

@dataclass
class SlidesConfig:
    input_dir: Optional[str] = None
    interval_seconds: float = 8.0
    # ... slides相关配置

@dataclass
class ChapterConfig:
    marker: Optional[str] = None
    min_gap_seconds: float = 60.0

@dataclass
class PipelineConfig:
    # 聚合所有子配置
    input_media: Path
    output_dir: Optional[Path] = None
    force: bool = False
    transcribe: TranscribeConfig = field(default_factory=TranscribeConfig)
    translation: TranslationConfig = field(default_factory=TranslationConfig)
    subtitle: SubtitleConfig = field(default_factory=SubtitleConfig)
    bgm: BgmConfig = field(default_factory=BgmConfig)
    slides: SlidesConfig = field(default_factory=SlidesConfig)
    chapter: ChapterConfig = field(default_factory=ChapterConfig)
```

### YAML配置支持

- 支持从YAML文件加载配置
- 命令行参数可以覆盖YAML配置
- 提供配置生成功能

## 模块重构详情

### 1. Transcriber 模块 (`aicut/transcriber.py`)

**重构前**：
```python
def get_or_create_segments(
    input_path, out_dir, config, bgm_input=None, 
    make_srt=None, mux=None, hardsub=None, slides_input=None
) -> List[Segment]:
    # 大量参数传递
```

**重构后**：
```python
class Transcriber:
    def __init__(self, config: TranscribeConfig):
        self.config = config
        self._model = None
    
    def get_or_create_segments(
        self, input_path: str | Path, out_dir: str | Path
    ) -> List[Segment]:
        # 配置从self.config读取，参数大幅简化
        
    def check_skip_transcription(self, context: dict) -> bool:
        # 新增：检查是否应该跳过转写的逻辑
```

**关键改进**：
- 配置在初始化时注入，方法参数大幅简化
- 模型延迟加载，提高性能
- 新增上下文检查方法，逻辑更清晰

### 2. Translator 模块 (`aicut/translator.py`)

**重构前**：
```python
def handle_translation(
    segments, config, out_dir, force=False, 
    make_srt=None, mux=None, hardsub=None
) -> list[TranslatedSegment] | None:
```

**重构后**：
```python
class Translator:
    def __init__(self, config: TranslationConfig):
        self.config = config
    
    def translate_if_needed(
        self, segments: list, out_dir: str | Path, force: bool = False
    ) -> list[TranslatedSegment] | None:
        # 配置驱动的翻译逻辑
```

**关键改进**：
- 方法名更清晰地表达意图
- 减少参数传递，配置统一管理
- 保留向后兼容的函数接口

### 3. SubtitleManager 模块 (`aicut/subtitles.py`)

**重构前**：
```python
def generate_srt_files(segments, zh_segments, out_dir, make_srt, force=False):
    # 函数式处理
```

**重构后**：
```python
class SubtitleManager:
    def __init__(self, config: SubtitleConfig):
        self.config = config
    
    def generate_srt_files(
        self, segments, zh_segments, out_dir: str | Path
    ) -> dict[str, Path]:
        # 配置驱动的字幕生成
        
    def parse_srt_to_segments(self, path: str | Path) -> List[ParsedSegment]:
        # SRT解析功能
```

**关键改进**：
- 双语字幕格式改进：中文在上，英文在下
- 模块级函数`parse_srt_to_segments`保留，供其他模块使用
- 配置驱动的字幕样式和格式控制

### 4. VideoProcessor 模块 (`aicut/muxer.py`)

**重构前**：
```python
def process_video_pipeline(
    input_path, segments, out_dir, subtitle_config, 
    bgm_config, slides_config, srt_paths
):
    # 大量参数和复杂逻辑
```

**重构后**：
```python
class VideoProcessor:
    def __init__(self, subtitle_config: SubtitleConfig, 
                 bgm_config: BgmConfig, slides_config: SlidesConfig):
        self.subtitle_config = subtitle_config
        self.bgm_config = bgm_config  
        self.slides_config = slides_config
    
    def process_video_pipeline(
        self, input_path, segments, srt_paths, out_dir
    ) -> Path | None:
        # 配置驱动的视频处理流水线
```

**关键改进**：
- 三个配置对象注入，职责分离
- 硬字幕、BGM、Slides处理逻辑解耦
- 支持双语字幕的硬字幕渲染

### 5. BgmProcessor 模块 (`aicut/bgm.py`)

**重构前**：
```python
def add_bgm(input_video, bgm_input, duration_seconds, options, out_path):
def add_bgm_to_clip(base_clip, bgm_input, options):
```

**重构后**：
```python
class BgmProcessor:
    def __init__(self, config: BgmConfig):
        self.config = config
    
    def add_bgm_to_file(self, input_video, duration_seconds, out_path):
    def add_bgm_to_clip(self, base_clip):
        # 配置从self.config读取
```

**关键改进**：
- BGM配置统一管理
- 文件级和clip级处理分离
- 音量控制和时长匹配逻辑封装

### 6. SlidesProcessor 模块 (`aicut/slides.py`)

**重构前**：
```python
def process_slides_overlay(base_video, segments, slides_input, options):
```

**重构后**：
```python
class SlidesProcessor:
    def __init__(self, config: SlidesConfig):
        self.config = config
    
    def process_slides_overlay(self, base_video, segments):
        # 配置驱动的slides处理
```

**关键改进**：
- Slides配置集中管理
- 图片序列处理逻辑优化
- 支持多种适配模式和过渡效果

### 7. ChapterProcessor 模块 (`aicut/chapters.py`)

**重构前**：
```python
def handle_chapter_splitting(
    final_product, srt_paths, chapter_marker, 
    chapter_min_gap, video_name
):
```

**重构后**：
```python
class ChapterProcessor:
    def __init__(self, config: ChapterConfig):
        self.config = config
    
    def handle_chapter_splitting(
        self, final_product, srt_paths, video_name
    ):
        # 配置驱动的章节分割
```

## CLI重构 (`aicut/cli.py`)

### 新的处理流程

```python
def run_pipeline_with_config(config: PipelineConfig) -> PipelineResult:
    # 1. 创建各个处理器实例
    transcriber = Transcriber(config.transcribe)
    translator = Translator(config.translation)  
    subtitle_manager = SubtitleManager(config.subtitle)
    video_processor = VideoProcessor(config.subtitle, config.bgm, config.slides)
    chapter_processor = ChapterProcessor(config.chapter)
    
    # 2. 执行处理流程
    segments = transcriber.get_or_create_segments(ip, out)
    zh_translated = translator.translate_if_needed(segments, out, config.force)
    srt_paths = subtitle_manager.generate_srt_files(segments, zh_translated, out)
    final_product = video_processor.process_video_pipeline(ip, segments, srt_paths, out)
    chapter_processor.handle_chapter_splitting(final_product, srt_paths, ip.stem)
```

### 配置加载流程

1. 加载默认配置
2. 从YAML文件加载配置（如果指定）
3. 应用命令行参数覆盖
4. 生成最终的`PipelineConfig`对象

## 向后兼容性

每个重构的模块都保留了原有的函数接口，确保现有代码不会破坏：

```python
# 新接口
transcriber = Transcriber(config)
segments = transcriber.get_or_create_segments(input_path, out_dir)

# 向后兼容接口（内部调用新接口）  
def get_or_create_segments(input_path, out_dir, config, ...):
    transcriber = Transcriber(config)
    return transcriber.get_or_create_segments(input_path, out_dir)
```

## 使用示例

### 程序化使用

```python
from aicut import (
    PipelineConfig, TranscribeConfig, TranslationConfig,
    Transcriber, Translator, SubtitleManager
)

# 创建配置
transcribe_config = TranscribeConfig(model="small", device="cuda")
translation_config = TranslationConfig(target_lang="zh", provider="google")

# 创建处理器
transcriber = Transcriber(transcribe_config)
translator = Translator(translation_config)

# 执行处理
segments = transcriber.get_or_create_segments("input.mp4", "output/")
zh_segments = translator.translate_if_needed(segments, "output/")
```

### YAML配置使用

```yaml
# aicut.yaml
transcribe:
  model: "small" 
  device: "cuda"
  language: null

translation:
  target_lang: "zh"
  provider: "google"

subtitle:
  make_srt: "all"
  font_size: 24
  color: "white"
```

```bash
# 命令行使用
python -m aicut --config aicut.yaml --input video.mp4
```

## 测试和验证

### 单元测试

- 每个处理器类都可以独立测试
- 配置对象的注入使mock更容易
- 减少了测试中的参数设置复杂度

### 集成测试

- 完整的pipeline测试
- YAML配置加载测试
- 向后兼容性测试

## 性能优化

1. **延迟加载**：Whisper模型只在需要时加载
2. **配置缓存**：避免重复解析配置
3. **资源管理**：更好的文件和内存管理

## 总结

这次重构实现了以下目标：

1. ✅ **参数简化**：方法参数数量大幅减少
2. ✅ **配置集中**：所有配置统一管理，支持YAML
3. ✅ **职责分离**：每个处理器专注自己的领域
4. ✅ **向后兼容**：现有代码无需修改
5. ✅ **可测试性**：面向对象设计便于测试
6. ✅ **可扩展性**：新功能更容易添加

重构后的代码更清晰、更易维护，为后续功能扩展奠定了良好基础。
