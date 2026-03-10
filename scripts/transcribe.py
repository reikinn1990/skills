import whisper
import sys
from pathlib import Path


def format_srt_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def transcribe(audio_path, output_path=None, model_size="base", language=None):
    audio_path = Path(audio_path)
    if not audio_path.exists():
        print(f"错误: 音频文件不存在: {audio_path}")
        sys.exit(1)
    
    output_path = Path(output_path) if output_path else audio_path.with_suffix(".srt")
    
    print(f"加载 Whisper {model_size} 模型...")
    model = whisper.load_model(model_size)
    
    print(f"正在识别音频: {audio_path.name}...")
    result = model.transcribe(str(audio_path), language=language)
    
    with open(output_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], 1):
            start = format_srt_time(seg["start"])
            end = format_srt_time(seg["end"])
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{seg['text'].strip()}\n\n")
    
    print(f"字幕已保存到: {output_path}")
    print(f"识别到 {len(result['segments'])} 个片段")
    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python transcribe.py <音频文件> [输出字幕文件] [模型大小] [语言]")
        print("模型大小: tiny, base, small, medium, large (默认: base)")
        print("语言: zh, en, ja, ko 等 (默认: 自动检测)")
        sys.exit(1)
    
    audio_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    model_size = sys.argv[3] if len(sys.argv) > 3 else "base"
    language = sys.argv[4] if len(sys.argv) > 4 else None
    
    transcribe(audio_path, output_path, model_size, language)
