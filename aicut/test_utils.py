"""测试模式工具：快速提取音频片段用于测试"""

import logging
from pathlib import Path
from moviepy import VideoFileClip, AudioFileClip

logger = logging.getLogger(__name__)


def extract_test_segment(
    input_media: str | Path, 
    duration_minutes: float, 
    output_dir: str | Path
) -> Path:
    """
    提取音频/视频的前N分钟片段用于测试
    
    Args:
        input_media: 输入文件路径
        duration_minutes: 提取时长（分钟）
        output_dir: 输出目录
        
    Returns:
        提取的片段文件路径
    """
    input_path = Path(input_media)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 计算提取时长（秒）
    duration_seconds = duration_minutes * 60
    
    # 生成测试片段文件名
    stem = input_path.stem
    suffix = input_path.suffix
    test_filename = f"{stem}_test_{int(duration_minutes)}min{suffix}"
    test_output = output_dir / test_filename
    
    logger.info(f"提取测试片段: {input_path} -> {test_output} (前{duration_minutes}分钟)")
    
    try:
        # 判断是视频还是音频文件
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv'}
        audio_extensions = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'}
        
        if suffix.lower() in video_extensions:
            # 处理视频文件
            with VideoFileClip(str(input_path)) as clip:
                total_duration = clip.duration
                if total_duration <= duration_seconds:
                    logger.warning(f"文件总时长({total_duration:.1f}s)小于请求时长({duration_seconds:.1f}s)，使用完整文件")
                    return input_path
                
                # 提取前N分钟
                test_clip = clip.subclipped(0, duration_seconds)
                test_clip.write_videofile(
                    str(test_output),
                    codec='libx264',
                    audio_codec='aac',
                    logger=None
                )
                
        elif suffix.lower() in audio_extensions:
            # 处理音频文件
            with AudioFileClip(str(input_path)) as clip:
                total_duration = clip.duration
                if total_duration <= duration_seconds:
                    logger.warning(f"文件总时长({total_duration:.1f}s)小于请求时长({duration_seconds:.1f}s)，使用完整文件")
                    return input_path
                
                # 提取前N分钟
                test_clip = clip.subclipped(0, duration_seconds)
                test_clip.write_audiofile(
                    str(test_output),
                    logger=None
                )
        else:
            logger.error(f"不支持的文件格式: {suffix}")
            return input_path
            
        logger.info(f"测试片段已生成: {test_output}")
        return test_output
        
    except Exception as e:
        logger.error(f"提取测试片段失败: {e}")
        logger.info("使用原始文件继续处理")
        return input_path


def extract_test_bgm_noize(
    bgm_path: str | Path | None,
    noize_path: str | Path | None,
    duration_minutes: float,
    output_dir: str | Path
) -> tuple[Path | None, Path | None]:
    """
    提取BGM和白噪音的测试片段
    
    Args:
        bgm_path: BGM文件路径
        noize_path: 白噪音文件路径
        duration_minutes: 提取时长（分钟）
        output_dir: 输出目录
        
    Returns:
        (bgm_test_path, noize_test_path) 元组
    """
    test_bgm = None
    test_noize = None
    
    if bgm_path:
        try:
            test_bgm = extract_test_segment(bgm_path, duration_minutes, output_dir)
        except Exception as e:
            logger.warning(f"BGM测试片段提取失败: {e}，使用原文件")
            test_bgm = Path(bgm_path)
    
    if noize_path:
        try:
            test_noize = extract_test_segment(noize_path, duration_minutes, output_dir)
        except Exception as e:
            logger.warning(f"白噪音测试片段提取失败: {e}，使用原文件")
            test_noize = Path(noize_path)
    
    return test_bgm, test_noize


def cleanup_test_files(output_dir: str | Path, keep_final: bool = True):
    """
    清理测试文件
    
    Args:
        output_dir: 输出目录
        keep_final: 是否保留最终视频文件
    """
    output_dir = Path(output_dir)
    
    # 删除测试片段文件
    for test_file in output_dir.glob("*_test_*min.*"):
        if not keep_final or not test_file.name.endswith('.final.mp4'):
            try:
                test_file.unlink()
                logger.info(f"已删除测试文件: {test_file}")
            except Exception as e:
                logger.warning(f"删除测试文件失败 {test_file}: {e}")
