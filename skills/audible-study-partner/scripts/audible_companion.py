#!/usr/bin/env python3
"""
Audible Study Partner · Core Companion CLI
Zero-friction chapter extraction, browser reading-context sniffing,
Obsidian note archiving, and Anki-miner pipeline bridge.
"""

import os
import sys
import re
import json
import html
import argparse
import subprocess
from pathlib import Path

ROOT_DIR = Path.home() / "Vault/Audible"
BOOKS_DIR = ROOT_DIR / "books"
MANIFEST_FILE = ROOT_DIR / "manifest.json"
OBSIDIAN_VAULT = Path.home() / "Vault" / "MyObsidian" / "English" / "Audible Studies"

BOOK_MAP_CACHE = None

def load_book_map():
    global BOOK_MAP_CACHE
    if BOOK_MAP_CACHE is not None:
        return BOOK_MAP_CACHE
    book_map = {}
    if MANIFEST_FILE.exists():
        try:
            with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for b in data.get("books", []):
                    bid = b.get("id")
                    title = b.get("title", bid)
                    if bid:
                        book_map[bid.lower()] = {
                            "id": bid,
                            "title": title,
                            "author": b.get("author", ""),
                            "chaptersCount": b.get("chaptersCount", 0)
                        }
        except Exception:
            pass
    BOOK_MAP_CACHE = book_map
    return book_map

def resolve_book_id(query):
    if not query:
        return None
    q = query.strip().lower()
    bmap = load_book_map()
    if q in bmap:
        return bmap[q]["id"]
    for bid, meta in bmap.items():
        if q in bid or q in meta["title"].lower():
            return bid
    # Fallback to local directory match
    for d in BOOKS_DIR.iterdir():
        if d.is_dir() and (q == d.name.lower() or q in d.name.lower()):
            return d.name
    return None

def sniff_active_browser():
    """Sniffs frontmost tab in Safari, Chrome, Edge, Brave."""
    if sys.platform != "darwin":
        return None

    safari_script = """
    tell application "Safari"
        if (count of windows) > 0 then
            return (URL of current tab of front window) & ":::" & (name of current tab of front window)
        end if
    end tell
    """
    candidates = []
    try:
        res = subprocess.run(["osascript", "-e", safari_script], capture_output=True, text=True, timeout=1)
        if res.returncode == 0 and res.stdout.strip():
            parts = res.stdout.strip().split(":::")
            if len(parts) >= 2:
                candidates.append(("Safari", parts[0].strip(), parts[1].strip()))
    except Exception:
        pass

    for app in ["Brave Browser", "Microsoft Edge", "Google Chrome"]:
        cr_script = f"""
        tell application "{app}"
            if (count of windows) > 0 then
                return (URL of active tab of front window) & ":::" & (title of active tab of front window)
            end if
        end tell
        """
        try:
            res = subprocess.run(["osascript", "-e", cr_script], capture_output=True, text=True, timeout=1)
            if res.returncode == 0 and res.stdout.strip():
                parts = res.stdout.strip().split(":::")
                if len(parts) >= 2:
                    candidates.append((app, parts[0].strip(), parts[1].strip()))
        except Exception:
            pass

    for browser, url, title in candidates:
        m = re.search(r"/books/([a-zA-Z0-9_-]+)/?", url)
        if m:
            bid = m.group(1)
            ch_num = None

            # Chapter in URL
            ch_m = re.search(r"ch(?:apter)?[-_]?(\d+)", url, re.I)
            if ch_m:
                ch_num = int(ch_m.group(1))

            # Chapter in title e.g. [Ch 2] or Chapter 2
            if ch_num is None:
                title_ch = re.search(r"(?:Ch\.|Chapter|Ch)\s*(\d+)", title, re.I)
                if title_ch:
                    ch_num = int(title_ch.group(1))

            bmap = load_book_map()
            book_meta = bmap.get(bid.lower(), {"title": title, "author": ""})

            return {
                "book_id": bid,
                "book_title": book_meta.get("title", title),
                "chapter_num": ch_num if ch_num is not None else 1,
                "browser": browser,
                "url": url,
                "title": title
            }
    return None

