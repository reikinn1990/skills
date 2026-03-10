---
name: video-subtitle-keyframes
description: 视频字幕识别与关键帧定位交互工具。自动识别视频语音生成带时间戳字幕，按字幕时间截取关键帧，生成可交互预览页面（点击关键帧跳转视频时间），并导出DOCX文档。适用于课程视频知识点定位、会议重点回顾、教学内容切片化管理。
---

# 视频字幕识别与关键帧定位交互工具

## 功能概述

1. **语音转字幕** - 使用 Whisper 自动识别视频语音，生成带时间戳的 SRT 字幕
2. **关键帧截取** - 按字幕开始时间自动截图，保存为图片
3. **交互预览** - 生成 HTML 页面，左侧视频播放，右侧关键帧缩略图墙，点击跳转
4. **DOCX 导出** - 生成带图片与时间戳的 Word 文档

## 使用方式

```bash
# 完整流程：一键处理视频
python scripts/process_video.py <视频文件路径> [输出目录]

# 分步执行
python scripts/extract_audio.py <视频文件>          # 1. 提取音频
python scripts/transcribe.py <音频文件>             # 2. 语音识别生成字幕
python scripts/extract_frames.py <视频文件> <字幕文件> # 3. 按字幕时间截帧
python scripts/generate_html.py <输出目录>           # 4. 生成交互页面
python scripts/export_docx.py <输出目录>              # 5. 导出 DOCX
```

## 依赖安装

```bash
pip install opencv-python whisper ffmpeg-python python-docx pillow
```

## 输出结构

```
输出目录/
├── video.wav           # 提取的音频
├── subtitles.srt      # 生成的字幕
├── frames/            # 关键帧图片
│   ├── frame_001.jpg
│   ├── frame_002.jpg
│   └── ...
├── preview.html       # 交互预览页面
└── result.docx       # 导出文档
```

## 核心脚本

### process_video.py - 完整流程

```python
import subprocess, sys, os
from pathlib import Path

def process_video(video_path, output_dir=None):
    video_path = Path(video_path).resolve()
    if not video_path.exists():
        print(f"错误: 视频文件不存在: {video_path}")
        sys.exit(1)
    
    output_dir = Path(output_dir) if output_dir else video_path.parent / f"{video_path.stem}_output"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    audio_path = output_dir / "video.wav"
    subtitle_path = output_dir / "subtitles.srt"
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    
    # 1. 提取音频
    print("步骤1: 提取音频...")
    subprocess.run([
        "ffmpeg", "-i", str(video_path), "-vn", "-acodec", "pcm_s16le",
        "-ar", "16000", "-ac", "1", str(audio_path)
    ], check=True)
    
    # 2. 语音识别
    print("步骤2: 语音识别...")
    import whisper
    model = whisper.load_model("base")
    result = model.transcribe(str(audio_path), language="zh")
    
    with open(subtitle_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], 1):
            start = format_time(seg["start"])
            end = format_time(seg["end"])
            f.write(f"{i}\n{start} --> {end}\n{seg["text"].strip()}\n\n")
    
    # 3. 截取关键帧
    print("步骤3: 截取关键帧...")
    import cv2
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    for i, seg in enumerate(result["segments"], 1):
        frame_time = seg["start"]
        frame_number = int(frame_time * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        if ret:
            cv2.imwrite(str(frames_dir / f"frame_{i:03d}.jpg"), frame)
    cap.release()
    
    # 4. 生成 HTML
    print("步骤4: 生成交互页面...")
    generate_interactive_html(output_dir, video_path.name, result["segments"])
    
    # 5. 导出 DOCX
    print("步骤5: 导出 DOCX...")
    export_to_docx(output_dir, video_path.stem, result["segments"])
    
    print(f"完成! 输出目录: {output_dir}")

def format_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python process_video.py <视频文件> [输出目录]")
        sys.exit(1)
    process_video(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
```

