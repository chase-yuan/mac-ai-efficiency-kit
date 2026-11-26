#!/usr/bin/env python3
"""
Mochi Speaking Coach · SLA Deliberate Practice & MCP Review Engine
Bridges Mochi.app (via mochi-mcp or library.json fallback) with SLA-grounded
interlanguage gap analysis, automatic My Expressions injection, Obsidian archiving,
and Anki-miner card generation.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

MOCHI_MCP_BIN = Path("/Applications/Mochi.app/Contents/MacOS/mochi-mcp")
MOCHI_LIB_JSON = Path.home() / "Library" / "Application Support" / "Mochi" / "library.json"
OBSIDIAN_REVIEW_DIR = Path.home() / "Vault" / "MyObsidian" / "English" / "Mochi Speaking Reviews"
ANKI_EXPORT_DIR = Path("/tmp/mochi_anki_exports")


class MochiMCPClient:
    """Lightweight JSON-RPC 2.0 stdio client for /Applications/Mochi.app/Contents/MacOS/mochi-mcp."""

    def __init__(self, binary: Path = MOCHI_MCP_BIN) -> None:
        self.binary = binary
        self.proc: subprocess.Popen[str] | None = None
        self._req_id = 0

    def __enter__(self) -> "MochiMCPClient":
        if not self.binary.exists():
            raise FileNotFoundError(f"mochi-mcp binary not found at {self.binary}")
        self.proc = subprocess.Popen(
            [str(self.binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        self.call_raw(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "mochi-speaking-coach", "version": "1.0.0"},
            },
        )
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.proc.stdin.flush()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.0)
            except Exception:
                self.proc.kill()

    def call_raw(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert self.proc is not None and self.proc.stdin is not None and self.proc.stdout is not None
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": self._req_id, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Empty response from mochi-mcp")
        return json.loads(line)

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self.call_raw("tools/call", {"name": name, "arguments": arguments or {}})
        content = resp.get("result", {}).get("content", [])
        if not content:
            raise RuntimeError(f"Malformed tool response from {name}: {resp}")
        return json.loads(content[0].get("text", "{}"))


def load_library_fallback() -> dict[str, Any]:
    if not MOCHI_LIB_JSON.exists():
        raise FileNotFoundError(f"Mochi library not found at {MOCHI_LIB_JSON}")
    return json.loads(MOCHI_LIB_JSON.read_text(encoding="utf-8"))


def compute_sla_telemetry(messages: list[dict[str, Any]], expressions: list[dict[str, Any]]) -> dict[str, Any]:
    user_msgs = [m for m in messages if m.get("role") == "user"]
    assistant_msgs = [m for m in messages if m.get("role") == "assistant"]

    word_counts = [len(re.findall(r"[A-Za-z']+", m.get("text", ""))) for m in user_msgs]
    total_user_words = sum(word_counts)
    avg_words_per_turn = round(total_user_words / len(word_counts), 1) if word_counts else 0.0

    # Collect acoustic pronunciation flags from saved expressions' attempts
    pronunciation_gaps: list[dict[str, Any]] = []
    for expr in expressions:
        for att in expr.get("attempts", []):
            chk = att.get("check")
            if not chk:
                continue
            for w in chk.get("words", []):
                state = w.get("state", {})
                if "heard" not in state:
                    pronunciation_gaps.append(
                        {
                            "expression": expr.get("english", ""),
                            "target_word": w.get("word", ""),
                            "state": state,
                        }
                    )

    return {
        "user_turns": len(user_msgs),
        "assistant_turns": len(assistant_msgs),
        "total_user_words": total_user_words,
        "avg_words_per_user_turn": avg_words_per_turn,
        "saved_expressions_count": len(expressions),
        "pronunciation_gaps": pronunciation_gaps,
    }


def extract_conversation(
    conversation_id: str | None = None,
    query: str | None = None,
    limit: int = 40,
    prefer_non_empty: bool = True,
) -> dict[str, Any]:
    """Extracts active or queried conversation turns + acoustic attempt checks."""
    lib = load_library_fallback()
    convs = [c for c in lib.get("conversations", []) if not c.get("archived") and not c.get("isDeleted")]

    active_id: str | None = conversation_id
    mcp_online = False
    mcp_session: dict[str, Any] = {}

    if active_id is None and query is None:
        try:
            with MochiMCPClient() as client:
                sess = client.call_tool("get_session")
                if sess.get("ok"):
                    mcp_online = True
                    mcp_session = sess
                    active_id = sess.get("conversation_id")
        except Exception:
            mcp_online = False

    selected_conv: dict[str, Any] | None = None
    if query:
        q_lower = query.strip().lower()
        for c in convs:
            if q_lower in c.get("title", "").lower() or q_lower in (c.get("characterName") or "").lower():
                selected_conv = c
                break
        if selected_conv is None:
            raise ValueError(f"No conversation matching query: {query}")
    elif active_id:
        for c in convs:
            if c.get("id", "").upper() == active_id.upper():
                selected_conv = c
                break

    # If the currently open conversation has 0 user messages and prefer_non_empty is True,
    # also attach the most recent conversation that has actual spoken turns so the user never gets an empty review.
    fallback_spoken_conv: dict[str, Any] | None = None
    if selected_conv is not None:
        user_turn_count = sum(1 for m in selected_conv.get("messages", []) if m.get("role") == "user")
        if user_turn_count == 0 and prefer_non_empty:
            for c in convs:
                if sum(1 for m in c.get("messages", []) if m.get("role") == "user") > 0:
                    fallback_spoken_conv = c
                    break
    elif convs:
        selected_conv = convs[0]

    if selected_conv is None:
        raise RuntimeError("No active conversations found in Mochi library.")

    target = fallback_spoken_conv if fallback_spoken_conv is not None else selected_conv
    target_id = target.get("id", "")
    msgs = target.get("messages", [])[-limit:]
    all_exprs = lib.get("expressions", [])
    exprs = [e for e in all_exprs if e.get("conversationID", "").upper() == target_id.upper()]
    telemetry = compute_sla_telemetry(msgs, exprs)
    coaching_mode = target.get("preferences", {}).get("coaching") or target.get("coaching", "natural")

    return {
        "ok": True,
        "mcp_online": mcp_online,
        "active_window_conversation_id": selected_conv.get("id"),
        "active_window_title": selected_conv.get("title"),
        "reviewed_conversation_id": target_id,
        "reviewed_title": target.get("title"),
        "used_most_recent_spoken_fallback": fallback_spoken_conv is not None,
        "coaching_mode": coaching_mode,
        "character_name": target.get("characterName") or "Mochi",
        "instructions": target.get("instructions", ""),
        "telemetry": telemetry,
        "messages": [
            {
                "id": m.get("id"),
                "role": m.get("role"),
                "text": m.get("text", ""),
                "audio": m.get("audio"),
                "date": m.get("date"),
            }
            for m in msgs
        ],
        "expressions": [
            {
                "id": e.get("id"),
                "english": e.get("english", ""),
                "meaning": e.get("meaning", ""),
                "attempts_count": len(e.get("attempts", [])),
            }
            for e in exprs
        ],
        "mcp_revision": mcp_session.get("revision"),
    }


def inject_expressions(conversation_id: str | None, items: list[dict[str, str]]) -> dict[str, Any]:
    """Saves i+1 expressions directly into Mochi's My Expressions via mochi-mcp."""
    if not items:
        raise ValueError("Items list cannot be empty.")

    saved_results: list[dict[str, Any]] = []
    with MochiMCPClient() as client:
        sess = client.call_tool("get_session")
        if not sess.get("ok"):
            raise RuntimeError(f"Failed to read Mochi session: {sess}")
        rev = sess["revision"]
        active_cid = sess.get("conversation_id")
        target_cid = conversation_id or active_cid

        # Switch conversation first if target_cid differs from currently open conversation
        if target_cid and active_cid and target_cid.upper() != active_cid.upper():
            sw = client.call_tool(
                "open_conversation",
                {"conversation_id": target_cid, "expected_revision": rev},
            )
            if sw.get("ok"):
                rev = sw["revision"]
            else:
                target_cid = active_cid

        # Fetch existing expressions to prevent duplicates
        existing_resp = client.call_tool(
            "search_expressions",
            {"conversation_id": target_cid, "query": "", "limit": 100},
        )
        existing_texts = {
            e.get("text", "").strip().lower()
            for e in existing_resp.get("expressions", [])
        }

        for item in items:
            text = item.get("text", "").strip()
            meaning = item.get("meaning", "").strip()
            if not text:
                continue
            if text.lower() in existing_texts:
                saved_results.append({"text": text, "status": "already_exists"})
                continue
            res = client.call_tool(
                "save_expression",
                {
                    "conversation_id": target_cid,
                    "expected_revision": rev,
                    "text": text,
                    "meaning": meaning,
                },
            )
            if not res.get("ok"):
                raise RuntimeError(f"save_expression failed for '{text}': {res}")
            rev = res["revision"]
            existing_texts.add(text.lower())
            saved_results.append(
                {
                    "text": text,
                    "meaning": meaning,
                    "expression_id": res.get("expression", {}).get("id"),
                    "status": "saved",
                }
            )

    return {
        "ok": True,
        "conversation_id": target_cid,
        "saved_count": sum(1 for r in saved_results if r["status"] == "saved"),
        "results": saved_results,
    }


