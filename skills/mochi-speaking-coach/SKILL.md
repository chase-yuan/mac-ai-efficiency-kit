---
name: mochi-speaking-coach
description: "Trigger when user says '复盘Mochi', '复盘刚才Mochi的对话', '复盘对话', '复盘口语', '复盘麻薯', '总结今天Mochi聊的', '看下我刚才在Mochi说的', 'mochi-review', 'mochi-coach', '把Mochi聊的做成卡片', or asks to review, diagnose, or create scenarios/cards from their Mochi macOS speaking sessions. SLA-grounded speaking coach that connects directly to Mochi.app via mochi-mcp (with library.json fallback), executes Swain/Schmidt Interlanguage Gap Analysis, generates Krashen i+1 and Lewis Lexical Chunk upgrades, writes target expressions directly back into Mochi's My Expressions for spaced repetition, archives notes to Obsidian, and bridges to anki-miner."
---

# Mochi Speaking Coach (麻薯口语二语习得复盘与刻意练习引擎)

## 1. Invocation Matrix (触发动作矩阵)

| 触发词 / 自然语言指令 | 运行模式 | 输入参数 | 确定性动作与合约边界 |
| :--- | :--- | :--- | :--- |
| `复盘Mochi` / `复盘刚才的对话` / `复盘口语` / `复盘麻薯` | **SLA Session Review** | 会话标题或默认自动嗅探当前/最近一次开口会话 | 调用 `scripts/mochi_coach.py extract` 提取用户在 Mochi 中的全部语音转写轮次与发音评测数据；执行二语习得（SLA）五维诊断；自动将提炼的 $3\sim 5$ 个 `i+1` 高频句型通过 MCP 写入 Mochi `My Expressions` 复习库；存档至 Obsidian 并静默挂载 VMark。 |
| `复盘 <对话名>` / `mochi-review --query <关键词>` | **Targeted Session Review** | 指定会话关键词（如 `Rachel`、`Alex`） | 精准匹配目标会话，执行逐句中介语对比（Interlanguage Gap Analysis）、预制语块提取与主动迁移微练习。 |
| `把刚才Mochi聊的做成Anki卡片` / `麻薯制卡` | **Mochi-to-Anki Bridge** | 默认当前复盘提炼的 `i+1` 核心句型 | 调用 `scripts/mochi_coach.py export-anki` 生成结构化语料至 `/tmp/mochi_anki_exports/`，无缝串接 `anki-miner` 生成带微软神经语音的 Cloze 填空卡。 |
| `在Mochi设置一个<场景>情景模拟` | **Scenario Architect** | 场景描述（如外贸谈判、展会接待、催款） | 通过 `mochi-mcp` 直接调用 `create_conversation_template` 与 `create_conversation`，配置专属人设、`Direct corrections` 模式、6 条一键启动短语及 5 句预置核心表达。 |

---

## 2. Architecture & SLA Execution Pipeline

```mermaid
flowchart TD
    Trigger["用户触发 ('复盘Mochi' / '复盘刚才的对话')"] --> Step1["1. 自动拉取对话与声学遥测<br>执行 scripts/mochi_coach.py extract<br>通过 mochi-mcp + library.json 提取原话与咬字得分"]
    Step1 --> Step2["2. 二语习得 (SLA) 三栏差距诊断<br>对比【真实意图】vs【中介语原话】vs【i+1 / 母语重铸】<br>区分概念组句卡壳 (Formulation) 与发音偏差 (Articulation)"]
    Step2 --> Step3["3. 预制语块提取 (Lexical Chunks)<br>提炼 3~5 个高频可替换句型槽位 (Slot-and-Filler Frames)"]
    Step3 --> Step4["4. MCP 间隔重复自动回写<br>执行 scripts/mochi_coach.py inject<br>将 i+1 金句直接塞入 Mochi 的 My Expressions (⇧⌘E)"]
    Step4 --> Step5["5. 主动摄取微迁移测试 (Active Uptake)<br>出 2 道换场景造句题 + 归档 Obsidian 并静默挂载 VMark"]
```

---

## 3. Concrete Input / Output Contracts (输入输出合约)

### Contract 1: `extract` (对话轮次与声学遥测提取)
* **Command**: `python3 ~/.gemini/config/skills/mochi-speaking-coach/scripts/mochi_coach.py extract`
* **Output Payload**:
```json
{
  "ok": true,
  "mcp_online": true,
  "active_window_conversation_id": "D4E6CF9E-4877-4AF0-8FFA-09D5748BDF9F",
  "reviewed_conversation_id": "6EC3B5FB-8FC2-4122-821C-187FC0011BB4",
  "reviewed_title": "Hello hello, I feel tired of the focusing ",
  "used_most_recent_spoken_fallback": true,
  "coaching_mode": "direct",
  "telemetry": {
    "user_turns": 2,
    "assistant_turns": 2,
    "total_user_words": 84,
    "avg_words_per_user_turn": 42.0,
    "saved_expressions_count": 1,
    "pronunciation_gaps": [
      {
        "expression": "Money was invented to reduce trade friction.",
        "target_word": "invented",
        "state": {"heardAs": "evented"}
      }
    ]
  },
  "messages": [],
  "expressions": []
}
```

