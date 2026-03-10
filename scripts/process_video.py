#!/usr/bin/env python3
import subprocess
import sys
import cv2
import whisper
import re
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


def format_srt_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_time_display(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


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
            
            start_str, end_str = time_line.split(" --> ")
            
            def parse_time(ts):
                ts = ts.strip().replace(",", ".")
                parts = ts.split(":")
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
            
            segments.append({"index": index, "start": parse_time(start_str), "end": parse_time(end_str), "text": text})
        except:
            continue
    return segments


def process_video(video_path, output_dir=None, model_size="base"):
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
    
    print("=" * 50)
    print("步骤 1/5: 提取音频...")
    print("=" * 50)
    subprocess.run([
        "ffmpeg", "-i", str(video_path), "-vn",
        "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", "-y", str(audio_path)
    ], check=True, capture_output=True)
    print(f"音频已保存: {audio_path}\n")
    
    print("=" * 50)
    print("步骤 2/5: 语音识别 (Whisper)...")
    print("=" * 50)
    print(f"加载模型: {model_size}...")
    model = whisper.load_model(model_size)
    print(f"识别中: {audio_path.name}...")
    result = model.transcribe(str(audio_path), language="zh")
    
    with open(subtitle_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(result["segments"], 1):
            start = format_srt_time(seg["start"])
            end = format_srt_time(seg["end"])
            f.write(f"{i}\n{start} --> {end}\n{seg['text'].strip()}\n\n")
    print(f"字幕已保存: {subtitle_path}")
    print(f"识别到 {len(result['segments'])} 个片段\n")
    
    print("=" * 50)
    print("步骤 3/5: 截取关键帧...")
    print("=" * 50)
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print(f"视频帧率: {fps:.2f}")
    
    for i, seg in enumerate(result["segments"], 1):
        frame_number = int(seg["start"] * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        ret, frame = cap.read()
        if ret:
            cv2.imwrite(str(frames_dir / f"frame_{i:03d}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    cap.release()
    print(f"已截取 {len(result['segments'])} 个关键帧\n")
    
    print("=" * 50)
    print("步骤 4/5: 生成交互预览页面...")
    print("=" * 50)
    generate_html(output_dir, video_path.name, result["segments"])
    print()
    
    print("=" * 50)
    print("步骤 5/5: 导出 DOCX 文档...")
    print("=" * 50)
    export_docx(output_dir, video_path.stem, result["segments"])
    print()
    
    print("=" * 50)
    print("处理完成!")
    print("=" * 50)
    print(f"输出目录: {output_dir}")
    print(f"  ├── video.wav          (音频)")
    print(f"  ├── subtitles.srt      (字幕)")
    print(f"  ├── frames/             (关键帧)")
    print(f"  ├── preview.html       (交互页面)")
    print(f"  └── result.docx        (Word文档)")
    print("\n在浏览器中打开 preview.html 即可预览!")
    print("点击关键帧可跳转到对应视频时间")


def generate_html(output_dir, video_name, segments):
    import json
    
    frames_html = ""
    for seg in segments:
        frame_file = f"frame_{seg['index']:03d}.jpg"
        text = seg["text"].strip().replace('"', '&quot;').replace("'", "\\'")
        frames_html += f'''            <div class="frame-item" onclick="seekTo({seg['start']})">
                <img src="frames/{frame_file}" alt="帧{seg['index']}">
                <div class="frame-info">
                    <div class="frame-time">{format_time_display(seg['start'])}</div>
                    <div class="frame-text">{text[:40]}{'...' if len(text) > 40 else ''}</div>
                </div>
            </div>
'''
    
    segments_json = json.dumps([{"start": s["start"], "end": s["end"], "text": s["text"]} for s in segments])
    
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>视频字幕与关键帧预览</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ display: flex; height: 100vh; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #1a1a1a; }}
        .left {{ flex: 1; display: flex; flex-direction: column; }}
        .video-container {{ flex: 1; display: flex; align-items: center; justify-content: center; background: #000; }}
        video {{ max-width: 100%; max-height: 100%; }}
        .subtitle-bar {{ padding: 20px; background: #2a2a2a; color: white; text-align: center; font-size: 18px; min-height: 70px; display: flex; align-items: center; justify-content: center; }}
        .right {{ width: 420px; overflow-y: auto; background: #f0f0f0; padding: 15px; }}
        .right h3 {{ margin-bottom: 15px; color: #333; }}
        .frame-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }}
        .frame-item {{ cursor: pointer; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.15); transition: transform 0.2s, box-shadow 0.2s; background: white; }}
        .frame-item:hover {{ transform: scale(1.03); box-shadow: 0 4px 16px rgba(0,0,0,0.2); }}
        .frame-item img {{ width: 100%; display: block; }}
        .frame-info {{ padding: 10px; }}
        .frame-time {{ font-size: 12px; color: #007aff; font-weight: 600; }}
        .frame-text {{ font-size: 13px; color: #333; margin-top: 6px; line-height: 1.4; }}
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
        <h3>关键帧目录 ({len(segments)} 个)</h3>
        <div class="frame-grid">
{frames_html}        </div>
    </div>
    <script>
        const video = document.getElementById('video');
        const subtitle = document.getElementById('subtitle');
        const segments = {segments_json};
        
        video.ontimeupdate = () => {{
            const t = video.currentTime;
            const seg = segments.find(s => t >= s.start && t <= s.end);
            subtitle.textContent = seg ? seg.text : '点击关键帧跳转播放';
        }};
        
        function seekTo(time) {{
            video.currentTime = time;
            video.play();
        }}
    </script>
</body>
</html>'''
    
    with open(output_dir / "preview.html", "w", encoding="utf-8") as f:
        f.write(html)
    print(f"交互页面已生成: {output_dir / 'preview.html'}")


def export_docx(output_dir, video_name, segments):
    doc = Document()
    title = doc.add_heading(f"视频字幕与关键帧", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(f"视频文件: {video_name}")
    doc.add_paragraph(f"总片段数: {len(segments)}")
    doc.add_paragraph("")
    
    frames_dir = output_dir / "frames"
    
    for seg in segments:
        doc.add_heading(f"片段 {seg['index']}", level=2)
        
        time_para = doc.add_paragraph()
        time_para.add_run("时间: ").bold = True
        time_para.add_run(f"{format_time_display(seg['start'])} - {format_time_display(seg['end'])}")
        
        text_para = doc.add_paragraph()
        text_para.add_run("字幕: ").bold = True
        text_para.add_run(seg['text'].strip())
        
        frame_file = frames_dir / f"frame_{seg['index']:03d}.jpg"
        if frame_file.exists():
            try:
                doc.add_picture(str(frame_file), width=Cm(12))
            except:
                pass
        
        doc.add_paragraph("")
    
    output_path = output_dir / "result.docx"
    doc.save(output_path)
    print(f"DOCX 文档已导出: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("视频字幕识别与关键帧定位工具")
        print("=" * 50)
        print("用法: python process_video.py <视频文件> [输出目录] [模型大小]")
        print()
        print("参数:")
        print("  视频文件    要处理的视频文件路径 (必需)")
        print("  输出目录    输出目录 (可选，默认: 视频名_output)")
        print("  模型大小    Whisper 模型: tiny, base, small, medium, large")
        print("              (可选，默认: base，更大模型识别更准但更慢)")
        print()
        print("示例:")
        print("  python process_video.py /path/to/video.mp4")
        print("  python process_video.py /path/to/video.mp4 /path/to/output small")
        sys.exit(1)
    
    video_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    model_size = sys.argv[3] if len(sys.argv) > 3 else "base"
    
    process_video(video_path, output_dir, model_size)
