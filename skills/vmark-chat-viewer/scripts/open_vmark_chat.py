#!/usr/bin/env python3
"""
VMark Chat Viewer (vmark-chat-viewer)
High-speed chat log resolver and VMark tab activator via official MCP server.
"""

import argparse
import glob
import json
import os
import re
import select
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional

VMARK_MCP_BIN = os.environ.get(
    "VMARK_MCP_BIN",
    "/Applications/VMark.app/Contents/MacOS/vmark-mcp-server",
)
def resolve_default_chat_dir() -> str:
    if os.environ.get("OBSIDIAN_CHAT_DIR"):
        return os.path.expanduser(os.environ["OBSIDIAN_CHAT_DIR"])
    vault = os.environ.get("VAULT_DIR")
    if vault:
        return os.path.join(os.path.expanduser(vault), "CLI Chats")
    home = os.path.expanduser("~")
    for candidate in [
        os.path.join(home, "Vault", "MyObsidian", "CLI Chats"),
        os.path.join(home, "Documents", "Obsidian", "CLI Chats"),
        os.path.join(home, "Vault", "CLI Chats"),
        os.path.join(home, "Documents", "AI_Workspace", "CLI Chats"),
    ]:
        if os.path.isdir(candidate):
            return candidate
    return os.path.join(home, "Documents", "AI_Workspace", "CLI Chats")


DEFAULT_CHAT_DIR = resolve_default_chat_dir()
TRUSTED_SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"


class VMarkMCPClient:
    def __init__(self, binary_path: str = VMARK_MCP_BIN, timeout: float = 10.0):
        self.binary_path = binary_path
        self.timeout = timeout
        self.proc: Optional[subprocess.Popen] = None
        self.req_id = 0

    def start(self):
        if not os.path.exists(self.binary_path):
            raise FileNotFoundError(f"VMark MCP server binary not found at: {self.binary_path}")

        # Construct hardened minimal environment with fixed trusted PATH
        env = {
            "PATH": TRUSTED_SYSTEM_PATH,
            "HOME": os.environ.get("HOME", os.path.expanduser("~")),
            "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
        }
        if "VMARK_MCP_TOKEN" in os.environ:
            env["VMARK_MCP_TOKEN"] = os.environ["VMARK_MCP_TOKEN"]

        try:
            self.proc = subprocess.Popen(
                [self.binary_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
                env=env,
            )
            init_res = self._send(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "vmark-chat-viewer", "version": "1.0.0"},
                },
            )
            if not init_res or "result" not in init_res or init_res.get("error"):
                raise RuntimeError(f"MCP initialize failed: {init_res}")

            self._notify("notifications/initialized", {})
            time.sleep(0.2)
            return init_res
        except Exception:
            self.close()
            raise

    def _read_line_with_timeout(self, remaining_timeout: float) -> Optional[str]:
        if not self.proc or not self.proc.stdout or remaining_timeout <= 0:
            return None
        rlist, _, _ = select.select([self.proc.stdout], [], [], remaining_timeout)
        if not rlist:
            raise TimeoutError(f"VMark MCP read timed out after {remaining_timeout}s")
        return self.proc.stdout.readline()

    def _send(self, method: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        if not self.proc or not self.proc.stdin:
            raise RuntimeError("VMark MCP process is not running")
        self.req_id += 1
        current_id = self.req_id
        payload = {
            "jsonrpc": "2.0",
            "id": current_id,
            "method": method,
        }
        if params is not None:
            payload["params"] = params
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()

        deadline = time.time() + self.timeout
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise TimeoutError(f"VMark MCP request {current_id} timed out waiting for response")
            line = self._read_line_with_timeout(remaining)
            if not line:
                break
            try:
                data = json.loads(line)
            except Exception:
                continue
            if data.get("id") == current_id:
                return data
        return None

    def _notify(self, method: str, params: Optional[Dict[str, Any]] = None):
        if not self.proc or not self.proc.stdin:
            return
        payload = {
            "jsonrpc": "2.0",
            "method": method,
        }
        if params is not None:
            payload["params"] = params
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        res = self._send("tools/call", {
            "name": tool_name,
            "arguments": arguments,
        })
        if not res:
            return {"error": "No response or timeout from MCP server"}
        if "error" in res:
            return {"error": res["error"]}
        result = res.get("result", {})
        if result.get("isError"):
            err_msg = ""
            for item in result.get("content", []):
                if item.get("type") == "text":
                    err_msg += item.get("text", "")
            return {"error": err_msg or "Tool execution error"}

        if "structuredContent" in result:
            return result["structuredContent"]
        content = result.get("content", [])
        if content and content[0].get("type") == "text":
            try:
                return json.loads(content[0]["text"])
            except Exception:
                return {"text": content[0]["text"]}
        return result

    def get_state(self) -> Dict[str, Any]:
        return self.call_tool("session", {"action": "get_state"})

    def open_file(self, file_path: str) -> Dict[str, Any]:
        return self.call_tool("workspace", {"action": "open", "filePath": file_path})

    def switch_tab(self, tab_id: str) -> Dict[str, Any]:
        return self.call_tool("workspace", {"action": "switch_tab", "tabId": tab_id})

    def close(self):
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.0)
            except Exception:
                try:
                    self.proc.kill()
                    self.proc.wait(timeout=1.0)
                except Exception:
                    pass
            self.proc = None