def extract_chapter(book_id, chapter_num, bilingual=False):
    clean_id = re.sub(r'[^a-zA-Z0-9_-]', '', str(book_id))
    ch_path = BOOKS_DIR / clean_id / "chapters" / f"ch{chapter_num}.html"
    
    if not ch_path.exists():
        index_path = BOOKS_DIR / clean_id / "index.html"
        if not index_path.exists():
            return None
        ch_path = index_path

    try:
        raw_html = ch_path.read_text(encoding="utf-8")
    except Exception:
        return None

    title_match = re.search(r'class=["\'](?:chapter|book)-title["\'][^>]*>(.*?)</h1>', raw_html, re.DOTALL | re.IGNORECASE)
    if not title_match:
        title_match = re.search(r'class=["\']chapter-title["\'][^>]*>([^<]+)<', raw_html)
    if title_match:
        raw_t = re.sub(r'<[^>]+>', ' ', title_match.group(1))
        chapter_title = ' '.join(html.unescape(raw_t).split())
    else:
        chapter_title = f"Chapter {chapter_num}"

    attr_pattern = re.compile(r'([a-zA-Z0-9_-]+)=["\'](.*?)["\']', re.DOTALL)
    unit_splits = re.split(r'(?=<[a-zA-Z0-9]+\b[^>]*class=[\"\'][^\"\']*sentence-unit)', raw_html)

    sentences = []
    for block in unit_splits:
        tag_m = re.match(r'<([a-zA-Z0-9]+)\b([^>]*)>', block)
        if not tag_m:
            continue
        tag_name, attrs_str = tag_m.groups()
        attrs = dict(attr_pattern.findall(attrs_str))
        classes = attrs.get('class', '').split()
        if 'sentence-unit' not in classes:
            continue
        sid = attrs.get('id', '')
        trans = html.unescape(attrs.get('data-trans', ''))
        text = attrs.get('data-text', '')

        if not text:
            words = re.findall(r'<span\b[^>]*class=[\"\'][^\"\']*\bw\b[^\"\']*[\"\'][^>]*>([^<]*)</span>', block)
            if words:
                text = ' '.join(html.unescape(w) for w in words if w)
            else:
                s_match = re.search(r'<span\b[^>]*class=[\"\'][^\"\']*s-content[^\"\']*[\"\'][^>]*>(.*?)</span>', block, re.DOTALL)
                if s_match:
                    text = re.sub(r'<[^>]+>', '', s_match.group(1))
                else:
                    text = re.sub(r'<[^>]+>', '', block)
                text = html.unescape(text).strip()

        text = re.sub(r'\s+', ' ', text).strip()
        text = re.sub(r'\s+([,\.\?!;:’\'])', r'\1', text)
        text = re.sub(r'([‘\'])\s+', r'\1', text)

        if sid and text:
            sentences.append({
                "id": sid,
                "text": text,
                "trans": trans
            })

    if not sentences:
        # Fallback to direct data-text regex
        raw_texts = re.findall(r'data-text=["\']([^"\']+)["\']', raw_html)
        for idx, t in enumerate(raw_texts):
            clean_t = t.replace("&quot;", '"').replace("&amp;", "&")
            sentences.append({"id": f"s-{idx}", "text": clean_t, "trans": ""})

    bmap = load_book_map()
    book_title = bmap.get(clean_id.lower(), {}).get("title", clean_id.title().replace("-", " "))

    return {
        "book_id": clean_id,
        "book_title": book_title,
        "chapter_num": int(chapter_num),
        "chapter_title": chapter_title,
        "total_sentences": len(sentences),
        "sentences": sentences
    }

