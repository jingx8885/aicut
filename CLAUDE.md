# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Running the Application
```bash
# Basic usage with configuration file
uv run python -m aicut --config aicut.yaml --input video.mp4

# Generate default configuration file
uv run python -m aicut --generate-config

# Auto-mode processing (directory convention)
uv run python -m aicut --auto-dir /path/to/directory

# Test mode (process only first N minutes)
uv run python -m aicut --config aicut.yaml --input video.mp4 --test-mode --test-duration-minutes 1.0

# Override specific configuration parameters
uv run python -m aicut --config aicut.yaml --input video.mp4 --bgm-input bgm.mp3 --slides-input slides/
```

### Testing
```bash
# Install test dependencies if needed
uv add --dev pytest pytest-mock pytest-html

# Run tests (when pytest is available)
uv run pytest tests/
uv run pytest tests/ -m "not slow"  # Skip slow tests that require heavy models
```

### Module Import Testing
```bash
# Verify module can be imported
uv run python -c "import aicut; print('Module loads successfully')"
```

## Architecture Overview

AICUT is an AI-powered video processing tool with a modular, object-oriented architecture centered around configuration-driven processing pipelines.

### Core Components

**Pipeline Layer (`cli.py`)**:
- `PipelineConfig`: Central configuration object containing all processing parameters
- `run_pipeline_with_config()`: Main processing orchestrator with 5 stages:
  1. Test mode segment extraction
  2. Transcription (with skip detection for BGM-only mode)
  3. Translation (batch processing with retry logic)
  4. Video processing pipeline (slides → hard subtitles → BGM → white noise)
  5. Chapter splitting (regex-based detection)
- Handles configuration merging (YAML file + CLI overrides + environment variables)

**Processor Layer**:
- `Transcriber` (`transcriber.py`): Whisper-based transcription with lazy model loading, device auto-detection, resume from existing SRT
- `Translator` (`translator.py`): Currently DeepSeek-focused with OpenAI-compatible API, batch translation with retry and backoff
- `SubtitleManager` (`subtitles.py`): Generates en.srt, zh.srt, bi.srt (bilingual) with timing alignment
- `VideoProcessor` (`muxer.py`): Hard subtitle rendering with MoviePy, font auto-selection, bilingual layout support
- `BgmProcessor` (`bgm.py`): Background music mixing with volume control (dB), truncate/loop modes
- `SlidesProcessor` (`slides.py`): Image sequence overlay with smart fitting, transition effects (crossfade), timing sync
- `ChapterProcessor` (`chapters.py`): Regex-based chapter detection from subtitles, FFmpeg splitting
- `NoizeProcessor` (`noize.py`): White noise mixing (inherits from BgmProcessor)

**Configuration System (`config.py`)**:
- Hierarchical configuration classes for each processor (TranscribeConfig, TranslationConfig, etc.)
- Environment variable integration with default fallbacks using `os.getenv()`
- YAML file loading with CLI parameter overrides and nested parameter support (e.g., `--transcribe-model`)
- Type-safe dataclass-based configuration with Literal types for enums
- Auto-directory mode with file convention detection (`main.mp3`, `bgm.mp3`, `slides/`, `noize.mp3`)
- Configuration generation command (`--generate-config`)

**Data Types**:
- `Segment`: Transcribed text segments with timing
- `TranslatedSegment`: Translation pairs with source/target text
- `ParsedSegment`: Processed subtitle segments

### Key Design Patterns

**Configuration Injection**: All processors accept configuration objects in their constructors, eliminating parameter explosion and enabling easy testing.

**Lazy Loading**: Heavy resources (Whisper models, translation services) are loaded only when needed. Models cached in processor instances.

**Separation of Concerns**: Each processor handles a single responsibility with clear interfaces.

**Pipeline Processing**: Linear data flow from audio → segments → translations → subtitles → video output.

**Test Mode Support**: Built-in test segment extraction (`test_utils.py`) to process only first N minutes for development.

**Skip Detection**: Smart skipping of unnecessary stages (e.g., transcription when only BGM processing is needed).

**Retry Logic**: Robust error handling with exponential backoff for translation services.

**Convention Over Configuration**: Auto-directory mode follows naming conventions to minimize configuration.

## Configuration System

### Configuration Files
- `aicut.yaml`: Main configuration file with all processing parameters
- `aicut_test.yaml`: Test configuration with smaller parameters
- Configuration supports environment variable substitution using `${ENV_VAR}` syntax

### Configuration Hierarchy (highest priority first)
1. Command line arguments
2. YAML configuration file  
3. Environment variables
4. Default values in code