### Contract 2: `inject` (`i+1` 金句自动回写 Mochi 表达库)
* **Command**:
```bash
python3 ~/.gemini/config/skills/mochi-speaking-coach/scripts/mochi_coach.py inject \
  --conversation-id "<UUID>" \
  --items-json '[{"text": "We require a 30% T/T deposit before mass production.", "meaning": "我们在量产前需要 30% 的电汇定金。"}]'
```
* **Output Payload**:
```json
{
  "ok": true,
  "conversation_id": "D4E6CF9E-4877-4AF0-8FFA-09D5748BDF9F",
  "saved_count": 1,
  "results": [
    {
      "text": "We require a 30% T/T deposit before mass production.",
      "meaning": "我们在量产前需要 30% 的电汇定金。",
      "expression_id": "...",
      "status": "saved"
    }
  ]
}
```

### Contract 3: `mount-vmark` (复盘报告自动挂载至 VMark 编辑器主窗口)
* **Command**:
```bash
python3 ~/.gemini/config/skills/mochi-speaking-coach/scripts/mochi_coach.py mount-vmark \
  --file "/path/to/review.md"
```
* **Output Payload**:
```json
{
  "ok": true,
  "tabId": "tab-xxxx-xxxx",
  "file": "/path/to/active_workspace/review.md"
}
```

---

## 4. Second Language Acquisition (SLA) Hard Invariants (二语习得语言学硬铁律)

1. **Swain & Schmidt's "Noticing the Gap" Invariant (中介语差距显影铁律)**:
   根据 Merrill Swain 的**可理解性输出假说（Comprehensible Output Hypothesis）**与 Richard Schmidt 的**注意假说（Noticing Hypothesis）**，成人二语习得仅在学习者清晰对比「自己当时想说的意思」、「实际说出口的中介语（Interlanguage）」与「目标语地道形式」之间的精确断层时发生。每次复盘必须包含一张 **逐句手术刀诊断表**：
   | 你想表达的真实意图 | 你当时的原话 (Interlanguage) | `i+1` 口语即用升级版 | 母语/资深外贸高分版 | 核心病根诊断 (中式直译 / 缺动词搭配 / 语法本能) |
   | :--- | :--- | :--- | :--- | :--- |

2. **Krashen's `i + 1` Oral Naturalness Invariant (可理解升级 · 严禁书面拽文铁律)**:
   根据 Stephen Krashen 的 $i+1$ 输入假说与口语工作记忆容量限制（Working Memory Capacity），改写用户的口语时，**严禁将日常口语改写成生僻华丽的书面长难句**。提供的 `i+1` 版本必须：
   - 保留用户原有的思维主干，仅升级最关键的 1~2 个动词短语或介词框架；
   - 单词难度控制在高频口语核心词（CEFR B1–B2 高频词组合出 C1 地道感），确保用户看一眼就能在 **15 秒内不看稿脱口而出**。

3. **Lewis's Prefabricated Lexical Chunks Invariant (预制语块优先于孤立语法铁律)**:
   根据 Michael Lewis 的**语块教学法（The Lexical Approach）**，母语者流利开口靠的不是现场拼凑“单词 + 语法规则”，而是整块调取大脑中的**预制语块（Prefabricated Chunks / Sentence Frames）**。每次复盘必须从本轮对话中提炼 **3~5 个带可变槽位的预制句型框架（Slot-and-Filler Frames）**，例如：
   - `Instead of [X], we can offer [Y] so that you can [Z].`
   - `The main reason [X] happened is that [Y], and we've already [Z].`

4. **Levelt's Dual-Layer Error Diagnosis Invariant (组句卡壳 vs. 声学咬字双层归因铁律)**:
   根据 Willem Levelt 的言语产生模型（Speech Production Model），结合 `mochi_coach.py extract` 返回的 `telemetry.pronunciation_gaps`（来自苹果本地 `SpeechTranscriber` 声学置信度）：
   - **概念与组句断层（Formulation Gap）**：指出用户哪里因为缺词块导致长句断裂、句式杂糅（Sentence tangling）或时态混乱；
   - **声学咬字断层（Articulation Gap）**：若 `pronunciation_gaps` 存在被误听的词（如 `invented` 被听成 `evented`、`words` 置信度低于 `0.43`），必须精准标出该词的**重音位置、元音饱满度或词尾辅音连读要领**。

5. **Lyster & Saito's Active Uptake & MCP Spaced-Repetition Loop (主动摄取与自动写回闭环铁律)**:
   根据 Lyster & Saito 的纠错反馈研究，仅有被动阅读改写（Recasts）留存率不足 20%，必须触发学习者的**主动修正（Uptake / Self-Repair）**：
   - **物理回写**：复盘时必须自动调用 `scripts/mochi_coach.py inject`，将本次提炼的 $3\sim 5$ 句最核心 `i+1` 表达直接注入 Mochi 当前对话的 `My Expressions` 库，利用 Mochi 内置间隔重复（`Review Due`）在次日触发盲背跟读；
   - **微迁移造句（Transfer Micro-Drills）**：在复盘报告末尾必须给出 **2 道具体的中文微迁移场景题**，要求用户套用今天刚提炼的预制语块当场开口或打字造句。
   - **笔记归档**：将完整复盘报告保存至 `~/Vault/MyObsidian/English/Mochi Speaking Reviews/YYYY-MM-DD - <Title>.md`，并通过 VMark MCP `workspace.open` 静默挂载后台标签页（严禁弹窗抢焦点）。

---

## 5. Acceptance Criteria (物理验收准则)

技能与配套脚本在满足以下全部确定性断言时视为验收通过：

```bash
# Assertion 1: Static NLPM hygiene check passes with 0 findings
~/.local/bin/nlpm-check --strict ~/.gemini/config/skills/mochi-speaking-coach

# Assertion 2: Dynamic evaluation suite passes 100% of test cases (MCP extract, fallback, deduplicated inject, Anki export)
python3 ~/.gemini/config/skills/mochi-speaking-coach/scripts/eval_mochi_coach.py
```