def export_for_anki(title: str, expressions: list[dict[str, str]]) -> dict[str, Any]:
    """Exports upgraded i+1 expressions and context to /tmp/mochi_anki_exports/ for anki-miner."""
    ANKI_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5_-]+", "_", title).strip("_") or "mochi_session"
    date_str = dt.date.today().isoformat()
    out_path = ANKI_EXPORT_DIR / f"{date_str}_{slug}.md"

    lines = [f"# Mochi Speaking Review Export: {title} ({date_str})\n"]
    for idx, item in enumerate(expressions, start=1):
        text = item.get("text", "").strip()
        meaning = item.get("meaning", "").strip()
        gap = item.get("gap", "").strip()
        lines.append(f"{idx}. {text}")
        if meaning:
            lines.append(f"   - Meaning: {meaning}")
        if gap:
            lines.append(f"   - SLA Gap Note: {gap}")
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "ok": True,
        "file_path": str(out_path),
        "count": len(expressions),
    }


VMARK_MCP_BIN = Path("/Applications/VMark.app/Contents/MacOS/vmark-mcp-server")


def mount_to_vmark(file_path: str, background: bool = False) -> dict[str, Any]:
    """Mounts review markdown into VMark active workspace tab via official VMark MCP server."""
    real_file = Path(file_path).resolve()
    if not real_file.is_file():
        raise FileNotFoundError(f"Review file does not exist: {real_file}")

    if not VMARK_MCP_BIN.exists():
        subprocess.run(["open", "-a", "/Applications/VMark.app", str(real_file)], check=False)
        return {"ok": True, "method": "open_fallback", "file": str(real_file)}

    proc = subprocess.Popen(
        [str(VMARK_MCP_BIN)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )

    req_id = 0

    def send(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        nonlocal req_id
        req_id += 1
        payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            payload["params"] = params
        assert proc.stdin is not None
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()
        assert proc.stdout is not None
        line = proc.stdout.readline()
        if not line:
            return {}
        return json.loads(line)

    try:
        init_res = send(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "mochi-speaking-coach", "version": "1.0.0"},
            },
        )
        if not init_res or "result" not in init_res:
            raise RuntimeError(f"VMark MCP initialize failed: {init_res}")

        assert proc.stdin is not None
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n")
        proc.stdin.flush()
        time.sleep(0.2)

        # Step 1: Detect active workspace directory from VMark session state
        state_res = send("tools/call", {"name": "session", "arguments": {"action": "get_state"}})
        state_text = state_res.get("result", {}).get("content", [{}])[0].get("text", "{}")
        state = json.loads(state_text)

        active_ws_dir = None
        for w in state.get("windows", []):
            if w.get("label") == "main":
                for t in w.get("tabs", []):
                    fp = t.get("filePath")
                    if fp and os.path.exists(fp):
                        active_ws_dir = os.path.dirname(fp)
                        break
            if active_ws_dir:
                break

        # Step 2: If outside workspace, create a hardlink in active workspace
        file_to_open = str(real_file)
        if active_ws_dir and os.path.isdir(active_ws_dir):
            try:
                candidate = os.path.join(active_ws_dir, real_file.name)
                if os.path.exists(candidate) and os.path.realpath(candidate) != str(real_file):
                    os.unlink(candidate)
                if not os.path.exists(candidate):
                    os.link(str(real_file), candidate)
                if os.path.exists(candidate):
                    file_to_open = candidate
            except Exception:
                pass

        # Step 3: Open file in VMark
        open_res = send("tools/call", {"name": "workspace", "arguments": {"action": "open", "filePath": file_to_open}})
        open_text = open_res.get("result", {}).get("content", [{}])[0].get("text", "{}")
        open_data = json.loads(open_text)
        tab_id = open_data.get("tabId")

        # Step 4: Switch tab and focus unless background requested
        if tab_id and not background:
            send("tools/call", {"name": "workspace", "arguments": {"action": "switch_tab", "tabId": tab_id}})
            send("tools/call", {"name": "workspace", "arguments": {"action": "focus_window", "windowLabel": "main"}})

        return {"ok": True, "tabId": tab_id, "file": file_to_open}
    finally:
        proc.kill()


