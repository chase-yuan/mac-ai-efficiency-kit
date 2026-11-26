# Mac AI Efficiency Kit

> Minimalist, High-Entropy AI Workflow Engine & Autonomous Agent Protocol for macOS

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform: macOS](https://img.shields.io/badge/Platform-macOS-black.svg)]()
[![Spec: NLPM 100](https://img.shields.io/badge/Spec-NLPM_Compliant-emerald.svg)]()
[![Typography: Pangu](https://img.shields.io/badge/Typography-Pangu_Compliant-indigo.svg)]()

[English](README.md) | 简体中文

Mac AI Efficiency Kit 是一套专为 macOS 打造的原生 AI 技能与排版硬规范，全面适配 Antigravity、Codex 与 Claude Code。本套件彻底剔除 AI 交互中的谄媚废话与排版乱码，为你的 AI 助手注入六角色多 Agent 研发流水线、代码红队盘问、五人对抗性决策委员会、逻辑假设审计、英语长难句逐句拆解、视频字幕高保真精读、剪贴板无损接力以及严谨的 GFM/Mermaid 交付契约。

---

## 零摩擦 AI 自适应安装 (Zero-Friction AI Installation)

本套件采用 **AI-to-AI 机器对齐协议**。无论是在旧 Mac 还是刚买的新电脑上，无需手动配置环境变量，只需将本仓库地址交付给任意能够执行终端或文件操作的 AI 助手：

> [!TIP]
> **对你的 AI 助手（Antigravity / Codex / Claude Code）直接发送：**
> 
> ```text
> 请阅读并执行本仓库中的 SETUP.md，把其中的技能与排版规范全自动安装部署到我当前的 Mac 环境中。
> ```

AI 将自主探测本地环境路径（`~/.gemini/`、`~/.codex/`、`~/.claude/`）、自动绑定知识库目录（`~/Vault/MyObsidian` 或默认 `~/Documents/AI_Workspace`）并执行物理写入验证。

---

## 架构拓扑 (System Topology)

```mermaid
flowchart TD
    subgraph "软件工程与敏捷装配"
        ENG1["开发需求 / Bug 修复"] -->|"dev-team (六角色装配线)"| ENG2["Scout -> Planner -> Tester -> Coder -> Auditor -> Releaser"]
        ENG2 -->|"tdd-guardian (红绿灯与 ADR)"| ENG3["docs/adr 决策归档 & 原子提交"]
        ENG2 -->|"grill (代码红队盘问)"| ENG4["并发/状态/安全 缺陷修复清单"]
        ENG3 & ENG4 -->|"nlpm 质检门禁"| ENG5["工业级确定性代码资产"]
    end

    subgraph "高阶认知与对抗决策"
        COG1["长文论文 / 研报专著"] -->|"essay-decoder"| COG2["白话因果机制与边界条件"]
        COG2 -->|"enzo (打假与媒体批判)"| COG3["剥离情绪钩子与标题党伪因果"]
        COG3 -->|"logic-guide / research-guide"| COG4["严审隐藏假设与证据链"]
        COG4 -->|"decision-council (五人专家团)"| COG5["去迎合对抗性决策报告"]
        COG5 -->|"zack (10 维全景认知地图)"| COG6["中立系统心智模型"]
    end

    subgraph "语言研读与视听精进"
        LAN1["英文句子 / 推特短文"] -->|"english-sentence-analyzer"| LAN2["音标 IPA + 语法树 + CEFR B2+ 词汇"]
        LAN3["中文口语日常表达"] -->|"zh-en-chat-translator"| LAN4["地道美式英语 (自动吸入剪贴板)"]
        MED1["本地字幕 (.srt/.vtt/.txt)"] -->|"youtube-digest (Adler 分析阅读)"| MED2["高保真去水研读笔记"]
    end

    subgraph "macOS 原生交互与治理"
        MAC1["语音听写 / 粗放输入"] -->|"intent-architect (大管家)"| MAC2["同音错词自愈 & 三段式简报"]
        MAC3["长上下文会话"] -->|"context-distiller"| MAC4["300-600 Token 剪贴板秒级换窗口接力"]
        MAC5["Markdown 编辑器"] -->|"vmark-tab-cleaner & vmark-chat-viewer"| MAC6["标签平滑治理 & 会话热同步"]
    end

    style ENG1 fill:#ffffff,stroke:#3b82f6,stroke-width:1.5px
    style ENG2 fill:#ffffff,stroke:#3b82f6,stroke-width:1.5px
    style ENG5 fill:#ffffff,stroke:#10b981,stroke-width:1.5px
    style COG1 fill:#ffffff,stroke:#f59e0b,stroke-width:1.5px
    style COG5 fill:#ffffff,stroke:#f59e0b,stroke-width:1.5px
    style LAN2 fill:#ffffff,stroke:#10b981,stroke-width:1.5px
    style MED2 fill:#ffffff,stroke:#10b981,stroke-width:1.5px
    style MAC2 fill:#ffffff,stroke:#8b5cf6,stroke-width:1.5px
    style MAC4 fill:#ffffff,stroke:#8b5cf6,stroke-width:1.5px
    style MAC6 fill:#ffffff,stroke:#8b5cf6,stroke-width:1.5px
```

---

## 资产清单 (Asset Manifest - 19 项全量技能)

### 1. 软件工程与架构纪律 (Software Engineering & Architecture)

| 技能名称 | 核心职责与工程交付标准 | 触发前缀 / 快捷指令 |
| :--- | :--- | :--- |
| `dev-team` | **李笑来多 Agent 自主工程装配线**：Scout、Planner、Tester、Coder、Auditor、Releaser 六角色严格上下文隔离，执行红灯先于绿灯门禁、驳斥模式审计与单一发布人提交。 | `dev-team:`、`dev-team`、`开发团队`、`流水线开发` |
| `grill` | **代码库多维红队盘问引擎**：对目标工程执行并发死锁、状态边界漂移、输入注入隔离与单点失败模式对抗盘问，输出带真实行号与替换代码的缺陷清单。 | `grill:`、`grill`、`盘问代码`、`代码审计`、`代码红队` |
| `tdd-guardian` **(升级)** | **自动化 TDD、前置探查与安全门禁**：复刻李笑来 TDD + ADR 规范，并强制前置探查本机环境/端口与外部真实样本，交付前自动过 SSRF/CORS/并发/有界缓存门禁。 | `架构`、`arch:`、`tdd:`、`dev:`、`做个小工具`、`写个插件`、`写个脚本` |
| `nlpm` | **李笑来自然语言编程质检门禁**：对任何 Prompt、Skill 或 Agent 规范执行 100 分制静态代码质检，拦截模糊量词与无效修饰，守护 95+ 分数门禁。 | `nlpm:`、`/nlpm:score`、`提示词质检`、`优化Prompt` |

### 2. 高阶认知与对抗决策 (Cognitive & Decision Engine)

| 技能名称 | 核心职责与工程交付标准 | 触发前缀 / 快捷指令 |
| :--- | :--- | :--- |
| `decision-council` | **五人独立决策委员会**：由事实核查员、前提审查员、反向辩护员、战略分析员与现实适配员组成，对高风险决策与 AI 建议执行去迎合（Anti-sycophancy）对抗性压测。 | `council:`、`audit:`、`决策委员会` |
| `logic-guide` | **底层逻辑与假设质检官**：基于《超越感觉》（Beyond Feelings）方法论，冷酷审计推论中的隐藏假设、因果断裂、虚假对立与滑坡谬误。 | `logic:`、`逻辑审查`、`找漏洞`、`超越感觉` |
| `research-guide` | **学术论证严谨性顾问**：基于《研究是一门艺术》（The Craft of Research），系统性核验主张（Claims）、理由（Reasons）、证据（Evidence）与正当理由（Warrants）。 | `research:`、`研究顾问`、`证据核查` |
| `zack` | **AI 时代全景认知地图架构师**：无论输入语种，始终以地道英文构建 10 维心智认知地图（世界模型、决策模型、本质机理、最小心智模型与认知误区）。 | `zack:`、`map:`、`Zack，我想了解` |
| `enzo` | **媒体批判与观点打假官**：深度解构社交媒体与爆款文章，拆解标题党情绪钩子、炒作话术、伪因果与心理操纵，重构客观概率边界。 | `enzo:`、`打假`、`媒体批判`、`审判观点` |
| `essay-decoder` | **深度硬核长文白话拆解器**：将复杂的学术论文、经济学理论与技术专著剥离术语外壳，提炼底层第一性原理、因果机制与边界条件。 | `decode:`、`通俗解读`、`白话拆解`、`看不懂这篇文章` |

### 3. 语言研读与视听精进 (Language Acquisition & Multi-Modal Intelligence)

| 技能名称 | 核心职责与工程交付标准 | 触发前缀 / 快捷指令 |
| :--- | :--- | :--- |
| `english-sentence-analyzer` | **英语长难句逐句深度精读**：输出 GA/RP 国际音标、连读与重音标注、直译/意译双轨对照、主谓宾语法树解构与 CEFR B2+ 高阶词汇提炼，归档至笔记库。 | `sentence-analyze:`、`精读`、`分析句子`、前缀 `#`、`//` |
| `youtube-digest` | **视频字幕高保真结构化研读**：结合 Adler 分析阅读法与 Sweller 认知负荷比例，清洗本地 `.srt`/`.vtt`/`.txt` 字幕中的口水话，保留核心推导链与真实案例。 | `digest:`、`yt:`、`整理字幕`、`视频精读`、`分析字幕` |
| `zh-en-chat-translator` | **中英日常口语翻译器**：将中文口语即时意译为自然美式英语，提供 1 款推荐版 + 6–10 种语调变体与情境提示，推荐版自动吸入系统剪贴板。 | 前缀 `>`、`.`、`【中文】` |
| `mochi-speaking-coach` **(新)** | **二语习得口语复盘教练**：直连 Mochi.app 提取口语对话，执行 Swain/Schmidt 中介语差距分析与 Krashen `i+1` 升级，自动回写表达库并归档 Obsidian。 | `复盘Mochi`、`复盘口语`、`mochi-review`、`mochi-coach` |
| `audible-study-partner` **(新)** | **本地有声书苏格拉底伴读伙伴**：`< 15ms` 自动嗅探浏览器阅读器当前章节，引导深度费曼讨论并一键导出章节文本衔接 Anki 挖词。 | `讨论第<N>章`、`考考我`、`audible-study`、`audible-discuss` |

### 4. macOS 原生交互与会话治理 (macOS Native Productivity)

| 技能名称 | 核心职责与工程交付标准 | 触发前缀 / 快捷指令 |
| :--- | :--- | :--- |
| `intent-architect` | **意图架构大管家 (Lucky)**：针对 macOS 语音听写与拼音流输入的同音错别字进行底层自愈，合并碎片约束，输出极简 3 段式管家任务简报。 | `lucky`、`intent:`、`大管家` |
| `context-distiller` | **上下文无损蒸馏与接力胶囊**：将超长对话上下文浓缩提纯为 300–600 Token 的状态胶囊，通过 `pbcopy` 静默写入系统剪贴板，支持跨窗口秒级接力。 | `compress:`、`handoff:`、`换窗口`、`继续` |
| `vmark-tab-cleaner` | **Markdown 编辑器标签治理**：直连 VMark 官方 MCP 服务，自动存盘脏标签，平滑保留最近修改的 3–5 个窗口，秒级消除视觉噪音与内存泄露。 | `清理vmark`、`关掉多余窗口`、`vmark:clean` |
| `vmark-chat-viewer` **(新)** | **聊天记录极速挂载器**：快速检索当前会话或最近修改的 Markdown 聊天记录，通过 MCP 服务实时在 VMark 编辑器中聚焦并热同步。 | `打开聊天记录`、`打开当前聊天`、`vmark:chat` |

### 5. 全局规范与排版硬契约 (Global Rules & Aesthetic Invariants)

- **`rules/system_hard_invariants.md`**：强制 AI 严格恪守美学第零原则（AP0–AP4）、奥卡姆剃刀原则（Single-File Locality $\le 3$ 文件）、零谄媚高熵表达、严格 GFM 表格、Mermaid v11 语法保护及中英文盘古排版。
- **`rules/AGENTS.md`**：可直接复制至任何工程项目根目录的团队与 Agent 协作宪章。

---

## 终端备用安装 (CLI Installation Fallback)

如果你希望在本地终端直接安装或部署到全新设备，执行以下命令即可：

```bash
git clone https://github.com/chase-yuan/mac-ai-efficiency-kit.git
cd mac-ai-efficiency-kit

# 标准复制安装（自动探测当前 Vault 目录并建立基础结构）：
./install.sh

# 或使用软链接安装（适合开发者，后续执行 git pull 即可让所有技能实时更新）：
./install.sh --link
```

---

## 配套开源工具 (Companion Tools)

- **[ig-english-cc](https://github.com/chase-yuan/ig-english-cc)**：零后端纯浏览器扩展（Edge / Chrome），在网页刷 Instagram 时提供 YouTube 同款可划词纯英文字幕与一键导出 `.txt` 文稿（自带免费 Groq Key）。

---

## 软件许可 (License)

本项目采用 [MIT License](LICENSE) 开源协议。
