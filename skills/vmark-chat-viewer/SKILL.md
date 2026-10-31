---
name: vmark-chat-viewer
description: "Trigger when user says '打开聊天记录', '打开当前聊天记录', '打开聊天', '打开当前聊天', '看聊天记录', '查看聊天记录', '在vmark里打开', '在wemark里打开', 'vmark打开聊天', 'wemark打开聊天', '在vmark看聊天', '在vmark里看我们的聊天记录', '在Vim里打开当前聊天记录', '在vim里打开聊天记录', 'vmark:chat', 'wemark:chat', 'open-chat'. High-speed chat log manager that resolves the active conversation Markdown file under the chat repository (${OBSIDIAN_CHAT_DIR:-${VAULT_DIR:-$HOME/Documents/AI_Workspace}/CLI Chats}) by conversation ID or modification recency, hot-syncs live buffers via document.write, mounts into VMark via the official MCP server, and switches tab focus immediately within the existing window."
---

# VMark Chat Viewer: High-Speed Chat Record Opener

## Invocation Matrix

| Trigger Phrase / Command | Mode | Input Arguments | Deterministic Action |
| :--- | :--- | :--- | :--- |
| `打开聊天记录` / `打开当前聊天记录` | Active Conversation Focus | Current session ID | Resolves active chat log; hot-syncs buffer via MCP `document.write`; activates tab in VMark |
| `打开聊天` / `打开当前聊天` | Active Conversation Focus | Current session ID | Same as above; guarantees active tab visibility in VMark without popping new windows |
| `在vmark里打开` / `在wemark里打开` | Active Conversation Focus | `conv_id` (from conversation context) | Resolves chat file matching 8-character ID prefix; opens and activates tab in VMark |
| `在Vim里打开当前聊天记录` (ASR/Typo) | Typo Resilient Focus | Current session ID | Automatically maps voice typo "Vim" to VMark; opens/activates tab in VMark |
| `vmark:chat` / `wemark:chat` | Quick CLI Shortcut | None | Resolves the most recently modified `.md` chat log; activates tab |
| `open-chat --query <term>` | Keyword Targeted Focus | Non-empty search query string | Searches filename and content for matching chat log; activates tab; fails closed if no match |
| `open-chat --background` | Silent Background Mount | `--background` | Mounts tab into VMark session without switching active tab |

---

## Architecture & Execution Engine

```mermaid
flowchart TD
    Trigger["用户触发 ('打开聊天记录' / '打开当前聊天记录' / 'vmark:chat')"] --> Step1["1. 解析会话标识<br>提取当前会话 8 位 ID 前缀或最新修改记录"]
    Step1 --> Step2["2. 定位并核验文件<br>匹配 /CLI Chats/**/ 路径并校验沙箱边界"]
    Step2 --> Step3["3. 连接 VMark MCP Server<br>基于原生 stdio 管道直连 vmark-mcp-server"]
    Step3 --> Step4{"标签页已存在于会话中?"}
    Step4 -- "是" --> Step5["4a. 内存 Buffer 热同步<br>对比磁盘内容与内存 Buffer<br>调用 document.write 即时热刷新"]
    Step4 -- "否" --> Step6["4b. workspace.open 静默挂载<br>在当前主窗口内创建后台标签页"]
    Step5 & Step6 --> Step7["5. 激活标签页 (workspace.switch_tab)<br>确保目标标签页处于激活状态 (active: true)"]
    Step7 --> Step8["6. 输出物理验证链<br>返回文件路径、Tab ID、激活状态与延迟指标 (<0.500s)"]
```

---

## Operational Boundaries & Hard Invariants

1. **Path Determinism & Sandboxing Invariant (路径绝对对齐与沙箱防御)**:
   Chat log files reside strictly within the chat repository directory (`${OBSIDIAN_CHAT_DIR:-${VAULT_DIR:-$HOME/Documents/AI_Workspace}/CLI Chats}/YYYY/YYYY-MM/`) following the naming convention `YYYY-MM-DD - <title> --<short_id>.md`. All candidate file paths MUST be canonicalized via `realpath` and proven to be contained beneath the chat directory root via `os.path.commonpath`. Any symlink escaping outside the root is discarded. Any explicit path outside the root is rejected with `PermissionError`.
2. **Zero-Popup & Single-Window Invariant (零独立弹窗与单窗口契约)**:
   Execution MUST strictly operate within the existing VMark primary window (`main`). Calling macOS `open -a VMark` or AppleScript window activation is strictly prohibited. If `workspace.open` fails on an untracked subdirectory, the engine automatically scopes the path via an open tab parent directory or hardlink, guaranteeing zero new Tauri OS windows (`doc-0`).
3. **Live Buffer Hot-Sync Invariant (内存缓冲区热同步契约)**:
   When the target chat file is already opened in an active or background tab, the engine MUST NOT close and re-create the tab. It must read the live buffer via MCP `document.read` and immediately write updated disk content via MCP `document.write(tabId=..., content=..., expected_revision=...)`, preventing buffer desynchronization and eliminating screen flicker.
4. **Sub-Second Execution Invariant (亚秒级极速响应)**:
   Total execution latency from CLI launch to tab activation must not exceed 0.500 seconds. Direct stdio communication over JSON-RPC with `DEVNULL` stderr redirection prevents buffer deadlocks and rate-limit thrashing.
5. **Fail-Closed Explicit Targeting (显式查询闭环防错锁)**:
   When an explicit `--conv-id` or `--query` is provided, empty or whitespace strings are strictly rejected with `ValueError`. If no matching file exists for the explicit identifier, the resolver MUST exit with `FileNotFoundError`. Silent fallback to the newest file is strictly prohibited when explicit targeting parameters are supplied.

---

## Execution Command

### Option 1: Standalone High-Speed Python Script (Recommended, Latency $\le 0.400$s)

Execute via `run_command`:

```bash
SCRIPT_BIN="${HOME}/.gemini/config/skills/vmark-chat-viewer/scripts/open_vmark_chat.py"

# Open active conversation log using 8-character ID prefix
python3 "${SCRIPT_BIN}" --conv-id <short_conv_id>

# Open latest conversation log (automatic fallback when no arguments given)
python3 "${SCRIPT_BIN}"

# Search and open chat log by keyword
python3 "${SCRIPT_BIN}" --query "<keyword>"

# Output structured JSON for automated evidence verification
python3 "${SCRIPT_BIN}" --json
```

### Option 2: Host MCP Tool Execution Sequence

When executing via the host agent's registered `vmark` MCP server:
1. `call_mcp_tool(ServerName="vmark", ToolName="workspace", Arguments={"action": "open", "filePath": "<canonical_path>"})`
2. `call_mcp_tool(ServerName="vmark", ToolName="workspace", Arguments={"action": "switch_tab", "tabId": "<tab_id>"})`

---

## Acceptance Criteria

1. **Trigger Coverage**: Recognizes `打开聊天记录`, `打开当前聊天记录`, `打开聊天`, `在vmark里打开`, `在Vim里打开当前聊天记录` without manual prompting.
2. **Execution Latency**: Complete resolution and tab activation within $\le 0.500$ seconds.
3. **Buffer Integrity**: Live buffer in VMark matches disk content 100% via `document.write`.
4. **Window Invariant**: 0 independent popup windows created; 100% contained within the primary window tabs.
5. **Activation Enforcement**: VMark session state returns `active: true` for the target chat tab.
