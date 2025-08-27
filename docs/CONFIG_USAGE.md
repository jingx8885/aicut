# aicut 配置化使用指南

aicut 现在支持YAML配置文件，让您能够将稳定的参数保存在配置文件中，只在命令行中指定经常变化的路径参数。

## 快速开始

### 1. 生成示例配置文件

```bash
python -m aicut --generate-config
```

这会在当前目录生成 `aicut.yaml` 示例配置文件。

### 2. 编辑配置文件

根据您的需求修改 `aicut.yaml` 中的参数：

```yaml
# 转写配置
transcribe:
  model: "base"          # 根据精度需求选择: tiny, base, small, medium, large
  device: "auto"         # 根据硬件选择: auto, cpu, cuda
  language: null         # 通常保持 null 自动检测

# 翻译配置  
translation:
  target_lang: "zh-CN"   # 目标语言
  provider: "google"     # 翻译提供商

# 字幕配置
subtitle:
  hardsub: "bi"         # 双语硬字幕
  font_size: 18         # 字号
  # ... 其他字幕样式
```

### 3. 使用配置文件运行

```bash
# 基本用法：指定输入文件和配置文件
python -m aicut -i video.mp4 -c aicut.yaml

# 指定输出目录
python -m aicut -i video.mp4 -c aicut.yaml -o outputs/

# 添加BGM
python -m aicut -i video.mp4 -c aicut.yaml --bgm-input bgm.mp3

# 添加图片序列
python -m aicut -i video.mp4 -c aicut.yaml --slides-input slides/

# 同时添加BGM和图片
python -m aicut -i video.mp4 -c aicut.yaml --bgm-input bgm.mp3 --slides-input slides/
```

## 参数优先级

参数的优先级从高到低：

1. **命令行参数** - 最高优先级
2. **YAML配置文件** - 中等优先级  
3. **默认值** - 最低优先级

这意味着您可以在配置文件中设置常用值，然后在需要时用命令行参数覆盖。

## 常用场景

### 场景1：只变更输入文件

```bash
# 配置文件包含所有设置，只需要指定不同的输入文件
python -m aicut -i video1.mp4 -c aicut.yaml
python -m aicut -i video2.mp4 -c aicut.yaml
python -m aicut -i video3.mp4 -c aicut.yaml
```

### 场景2：批量处理不同BGM

```bash
# 使用不同BGM处理同一视频
python -m aicut -i video.mp4 -c aicut.yaml --bgm-input bgm1.mp3
python -m aicut -i video.mp4 -c aicut.yaml --bgm-input bgm2.mp3
```

### 场景3：临时覆盖某些参数

```bash
# 临时使用更大的模型
python -m aicut -i video.mp4 -c aicut.yaml --model large

# 临时禁用翻译
python -m aicut -i video.mp4 -c aicut.yaml --translate none

# 临时只生成英文硬字幕
python -m aicut -i video.mp4 -c aicut.yaml --hardsub en
```

## 配置文件说明

配置文件分为几个主要部分：

### transcribe (转写配置)
- `model`: Whisper模型大小
- `device`: 计算设备
- `language`: 源语言（null为自动检测）

### translation (翻译配置)  
- `target_lang`: 目标语言
- `provider`: 翻译服务提供商
- 各提供商的专用参数

### subtitle (字幕配置)
- `make_srt`: 生成哪些SRT文件
- `hardsub`: 硬字幕类型
- 字幕样式参数

### bgm (背景音乐配置)
- `mode`: 时长匹配模式
- `gain_db`: 音量调整

### slides (图片序列配置)
- `interval_seconds`: 切换间隔
- 视觉效果参数

### chapter (章节分割配置)
- `marker`: 章节标记关键词

## Auto模式支持

Auto模式依然支持，现在也可以使用配置文件：

```bash
# Auto模式使用配置文件
python -m aicut --auto-dir project/ -c aicut.yaml

# Auto模式使用默认配置
python -m aicut --auto-dir project/
```

## 迁移现有脚本

如果您有现有的命令行脚本，可以逐步迁移：

1. 先生成配置文件：`python -m aicut --generate-config`
2. 将稳定参数移到配置文件中
3. 保留路径相关参数在命令行中
4. 逐步简化命令行参数

## 配置文件模板

您可以为不同类型的项目创建不同的配置文件模板：

- `config-podcast.yaml` - 播客处理配置
- `config-course.yaml` - 课程视频配置  
- `config-movie.yaml` - 电影字幕配置

然后使用 `-c` 参数指定对应的配置文件。