def format_chapter_text(ch_data, bilingual=False):
    sentences = ch_data.get("sentences", [])
    if bilingual:
        lines = []
        for s in sentences:
            line = f"[{s['id']}] {s['text']}"
            if s.get("trans"):
                line += f"\n    译文: {s['trans']}"
            lines.append(line)
        return "\n".join(lines)
    else:
        # High-density English prose format
        lines = [s["text"] for s in sentences]
        return "\n\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description="Audible Study Partner CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Command: sniff
    p_sniff = subparsers.add_parser("sniff", help="Sniff active reading browser tab")
    p_sniff.add_argument("--json", action="store_true", help="Output as JSON")

    # Command: get-chapter
    p_get = subparsers.add_parser("get-chapter", help="Get chapter text")
    p_get.add_argument("-b", "--book", help="Book ID or Title (e.g. beyond-feelings, protocols). Omit to auto-sniff.")
    p_get.add_argument("-c", "--chapter", type=int, default=None, help="Chapter number (default: auto-detected or 1)")
    p_get.add_argument("--bilingual", action="store_true", help="Include Chinese translation")
    p_get.add_argument("--json", action="store_true", help="Output structured JSON")

    # Command: export-anki
    p_anki = subparsers.add_parser("export-anki", help="Export clean chapter English text to file for anki-miner")
    p_anki.add_argument("-b", "--book", help="Book ID or Title")
    p_anki.add_argument("-c", "--chapter", type=int, default=1, help="Chapter number")

    # Command: save-note
    p_note = subparsers.add_parser("save-note", help="Save study note to Obsidian")
    p_note.add_argument("-b", "--book", required=True, help="Book ID or Title")
    p_note.add_argument("-c", "--chapter", type=int, default=1, help="Chapter number")
    p_note.add_argument("-t", "--title", required=True, help="Note title")
    p_note.add_argument("--content", help="Note markdown content (or read stdin)")

    args = parser.parse_args()

    if args.command == "sniff":
        info = sniff_active_browser()
        if args.json:
            print(json.dumps(info or {}, ensure_ascii=False, indent=2))
        else:
            if info:
                print(f"📖 Active Reading: {info['book_title']} (ID: {info['book_id']}) · Chapter {info['chapter_num']}")
                print(f"🌐 Browser: {info['browser']} ({info['url']})")
            else:
                print("No active audiobook reader tab detected in Safari / Chrome / Edge / Brave.")

    elif args.command == "get-chapter":
        book_id = None
        ch_num = args.chapter

        if args.book:
            book_id = resolve_book_id(args.book)
        else:
            sniffed = sniff_active_browser()
            if sniffed:
                book_id = sniffed["book_id"]
                if ch_num is None:
                    ch_num = sniffed["chapter_num"]

        if not book_id:
            # Default fallback
            book_id = "beyond-feelings"

        if ch_num is None:
            ch_num = 1

        ch_data = extract_chapter(book_id, ch_num, bilingual=args.bilingual)
        if not ch_data and ch_num == 1:
            ch_data = extract_chapter(book_id, 0, bilingual=args.bilingual)
            if ch_data:
                ch_num = 0

        if not ch_data:
            print(f"Error: Chapter {ch_num} for book '{book_id}' not found.", file=sys.stderr)
            sys.exit(1)

        if args.json:
            print(json.dumps(ch_data, ensure_ascii=False, indent=2))
        else:
            header = f"# {ch_data['book_title']} · {ch_data['chapter_title']}\n"
            header += f"<!-- Book ID: {ch_data['book_id']} | Total Sentences: {ch_data['total_sentences']} -->\n\n"
            body = format_chapter_text(ch_data, bilingual=args.bilingual)
            print(header + body)

    elif args.command == "export-anki":
        book_id = resolve_book_id(args.book) if args.book else None
        ch_num = args.chapter or 1
        if not book_id:
            sniffed = sniff_active_browser()
            book_id = sniffed["book_id"] if sniffed else "beyond-feelings"
            if sniffed and not args.chapter:
                ch_num = sniffed["chapter_num"]

        ch_data = extract_chapter(book_id, ch_num, bilingual=False)
        if not ch_data:
            print(f"Error: Chapter {ch_num} for book '{book_id}' not found.", file=sys.stderr)
            sys.exit(1)

        out_dir = Path("/tmp/audible_anki_exports")
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{book_id}_ch{ch_num}.txt"
        
        prose = format_chapter_text(ch_data, bilingual=False)
        out_file.write_text(prose, encoding="utf-8")
        
        print(json.dumps({
            "success": True,
            "book_id": book_id,
            "book_title": ch_data["book_title"],
            "chapter_num": ch_num,
            "chapter_title": ch_data["chapter_title"],
            "total_sentences": ch_data["total_sentences"],
            "file_path": str(out_file)
        }, ensure_ascii=False, indent=2))

    elif args.command == "save-note":
        book_id = resolve_book_id(args.book) or args.book
        bmap = load_book_map()
        book_title = bmap.get(book_id.lower(), {}).get("title", book_id.title().replace("-", " "))

        content = args.content
        if not content:
            content = sys.stdin.read()

        clean_folder = (OBSIDIAN_VAULT / book_title).resolve()
        clean_folder.mkdir(parents=True, exist_ok=True)

        safe_title = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fa5\s_.-]', '_', args.title).strip() or "Untitled"
        note_path = clean_folder / f"{safe_title}.md"

        frontmatter = f"""---
title: "{safe_title}"
book: "{book_title}"
book_id: "{book_id}"
chapter: {args.chapter}
created: "{Path('/bin/date').read_bytes() if False else ''}"
tags:
  - AudibleStudy
  - CriticalThinking
---

# {safe_title}

> **书籍**: {book_title} · Chapter {args.chapter}  
> **精读研讨笔记**

{content}
"""
        note_path.write_text(frontmatter, encoding="utf-8")
        print(f"Successfully saved note to: {note_path}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
