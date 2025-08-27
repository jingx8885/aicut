# AiCut 面向对象架构迁移指南

## 概述

AiCut 已经完成了从面向过程到面向对象架构的重构。本指南帮助您了解新架构的特性，以及如何迁移现有代码。

## 🎯 新架构优势

### 1. 更好的代码组织
- **职责分离**: 每个类都有明确的单一职责
- **模块化**: 各个功能模块可以独立使用和测试
- **可扩展**: 添加新功能只需实现对应接口

### 2. 增强的用户体验
- **状态管理**: 支持断点续传，长时间处理更安全
- **进度追踪**: 详细的阶段进度和时间统计
- **错误处理**: 更精确的错误定位和恢复

### 3. 更好的开发体验
- **类型安全**: 完整的类型注解支持
- **配置管理**: 统一的配置系统，支持多种配置源
- **测试友好**: 各组件可独立测试

## 🚀 快速开始

### 新的编程接口

```python
from aicut import AiCutApplication, ProcessingConfig

# 创建应用实例
app = AiCutApplication()

# 创建配置
config = ProcessingConfig(
    input_path=Path("video.mp4"),
    output_dir=Path("outputs"),
    # ... 其他配置
)

# 执行处理
result = app.run_from_config(config)
```

### CLI 向后兼容

```bash
# 现有的CLI命令继续工作
python -m aicut --input video.mp4 --hardsub bi

# 或者
python main.py --input video.mp4 --hardsub bi
```

## 📋 迁移步骤

### 1. 立即可用（无需修改）

如果您现在使用CLI接口，**无需任何修改**，所有现有命令继续工作：

```bash
# 这些命令保持完全兼容
python -m aicut --input video.mp4 --translate zh-CN --hardsub bi
python main.py --auto-dir /path/to/project
```

### 2. 渐进式迁移到新接口

#### 方式1: 简单配置迁移

```python
# 老方式：直接调用函数
from aicut.cli import run_pipeline

result = run_pipeline(
    input_media="video.mp4",
    translate_to="zh-CN",
    hardsub="bi"
)

# 新方式：使用配置对象
from aicut import AiCutApplication, ProcessingConfig, VideoConfig

app = AiCutApplication()
config = ProcessingConfig(
    input_path=Path("video.mp4"),
    translation=TranslationConfig(target_language="zh-CN"),
    video=VideoConfig(hardsub="bi")
)
result = app.run_from_config(config)
```

#### 方式2: 使用单独的处理器

```python
# 如果您只需要特定功能
from aicut import TranscriptionProcessor, TranscriptionConfig

processor = TranscriptionProcessor(
    TranscriptionConfig(model="base", device="auto")
)
segments = processor.execute(Path("video.mp4"))
```

### 3. 高级功能迁移

#### 状态管理和断点续传

```python
from aicut.state import ProcessingState
from aicut.pipeline import ProcessingPipeline

# 创建管道
pipeline = ProcessingPipeline(config)

# 检查之前的进度
if not pipeline.state.is_stage_completed("transcription"):
    print("转写尚未完成，将继续执行")

# 执行并自动恢复进度
result = pipeline.execute()
```

#### 自定义配置管理

```python
from aicut.config import ConfigManager

# 从多种源加载配置
config_manager = ConfigManager()

# 从环境变量
config = config_manager.load_from_env()

# 从命令行参数
config = config_manager.load_from_args(args)

# 验证配置
config_manager.validate(config)
```

## 🔄 API 对照表

### 配置项映射

| 老CLI参数 | 新配置位置 | 类型 |
|-----------|------------|------|
| `--model` | `TranscriptionConfig.model` | str |
| `--device` | `TranscriptionConfig.device` | str |
| `--translate` | `TranslationConfig.target_language` | str |
| `--tr-provider` | `TranslationConfig.provider` | str |
| `--make-srt` | `SubtitleConfig.make_srt` | str |
| `--hardsub` | `VideoConfig.hardsub` | str |
| `--bgm-input` | `VideoConfig.bgm.input_path` | str |

### 函数映射

| 老函数 | 新类/方法 |
|--------|-----------|
| `transcribe()` | `TranscriptionProcessor.execute()` |
| `translate_segments()` | `TranslationProcessor.execute()` |
| `build_en_srt()` | `SubtitleProcessor` (内部使用) |
| `run_pipeline()` | `ProcessingPipeline.execute()` |

## ⚠️ 注意事项

### 1. 导入变更

```python
# 老导入（仍然可用）
from aicut.cli import main
from aicut.transcriber import transcribe

# 新导入（推荐）
from aicut import AiCutApplication
from aicut import TranscriptionProcessor
```

### 2. 返回值变更

新架构的返回值更加结构化：

```python
# 老方式
segments = transcribe("video.mp4")

# 新方式
result = app.run_from_config(config)
segments = result.segments
translated = result.zh_segments
srt_files = result.srt_files
```

### 3. 错误处理

新架构提供更详细的错误信息：

```python
try:
    result = app.run_from_config(config)
except FileNotFoundError as e:
    print(f"文件未找到: {e}")
except ValidationError as e:
    print(f"配置验证失败: {e}")
```

## 🧪 测试迁移

### 1. 验证兼容性

运行现有的测试确保兼容性：

```bash
# 运行现有测试
python -m pytest tests/

# 运行新架构测试
python -m pytest tests/ -k "test_new"
```

### 2. 性能对比

新架构提供详细的性能统计：

```python
result = app.run_from_config(config)
print(f"总耗时: {result.execution_summary['total_time']:.2f}秒")
print(f"各阶段耗时: {result.execution_summary['stage_times']}")
```

## 🛠️ 故障排除

### 常见问题

1. **导入错误**
   ```
   ImportError: cannot import name 'AiCutApplication'
   ```
   确保使用新的导入路径：`from aicut import AiCutApplication`

2. **配置验证失败**
   ```
   ValidationError: 输入文件不存在
   ```
   检查文件路径是否正确，使用 `Path` 对象而不是字符串

3. **状态文件冲突**
   ```
   StateError: 状态文件损坏
   ```
   删除 `.aicut_state.json` 文件或使用 `--force` 参数

### 获取帮助

1. **查看示例**: `examples/oop_usage_example.py`
2. **查看文档**: `docs/OOP_ARCHITECTURE.md`
3. **查看测试**: `tests/` 目录下的测试文件

## 📅 迁移时间表

- **阶段1 (当前)**: 新老架构并存，CLI完全向后兼容
- **阶段2 (未来)**: 推荐使用新架构，老架构标记为deprecated
- **阶段3 (远期)**: 移除老架构（但会提前很久通知）

## 💡 最佳实践

1. **渐进式迁移**: 先在新项目中使用新架构
2. **配置管理**: 使用 `ProcessingConfig` 统一管理配置
3. **错误处理**: 利用新架构的详细错误信息
4. **状态管理**: 对于长时间处理使用状态管理
5. **测试**: 为新代码编写单元测试

---

**🎉 恭喜！您已经了解了如何迁移到新的面向对象架构。新架构将为您提供更好的开发体验和更强的功能。**

