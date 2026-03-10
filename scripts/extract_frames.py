import cv2
import sys
from pathlib import Path
import re


def parse_srt_time(time_str):
    time_str = time_str.replace(",", ".")
    parts = time_str.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = float(parts[2])
    return hours * 3600 + minutes * 60 + seconds


def parse_srt(srt_path):
    segments = []
    with open(srt_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    blocks = re.split(r'\n\n+', content.strip())
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        
        try:
            index = int(lines[0])
            time_line = lines[1]
            text = "\n".join(lines[2:])
            
            start_time, end_time = time_line.split(" --> ")
            start = parse_srt_time(start_time.strip())
            end = parse_srt_time(end_time.strip())
            
            segments.append({
                "index": index,
                "start": start,
                "end": end,
                "text": text
            })
        except:
            continue
    
    return segments


def extract_frames(video_path, srt_path, output_dir=None, quality=85):
    video_path = Path(video_path)
    srt_path = Path(srt_path)
    
    if not video_path.exists():
        print(f"错误: 视频文件不存在: {video_path}")
        sys.exit(1)
    
    if not srt_path.exists():
        print(f"错误: 字幕文件不存在: {srt_path}")
        sys.exit(1)
    
    output_dir = Path(output_dir) if output_dir else video_path.parent / "frames"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    segments = parse_srt(srt_path)
    print(f"从 {srt_path.name} 加载了 {len(segments)} 个字幕段")
    
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"视频帧率: {fps:.2f} fps")
    
    frame_count = 0
    for seg in segments:
        frame_time = seg["start"]
        frame_number = int(frame_time * fps)
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        
        if ret:
            frame_path = output_dir / f"frame_{seg['index']:03d}.jpg"
            cv2.imwrite(str(frame_path), frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
            frame_count += 1
        else:
            print(f"警告: 无法读取帧 {seg['index']}")
    
    cap.release()
    print(f"已截取 {frame_count} 个关键帧到: {output_dir}")
    return output_dir


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python extract_frames.py <视频文件> <字幕文件> [输出目录] [质量]")
        sys.exit(1)
    
    video_path = sys.argv[1]
    srt_path = sys.argv[2]
    output_dir = sys.argv[3] if len(sys.argv) > 3 else None
    quality = int(sys.argv[4]) if len(sys.argv) > 4 else 85
    
    extract_frames(video_path, srt_path, output_dir, quality)
