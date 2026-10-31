#!/usr/bin/env python3
import sys
import os
import re
import json
import urllib.request
import urllib.parse
from youtube_transcript_api import YouTubeTranscriptApi

def get_default_raw_dir():
    vault = os.environ.get("VAULT_DIR")
    if vault:
        return os.path.join(os.path.expanduser(vault), "YouTube Digests", "Raw Transcripts")
    home = os.path.expanduser("~")
    for candidate in [
        os.path.join(home, "Vault", "MyObsidian"),
        os.path.join(home, "Documents", "Obsidian"),
        os.path.join(home, "Vault"),
        os.path.join(home, "Documents", "AI_Workspace"),
    ]:
        if os.path.isdir(candidate):
            return os.path.join(candidate, "YouTube Digests", "Raw Transcripts")
    return os.path.join(home, "Documents", "AI_Workspace", "YouTube Digests", "Raw Transcripts")

DEFAULT_RAW_DIR = get_default_raw_dir()

def clean_input_path(path_str):
    """Normalize input path: handle quotes, bash escapes, user home dir."""
    if not path_str:
        return ""
    p = path_str.strip()
    if (p.startswith('"') and p.endswith('"')) or (p.startswith("'") and p.endswith("'")):
        p = p[1:-1].strip()
    p = p.replace(r'\ ', ' ')
    p = os.path.expanduser(p)
    return p

def clean_title_from_filename(filename):
    """Derive clean, readable video title from a local subtitle filename."""
    base = os.path.splitext(filename)[0]
    # Remove secondary subtitle extensions (.en, .zh-Hans, .auto, etc.)
    base = re.sub(r'\.(en|zh|zh-Hans|zh-Hant|auto|sub|transcript|vtt|srt|txt)$', '', base, flags=re.I)
    # Strip DownSub / website tags and language indicators
    base = re.sub(r'\[(?:English|Chinese|Korean|Japanese|auto-generated|DownSub\.com)[^\]]*\]', '', base, flags=re.I)
    base = re.sub(r'\[DownSub\.com\]', '', base, flags=re.I)
    # Remove metadata tags like (1080p), [4K], (Official Video), (1), (2)
    base = re.sub(r'[\(\[\{][^\)\]\}]*(?:1080p|720p|4k|hd|official|video|subtitles|auto-generated)[\)\]\}]', '', base, flags=re.I)
    base = re.sub(r'\s*\(\d+\)$', '', base)
    # Replace underscores/dashes with spaces and clean up
    base = re.sub(r'[_\-]+', ' ', base).strip()
    return base if base else "Untitled Subtitle"

def extract_video_id(url_or_id):
    if not url_or_id:
        return None
    url_or_id = url_or_id.strip()
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    
    patterns = [
        r'(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/shorts\/|\/live\/|\/e\/)([a-zA-Z0-9_-]{11})',
        r'[\?\&]v=([a-zA-Z0-9_-]{11})'
    ]
    for p in patterns:
        m = re.search(p, url_or_id)
        if m:
            return m.group(1)
    return None

