import subprocess
import sys
from pathlib import Path


def extract_audio(video_path, output_path=None):
    video_path = Path(video_path)
    if not video_path.exists():
        print(f"错误: 视频文件不存在: {video_path}")
        sys.exit(1)
    
    output_path = Path(output_path) if output_path else video_path.with_suffix(".wav")
    
    print(f"从 {video_path.name} 提取音频...")
    subprocess.run([
        "ffmpeg", "-i", str(video_path), "-vn",
        "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        "-y", str(output_path)
    ], check=True)
    
    print(f"音频已保存到: {output_path}")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python extract_audio.py <视频文件> [输出音频文件]")
        sys.exit(1)
    
    video_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    extract_audio(video_path, output_path)
