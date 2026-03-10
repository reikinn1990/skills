from docx import Document
from docx.shared import Inches, Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
import sys
from pathlib import Path
import re


def format_time_display(seconds):
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def load_segments(srt_path):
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


def export_docx(output_dir, video_name):
    output_dir = Path(output_dir)
    frames_dir = output_dir / "frames"
    srt_path = output_dir / "subtitles.srt"
    
    if not srt_path.exists():
        print(f"错误: 字幕文件不存在: {srt_path}")
        sys.exit(1)
    
    segments = load_segments(srt_path)
    
    doc = Document()
    
    title = doc.add_heading(f"视频字幕与关键帧", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph(f"视频文件: {video_name}")
    doc.add_paragraph(f"总片段数: {len(segments)}")
    doc.add_paragraph("")
    
    for seg in segments:
        doc.add_heading(f"片段 {seg['index']}", level=2)
        
        time_para = doc.add_paragraph()
        time_para.add_run(f"时间: ").bold = True
        time_para.add_run(f"{format_time_display(seg['start'])} - {format_time_display(seg['end'])}")
        
        text_para = doc.add_paragraph()
        text_para.add_run("字幕: ").bold = True
        text_para.add_run(seg['text'].strip())
        
        frame_file = frames_dir / f"frame_{seg['index']:03d}.jpg"
        if frame_file.exists():
            try:
                doc.add_picture(str(frame_file), width=Cm(12))
            except Exception as e:
                print(f"警告: 无法添加图片 {frame_file}: {e}")
        
        doc.add_paragraph("")
    
    output_path = output_dir / "result.docx"
    doc.save(output_path)
    print(f"DOCX 文档已导出: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python export_docx.py <输出目录> [视频名]")
        sys.exit(1)
    
    output_dir = sys.argv[1]
    video_name = sys.argv[2] if len(sys.argv) > 2 else "video"
    
    export_docx(output_dir, video_name)
