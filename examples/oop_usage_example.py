#!/usr/bin/env python3
"""
AiCut 面向对象架构使用示例

这个示例展示了如何使用新的面向对象接口来处理视频。
"""

from pathlib import Path
from aicut import (
    AiCutApplication, 
    ProcessingConfig, 
    TranscriptionConfig, 
    TranslationConfig,
    SubtitleConfig,
    VideoConfig,
    BgmConfig
)


def example_programmatic_usage():
    """编程接口使用示例"""
    print("=== 编程接口使用示例 ===")
    
    # 创建应用程序实例
    app = AiCutApplication()
    
    # 构建配置
    config = ProcessingConfig(
        input_path=Path("video.mp4"),
        output_dir=Path("outputs/example"),
        force=False,
        verbose=True,
        
        # 转写配置
        transcription=TranscriptionConfig(
            model="base",
            device="auto",
            language=None  # 自动检测
        ),
        
        # 翻译配置
        translation=TranslationConfig(
            target_language="zh-CN",
            provider="google",
            batch_size=30
        ),
        
        # 字幕配置
        subtitle=SubtitleConfig(
            make_srt="all"  # 生成所有类型的字幕
        ),
        
        # 视频配置
        video=VideoConfig(
            mux="none",
            hardsub="bi",  # 生成双语硬字幕
            bgm=BgmConfig(
                input_path="bgm.mp3",
                mode="truncate",
                gain_db=-14.0
            )
        )
    )
    
    try:
        # 执行处理
        result = app.run_from_config(config)
        
        # 查看结果
        print(f"转写段落数: {len(result.segments)}")
        print(f"翻译段落数: {len(result.zh_segments) if result.zh_segments else 0}")
        print(f"字幕文件: {result.srt_files}")
        print(f"最终产物: {result.final_product}")
        print(f"总耗时: {result.execution_summary.get('total_time', 0):.2f} 秒")
        
    except FileNotFoundError as e:
        print(f"文件未找到（这是正常的，因为示例文件不存在）: {e}")
    except Exception as e:
        print(f"处理失败: {e}")


def example_cli_compatibility():
    """CLI兼容性示例"""
    print("\n=== CLI兼容性示例 ===")
    
    # 新的CLI仍然保持向后兼容
    from aicut.app import main
    
    # 模拟命令行参数
    test_args = [
        "--input", "video.mp4",
        "--hardsub", "bi", 
        "--translate", "zh-CN",
        "--verbose"
    ]
    
    try:
        main(test_args)
    except FileNotFoundError:
        print("文件未找到（这是正常的，因为示例文件不存在）")
    except SystemExit:
        pass  # argparse会调用sys.exit


def example_individual_processors():
    """单独使用处理器示例"""
    print("\n=== 单独使用处理器示例 ===")
    
    from aicut import TranscriptionProcessor, TranslationProcessor
    from aicut.config import TranscriptionConfig, TranslationConfig
    
    # 创建转写处理器
    transcription_config = TranscriptionConfig(
        model="base",
        device="cpu"
    )
    transcription_processor = TranscriptionProcessor(transcription_config)
    
    # 创建翻译处理器  
    translation_config = TranslationConfig(
        target_language="zh-CN",
        provider="google"
    )
    translation_processor = TranslationProcessor(translation_config)
    
    print("处理器创建成功！")
    print(f"转写处理器: {transcription_processor.name}")
    print(f"翻译处理器: {translation_processor.name}")
    
    # 在实际使用中，你可以这样调用：
    # segments = transcription_processor.execute(Path("video.mp4"))
    # translated = translation_processor.execute(segments)


def example_state_management():
    """状态管理示例"""
    print("\n=== 状态管理示例 ===")
    
    from aicut.state import ProcessingState, ProcessingStages
    
    # 创建状态管理器
    state = ProcessingState(Path("outputs/example"))
    
    # 模拟保存检查点
    fake_segments = [{"index": 1, "text": "Hello", "start": 0, "end": 1}]
    state.save_checkpoint(ProcessingStages.TRANSCRIPTION, fake_segments)
    
    # 检查状态
    is_completed = state.is_stage_completed(ProcessingStages.TRANSCRIPTION)
    print(f"转写阶段是否完成: {is_completed}")
    
    # 获取进度摘要
    summary = state.get_progress_summary()
    print(f"进度摘要: {summary}")
    
    # 清理
    state.clear_all()
    print("状态已清理")


if __name__ == "__main__":
    print("🎬 AiCut 面向对象架构使用示例")
    print("=" * 50)
    
    example_programmatic_usage()
    example_cli_compatibility() 
    example_individual_processors()
    example_state_management()
    
    print("\n✨ 示例运行完成！")
    print("\n💡 提示：")
    print("- 新架构提供了更灵活的编程接口")
    print("- CLI接口保持完全向后兼容")
    print("- 可以单独使用各个处理器")
    print("- 支持状态管理和断点续传")
    print("- 配置管理更加统一和类型安全")