def _is_contained(candidate_path: str, real_root_dir: str) -> bool:
    """Validate that the canonicalized path resides strictly within the root directory."""
    try:
        real_cand = os.path.realpath(candidate_path)
        return os.path.commonpath([real_cand, real_root_dir]) == real_root_dir
    except Exception:
        return False


def resolve_chat_file(
    chat_dir: str = DEFAULT_CHAT_DIR,
    conv_id: Optional[str] = None,
    file_path: Optional[str] = None,
    query: Optional[str] = None,
) -> str:
    """Resolve and validate the absolute path of the target chat log file within root boundaries."""
    real_chat_dir = os.path.realpath(os.path.abspath(chat_dir))
    if not os.path.isdir(real_chat_dir):
        raise FileNotFoundError(f"Chat base directory does not exist: {real_chat_dir}")

    # Enforce security containment for explicit file path
    if file_path is not None:
        real_file = os.path.realpath(os.path.abspath(file_path))
        if not _is_contained(real_file, real_chat_dir):
            raise PermissionError(f"Target file escapes chat directory root: {real_file}")
        if not os.path.isfile(real_file):
            raise FileNotFoundError(f"Specified chat file does not exist: {real_file}")
        return real_file

    # Enumerate and filter all glob candidates ensuring zero symlink escapes
    raw_files = glob.glob(os.path.join(real_chat_dir, "**", "*.md"), recursive=True)
    all_files = [f for f in raw_files if _is_contained(f, real_chat_dir)]
    if not all_files:
        raise FileNotFoundError(f"No valid markdown chat logs found in: {real_chat_dir}")

    # Explicit conversation ID matching: fail closed on no match or empty input
    if conv_id is not None:
        clean_id = conv_id.strip()
        if not clean_id:
            raise ValueError("Explicit conversation ID cannot be empty or whitespace")
        match = re.search(r"([0-9a-fA-F]{8})", clean_id)
        if not match:
            raise ValueError(f"Invalid conversation ID format: {clean_id}")
        short_id = match.group(1).lower()
        matched = [
            f for f in all_files
            if f"--{short_id}" in os.path.basename(f).lower()
        ]
        if not matched:
            raise FileNotFoundError(f"No chat log found matching conversation ID prefix: {short_id}")
        matched.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        return os.path.realpath(matched[0])

    # Explicit query matching: fail closed on no match or empty input
    if query is not None:
        q_clean = query.strip()
        if not q_clean:
            raise ValueError("Explicit query string cannot be empty or whitespace")
        q_lower = q_clean.lower()
        title_matches = [
            f for f in all_files
            if q_lower in os.path.basename(f).lower()
        ]
        if title_matches:
            title_matches.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            return os.path.realpath(title_matches[0])

        content_matches = []
        for f in sorted(all_files, key=lambda p: os.path.getmtime(p), reverse=True)[:50]:
            try:
                with open(f, "r", encoding="utf-8", errors="ignore") as fp:
                    if q_lower in fp.read().lower():
                        content_matches.append(f)
            except Exception:
                pass
        if not content_matches:
            raise FileNotFoundError(f"No chat log found matching query keyword: {query}")
        return os.path.realpath(content_matches[0])

    # Default fallback: most recently modified contained chat log
    all_files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return os.path.realpath(all_files[0])