### Key Configuration Sections
- `transcribe`: Whisper model selection, device configuration, language settings
- `translation`: Translation provider, API keys, batch processing settings
- `subtitle`: SRT generation, hard/soft subtitle options, styling parameters
- `bgm`: Background music mixing, volume control, timing modes
- `slides`: Image sequence processing, transition effects, timing
- `chapter`: Chapter detection markers, splitting parameters

## Common Development Tasks

### Adding New Translation Provider
1. Add translation function following `_translate_deepseek()` pattern in `translator.py`
2. Update `Provider` type hint and add to provider selection in `translate_if_needed()`
3. Add provider-specific configuration fields to `TranslationConfig` with env var defaults
4. Add API key environment variable support with validation

### Adding New Processing Stage
1. Create processor class following existing patterns (config injection, lazy loading)
2. Add corresponding configuration dataclass in `config.py` with env var defaults
3. Integrate into `PipelineConfig` and add to 5-stage processing in `run_pipeline_with_config()`
4. Update CLI argument parsing in `build_parser()` and parameter mapping
5. Add to auto-directory convention detection if file-based

### Testing New Features
- Use test mode (`--test-mode --test-duration-minutes 1.0`) for rapid iteration
- Use smaller Whisper models (`tiny`, `base`) in test configurations
- Test with existing test files in `/tests/` that use mocking patterns
- Mock external services using pytest-mock as shown in `test_translator.py`

### Chapter Detection Customization
- Modify regex pattern in `detect_chapter_cues()` for different chapter markers
- Adjust `min_gap_seconds` to control chapter granularity
- Use SRT parsing for chapter detection from existing subtitle files

## Key Dependencies

- `whisper`: Audio transcription using OpenAI Whisper models (with device auto-detection)
- `moviepy`: Video/audio processing, composition, effects (TextClip for subtitles)
- `deep-translator`: Multi-provider translation services (Note: currently focused on DeepSeek)
- `srt`: SRT subtitle file parsing and generation with timing support
- `pyyaml`: Configuration file parsing for hierarchical configs
- `openai`: OpenAI-compatible API client (used for DeepSeek integration)
- `loguru`: Structured logging with context
- `python-dotenv`: Environment variable loading from .env files
- `tqdm`: Progress bars for long-running operations

## Environment Variables

**Translation APIs**:
- `DEEPSEEK_API_KEY`: DeepSeek API key (required for translation)
- `DEEPSEEK_BASE_URL`: DeepSeek API base URL (default: https://api.deepseek.com)
- `OPENAI_API_KEY`: OpenAI API key (if using OpenAI provider)
- `DEEPL_API_KEY`: DeepL API key (if using DeepL provider)

**Configuration Defaults**:
- `AICUT_TR_PROVIDER`: Default translation provider (default: google)
- `AICUT_TR_OPENAI_MODEL`: OpenAI model (default: gpt-4o-mini)
- `AICUT_TR_DEEPSEEK_MODEL`: DeepSeek model (default: deepseek-chat)
- `AICUT_TR_BATCH`: Translation batch size (default: 30)
- `AICUT_CHAPTER_MARKER`: Chapter detection marker (default: none)
- `AICUT_CHAPTER_MIN_GAP`: Minimum chapter gap in seconds (default: 60)
- `AICUT_LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR)

## File Organization

- `/aicut/`: Main package directory
- `/docs/`: Comprehensive documentation including architecture and usage guides
- `/examples/`: Usage examples and sample scripts
- `/tests/`: Test suite (requires pytest installation)
- `/youtube_downloader/`: External tools for media acquisition

## Performance Considerations

**Whisper Models**:
- `tiny` (~39MB, fastest, lower quality) - Good for testing
- `base` (~74MB, balanced) - Recommended for most use cases
- `small` (~244MB, better quality)
- `medium` (~769MB, high quality) 
- `large` (~1550MB, highest quality, slowest)

**Device Selection**:
- `auto`: Automatically detects CUDA GPU availability, falls back to CPU
- `cuda`: Force GPU usage (fails if CUDA unavailable)
- `cpu`: Force CPU usage (slower but more compatible)

**Translation Optimization**:
- Batch size configurable (default: 30 segments per request)
- Exponential backoff retry logic for API failures
- DeepSeek API is OpenAI-compatible for easy switching

**Development Optimization**:
- Test mode processes only first N minutes (configurable via `--test-duration-minutes`)
- Automatic test file cleanup with `cleanup_test_files()`
- Resume capability: existing SRT files are reused unless `--force` is specified
- Skip logic: BGM-only mode skips transcription entirely

**Memory Management**:
- Lazy loading of Whisper models (loaded only when needed)
- Model instances cached in processor objects
- MoviePy clips properly disposed with context managers