### generate_interactive_html.py - 生成交互页面

```python
from pathlib import Path

def generate_interactive_html(output_dir, video_name, segments):
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>视频字幕与关键帧预览</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ display: flex; height: 100vh; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
        .left {{ flex: 1; display: flex; flex-direction: column; background: #1a1a1a; }}
        .video-container {{ flex: 1; display: flex; align-items: center; justify-content: center; }}
        video {{ max-width: 100%; max-height: 100%; }}
        .subtitle-bar {{ padding: 15px; background: #2a2a2a; color: white; text-align: center; font-size: 18px; min-height: 60px; }}
        .right {{ width: 400px; overflow-y: auto; background: #f5f5f5; padding: 10px; }}
        .frame-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }}
        .frame-item {{ cursor: pointer; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); transition: transform 0.2s; }}
        .frame-item:hover {{ transform: scale(1.02); }}
        .frame-item img {{ width: 100%; display: block; }}
        .frame-info {{ padding: 8px; background: white; }}
        .frame-time {{ font-size: 12px; color: #666; }}
        .frame-text {{ font-size: 13px; color: #333; margin-top: 4px; }}
    </style>
</head>
<body>
    <div class="left">
        <div class="video-container">
            <video id="video" controls>
                <source src="{video_name}" type="video/mp4">
            </video>
        </div>
        <div class="subtitle-bar" id="subtitle">点击关键帧跳转播放</div>
    </div>
    <div class="right">
        <div class="frame-grid">
'''
    
    frames_dir = output_dir / "frames"
    for i, seg in enumerate(segments, 1):
        frame_file = f"frame_{i:03d}.jpg"
        time_str = seg["start"]
        text = seg["text"].strip()
        html += f'''            <div class="frame-item" onclick="seekTo({time_str})">
                <img src="frames/{frame_file}" alt="帧{i}">
                <div class="frame-info">
                    <div class="frame-time">{format_time_display(time_str)}</div>
                    <div class="frame-text">{text[:30]}{'...' if len(text) > 30 else ''}</div>
                </div>
            </div>
'''
    
    html += '''        </div>
    </div>
    <script>
        const video = document.getElementById('video');
        const subtitle = document.getElementById('subtitle');
        const segments = ''' + str(segments).replace("'", '"') + ''';
        
        video.ontimeupdate = () => {
            const t = video.currentTime;
            const seg = segments.find(s => t >= s.start && t <= s.end);
            subtitle.textContent = seg ? seg.text : '点击关键帧跳转播放';
        };
        
        function seekTo(time) {
            video.currentTime = time;
            video.play();
        }
    </script>
</body>
</html>'''
    
    with open(output_dir / "preview.html", "w", encoding="utf-8") as f:
        f.write(html)

def format_time_display(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"
```

### export_docx.py - 导出 DOCX

```python
from docx import Document
from docx.shared import Inches, Pt
from pathlib import Path

def export_to_docx(output_dir, video_name, segments):
    doc = Document()
    doc.add_heading(f"视频字幕与关键帧: {video_name}", 0)
    
    frames_dir = output_dir / "frames"
    
    for i, seg in enumerate(segments, 1):
        frame_file = frames_dir / f"frame_{i:03d}.jpg"
        
        doc.add_heading(f"段落 {i}", level=2)
        doc.add_paragraph(f"时间: {format_time_display(seg['start'])} - {format_time_display(seg['end'])}")
        doc.add_paragraph(f"字幕: {seg['text'].strip()}")
        
        if frame_file.exists():
            try:
                doc.add_picture(str(frame_file), width=Inches(4))
            except:
                pass
        doc.add_paragraph("")
    
    doc.save(output_dir / "result.docx")

def format_time_display(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"
```

## 注意事项

- Whisper 模型下载需要网络，首次运行会自动下载
- 大视频建议使用 "base" 或 "small" 模型以节省时间
- 确保已安装 FFmpeg: `brew install ffmpeg`