def open_chat_in_vmark(
    target_file: str,
    background: bool = False,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """Open target file in VMark and activate tab with strict error checking."""
    start_time = time.time()
    client = VMarkMCPClient(timeout=timeout)
    try:
        client.start()

        # Step 1: Query session state and validate
        state = client.get_state()
        if "error" in state:
            raise RuntimeError(f"VMark get_state failed: {state['error']}")

        existing_tab_id = None
        for window in state.get("windows", []):
            for tab in window.get("tabs", []):
                tab_path = tab.get("filePath")
                if tab_path and os.path.realpath(tab_path) == target_file:
                    existing_tab_id = tab.get("id")
                    break
            if existing_tab_id:
                break

        tab_id = existing_tab_id
        is_newly_opened = False

        # If tab is already open, sync live buffer with latest disk content immediately
        if tab_id:
            try:
                doc_res = client.call_tool("document", {"action": "read", "tabId": tab_id})
                buf_content = doc_res.get("content", "")
                revision = doc_res.get("revision")
                with open(target_file, "r", encoding="utf-8", errors="ignore") as f:
                    disk_content = f.read()
                if buf_content != disk_content and revision:
                    client.call_tool("document", {
                        "action": "write",
                        "tabId": tab_id,
                        "content": disk_content,
                        "expected_revision": revision,
                    })
            except Exception:
                pass

        # Step 2: Open if not already open
        if not tab_id:
            open_res = client.open_file(target_file)
            if "error" in open_res:
                # If target_file is outside active workspace, resolve active workspace dir from main window tabs
                active_ws_dir = None
                for window in state.get("windows", []):
                    if window.get("label") == "main" or window.get("focused"):
                        for t in window.get("tabs", []):
                            fp = t.get("filePath")
                            if fp and os.path.exists(fp):
                                active_ws_dir = os.path.dirname(fp)
                                break
                    if active_ws_dir:
                        break

                if active_ws_dir and os.path.isdir(active_ws_dir):
                    candidate_target = os.path.join(active_ws_dir, os.path.basename(target_file))
                    if not os.path.exists(candidate_target):
                        try:
                            os.link(target_file, candidate_target)
                        except Exception:
                            pass
                    if os.path.exists(candidate_target):
                        target_file = candidate_target
                        open_res = client.open_file(target_file)

            if "error" in open_res:
                raise RuntimeError(f"VMark workspace open failed: {open_res['error']}")
            tab_id = open_res.get("tabId")
            is_newly_opened = True

        if not tab_id:
            raise RuntimeError(f"Unable to obtain tab ID for file: {target_file}")

        # Step 3: Switch tab unless background requested
        switched = False
        if not background:
            switch_res = client.switch_tab(tab_id)
            if "error" in switch_res:
                raise RuntimeError(f"Failed to switch tab in VMark: {switch_res['error']}")
            switched = switch_res.get("activated", False)
            if not switched:
                raise RuntimeError(f"VMark switch_tab failed to activate target tab: {tab_id}")

        elapsed = round(time.time() - start_time, 3)
        return {
            "status": "PASS",
            "file_path": target_file,
            "tab_id": tab_id,
            "is_newly_opened": is_newly_opened,
            "switched": switched,
            "elapsed_seconds": elapsed,
        }
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description="Open chat log in VMark")
    parser.add_argument("--conv-id", type=str, help="Conversation ID (e.g. 827d11ca)")
    parser.add_argument("--file", type=str, help="Explicit file path to open (must reside in chat dir)")
    parser.add_argument("--query", type=str, help="Keyword to search in chat titles or content")
    parser.add_argument("--background", action="store_true", help="Mount tab in background without switching")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    args = parser.parse_args()

    try:
        target_file = resolve_chat_file(
            conv_id=args.conv_id,
            file_path=args.file,
            query=args.query,
        )
        result = open_chat_in_vmark(
            target_file=target_file,
            background=args.background,
        )
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"VERDICT: {result['status']}")
            print(f"FILE: {result['file_path']}")
            print(f"TAB_ID: {result['tab_id']}")
            print(f"ACTIVE: {result['switched']}")
            print(f"LATENCY: {result['elapsed_seconds']}s")
    except Exception as e:
        if args.json:
            print(json.dumps({"status": "FAIL", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
