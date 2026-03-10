import json
import sys
from pathlib import Path


def format_time_display(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def load_segments(srt_path):
    segments = []
    import re
    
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
                h = int(parts[0])
                m = int(parts[1])
                s = float(parts[2])
                return h * 3600 + m * 60 + s
            
            start = parse_time(start_str)
            end = parse_time(end_str)
            
            segments.append({
                "index": index,
                "start": start,
                "end": end,
                "text": text
            })
        except:
            continue
    
    return segments


def generate_html(output_dir, video_name):
    output_dir = Path(output_dir)
    frames_dir = output_dir / "frames"
    srt_path = output_dir / "subtitles.srt"
    
    if not srt_path.exists():
        print(f"错误: 字幕文件不存在: {srt_path}")
        sys.exit(1)
    
    segments = load_segments(srt_path)
    
    frames_html = ""
    for seg in segments:
        frame_file = f"frame_{seg['index']:03d}.jpg"
        time_str = seg["start"]
        text = seg["text"].strip().replace('"', '&quot;').replace("'", "\\'")
        
        frames_html += f'''            <div class="frame-item" onclick="seekTo({time_str})">
                <img src="frames/{frame_file}" alt="帧{seg['index']}">
                <div class="frame-info">
                    <div class="frame-time">{format_time_display(time_str)}</div>
                    <div class="frame-text">{text[:40]}{'...' if len(text) > 40 else ''}</div>
                </div>
            </div>
'''
    
    segments_json = json.dumps([{
        "start": s["start"],
        "end": s["end"],
        "text": s["text"]
    } for s in segments])
    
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


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python generate_html.py <输出目录> [视频文件名]")
        sys.exit(1)
    
    output_dir = sys.argv[1]
    video_name = sys.argv[2] if len(sys.argv) > 2 else "video.mp4"
    
    generate_html(output_dir, video_name)