def get_video_title(video_id):
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        oembed_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(url)}&format=json"
        req = urllib.request.Request(oembed_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data.get('title', f"YouTube Video {video_id}"), data.get('author_name', "Unknown Author")
    except Exception:
        return f"YouTube Video {video_id}", "Unknown Author"

def fetch_transcript(video_id, preferred_langs=None):
    """
    Lightweight, Zero-GPU Online Subtitle Fetching.
    Fails fast if YouTube blocks or creator disabled captions.
    """
    if preferred_langs is None:
        preferred_langs = ['en', 'en-US', 'en-GB']
    
    ytt = YouTubeTranscriptApi()
    try:
        transcript_list = ytt.list(video_id)
        
        for lang in preferred_langs:
            try:
                t = transcript_list.find_manually_created_transcript([lang])
                return t.fetch()
            except Exception:
                pass

        for lang in preferred_langs:
            try:
                t = transcript_list.find_generated_transcript([lang])
                return t.fetch()
            except Exception:
                pass

        try:
            return ytt.fetch(video_id, languages=preferred_langs)
        except Exception:
            pass

        for t in transcript_list:
            if getattr(t, 'is_translatable', False):
                try:
                    return t.translate('en').fetch()
                except Exception:
                    pass

        for t in transcript_list:
            try:
                return t.fetch()
            except Exception:
                pass
    except Exception:
        pass

    raise RuntimeError(
        f"NO_CAPTIONS_FOUND: Could not retrieve captions for YouTube video '{video_id}'. "
        "YouTube may have rate-limited the IP or disabled captions. "
        "Please download the subtitle file manually and provide its local path or text."
    )

def parse_local_subtitle_file(file_path):
    """Parse local SRT, VTT, JSON, or plain text subtitle files with zero data loss."""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read().strip()
    
    # 1. Try JSON (YouTube timedtext JSON or standard array)
    if content.startswith('{') or content.startswith('['):
        try:
            data = json.loads(content)
            items = []
            if isinstance(data, list):
                for d in data:
                    txt = d.get('text') or ''
                    st = float(d.get('start', 0.0))
                    if txt:
                        items.append({'text': str(txt).strip(), 'start': st})
                if items:
                    return items
            elif isinstance(data, dict) and 'events' in data:
                for ev in data.get('events', []):
                    st = float(ev.get('tStartMs', 0)) / 1000.0
                    segs = ev.get('segs', [])
                    txt = ''.join(s.get('utf8', '') for s in segs).strip()
                    if txt and txt != '\n':
                        items.append({'text': txt, 'start': st})
                if items:
                    return items
        except Exception:
            pass

    # 2. Try SRT / WebVTT format
    content_clean = re.sub(r'<[^>]+>', '', content)  # Strip HTML tags
    srt_pattern = re.compile(r'(?:(\d+):)?(\d+):(\d+)[,\.](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[,\.](\d+)')
    lines = content_clean.splitlines()
    items = []
    curr_time = 0.0
    text_buffer = []

    def to_sec(h, m, s, ms):
        hours = float(h) if h else 0.0
        millis = float(ms) / (1000 if len(ms) == 3 else 100)
        return hours * 3600 + float(m) * 60 + float(s) + millis

    for line in lines:
        line_clean = line.strip()
        if not line_clean or line_clean.isdigit():
            continue
        if line_clean.startswith(('WEBVTT', 'Kind:', 'Language:', 'NOTE')):
            continue
        m = srt_pattern.search(line_clean)
        if m:
            if text_buffer:
                items.append({'text': ' '.join(text_buffer), 'start': curr_time})
                text_buffer = []
            curr_time = to_sec(m.group(1), m.group(2), m.group(3), m.group(4))
        else:
            text_buffer.append(line_clean)

    if text_buffer:
        items.append({'text': ' '.join(text_buffer), 'start': curr_time})

    if items:
        return items

    # 3. Try bracketed timestamps [MM:SS] or [HH:MM:SS]
    bracket_pattern = re.compile(r'\[(?:(\d+):)?(\d+):(\d+)\]\s*(.*)')
    for line in lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        bm = bracket_pattern.match(line_clean)
        if bm:
            h = float(bm.group(1)) if bm.group(1) else 0.0
            st = h * 3600 + float(bm.group(2)) * 60 + float(bm.group(3))
            txt = bm.group(4).strip()
            if txt:
                items.append({'text': txt, 'start': st})
        else:
            items.append({'text': line_clean, 'start': 0.0})

    if items:
        return items

    # 4. Fallback: single text block
    return [{'text': content, 'start': 0.0}]

def format_timestamp(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"[{h:02d}:{m:02d}:{s:02d}]"
    return f"[{m:02d}:{s:02d}]"

def extract_text_and_start(item):
    if isinstance(item, dict):
        text = item.get('text') or ''
        start = item.get('start') or 0.0
    else:
        text = getattr(item, 'text', '') or ''
        start = getattr(item, 'start', 0.0) or 0.0
    try:
        start_float = float(start)
    except (ValueError, TypeError):
        start_float = 0.0
    return str(text).replace('\n', ' ').strip(), start_float

def format_transcript_text(transcript_data, include_timestamps=True):
    lines = []
    current_chunk = []
    last_time = 0.0
    
    for item in transcript_data:
        text, start = extract_text_and_start(item)
        if not text or text.lower() in ('[music]', '[applause]', '[laughter]', '♪♪♪', '[♪♪♪]'):
            continue
            
        if include_timestamps:
            if not current_chunk:
                last_time = start
                current_chunk.append(text)
            elif start - last_time < 25 and len(' '.join(current_chunk)) < 250:
                current_chunk.append(text)
            else:
                lines.append(f"{format_timestamp(last_time)} {' '.join(current_chunk)}")
                current_chunk = [text]
                last_time = start
        else:
            current_chunk.append(text)
            if len(' '.join(current_chunk)) > 300:
                lines.append(' '.join(current_chunk))
                current_chunk = []

    if current_chunk:
        if include_timestamps:
            lines.append(f"{format_timestamp(last_time)} {' '.join(current_chunk)}")
        else:
            lines.append(' '.join(current_chunk))
            
    return '\n\n'.join(lines)

def sanitize_filename(name):
    return re.sub(r'[\/\\:\*\?\"<>\|]', '_', name).strip()

def auto_save_raw(source_id, title, formatted_text):
    try:
        os.makedirs(DEFAULT_RAW_DIR, exist_ok=True)
        safe_title = sanitize_filename(title)
        raw_file = os.path.join(DEFAULT_RAW_DIR, f"{safe_title} (Raw Transcript).txt")
        with open(raw_file, 'w', encoding='utf-8') as f:
            f.write(formatted_text)
        return raw_file
    except Exception:
        return None

def main():
    flags = [a for a in sys.argv[1:] if a.startswith('-')]
    positionals = [a for a in sys.argv[1:] if not a.startswith('-')]
    
    if not positionals:
        print("Usage: fetch_youtube.py <local_subtitle_file.srt/vtt/json/txt OR YouTube URL> [--no-timestamps] [--json]")
        sys.exit(1)
        
    raw_input = positionals[0]
    target = clean_input_path(raw_input)
    no_ts = '--no-timestamps' in flags
    as_json = '--json' in flags

    # Priority 1: User provided a local subtitle file
    if os.path.isfile(target):
        file_path = os.path.abspath(target)
        file_base = os.path.basename(file_path)
        title = clean_title_from_filename(file_base)
        author = "Local Subtitle Import"
        source_id = "local_file"
        data = parse_local_subtitle_file(file_path)
        formatted_text = format_transcript_text(data, include_timestamps=not no_ts)
        saved_path = auto_save_raw(source_id, title, formatted_text)
        
        if as_json:
            out = {
                'source_type': 'local_file',
                'source_id': source_id,
                'title': title,
                'author': author,
                'url': file_path,
                'raw_file': saved_path,
                'transcript': formatted_text,
                'raw_items_count': len(data)
            }
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(f"TITLE: {title}")
            print(f"AUTHOR: {author}")
            print(f"LOCAL_FILE: {file_path}")
            print(f"RAW_FILE: {saved_path}")
            print(f"ITEMS: {len(data)}")
            print("---")
            print(formatted_text)
        return

    # Priority 2: Online YouTube URL
    video_id = extract_video_id(target)
    if not video_id:
        print(f"Error: Target '{raw_input}' is neither an existing local file nor a valid YouTube URL.", file=sys.stderr)
        sys.exit(1)
        
    title, author = get_video_title(video_id)
    
    try:
        data = fetch_transcript(video_id)
    except Exception as e:
        err_str = str(e)
        if "NO_CAPTIONS_FOUND" in err_str:
            print(f"[NO_CAPTIONS] {err_str}", file=sys.stderr)
            sys.exit(2)
        print(f"Error fetching transcript: {e}", file=sys.stderr)
        sys.exit(1)
        
    formatted_text = format_transcript_text(data, include_timestamps=not no_ts)
    saved_path = auto_save_raw(video_id, title, formatted_text)

    if as_json:
        out = {
            'source_type': 'youtube_online',
            'source_id': video_id,
            'title': title,
            'author': author,
            'url': f"https://www.youtube.com/watch?v={video_id}",
            'raw_file': saved_path,
            'transcript': formatted_text,
            'raw_items_count': len(data)
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"TITLE: {title}")
        print(f"AUTHOR: {author}")
        print(f"URL: https://www.youtube.com/watch?v={video_id}")
        print(f"RAW_FILE: {saved_path}")
        print(f"ITEMS: {len(data)}")
        print("---")
        print(formatted_text)

if __name__ == '__main__':
    main()