def main() -> int:
    parser = argparse.ArgumentParser(description="Mochi Speaking Coach CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Extract Mochi conversation turns and SLA telemetry")
    p_ext.add_argument("--conversation-id", help="Explicit conversation UUID")
    p_ext.add_argument("--query", help="Search conversation by title or character name")
    p_ext.add_argument("--limit", type=int, default=40, help="Max messages to extract")
    p_ext.add_argument("--strict-active", action="store_true", help="Do not fall back to recent spoken conversation")

    p_inj = sub.add_parser("inject", help="Inject i+1 expressions into Mochi My Expressions via MCP")
    p_inj.add_argument("--conversation-id", help="Target conversation UUID (defaults to active)")
    p_inj.add_argument("--items-json", required=True, help="JSON array of {text, meaning} objects")

    p_anki = sub.add_parser("export-anki", help="Export upgraded expressions for anki-miner")
    p_anki.add_argument("--title", default="Mochi_Speaking", help="Session title")
    p_anki.add_argument("--items-json", required=True, help="JSON array of {text, meaning, gap} objects")

    p_mount = sub.add_parser("mount-vmark", help="Mount review markdown file into VMark editor workspace tab")
    p_mount.add_argument("--file", required=True, help="Absolute path to markdown file")
    p_mount.add_argument("--background", action="store_true", help="Do not focus or switch to the tab")

    args = parser.parse_args()
    try:
        if args.cmd == "extract":
            data = extract_conversation(
                conversation_id=args.conversation_id,
                query=args.query,
                limit=args.limit,
                prefer_non_empty=not args.strict_active,
            )
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.cmd == "inject":
            items = json.loads(args.items_json)
            data = inject_expressions(args.conversation_id, items)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.cmd == "export-anki":
            items = json.loads(args.items_json)
            data = export_for_anki(args.title, items)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif args.cmd == "mount-vmark":
            data = mount_to_vmark(args.file, background=args.background)
            print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
