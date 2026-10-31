---
name: youtube-digest
description: "Autonomous YouTube video & subtitle distillation engine that transforms long, low-density video transcripts (or user-downloaded .srt, .vtt, .txt, .json subtitle files) into balanced, high-fidelity English reading notes without editorializing, opinion auditing, or lecturing. Trigger when user provides a local subtitle path or YouTube URL (e.g. 'digest:', 'yt:', '整理字幕', '油管整理', '视频精读', '分析字幕', '整理这个视频'). Employs Mortimer Adler's analytical reading, John Sweller's cognitive load ratio, and plain English principles to eliminate conversational fluff while preserving concrete case studies, causal mechanisms, and mental models in accessible, readable American English. Primary Golden Path: direct local subtitle file ingestion for 100% interception-proof reliability."
---

# YouTube Digest: Video & Subtitle Distillation Engine

Transform unstructured, low-density video transcripts and subtitles into clear, high-fidelity English reading notes.

**Primary Golden Path (推荐黄金链路)**: User downloads subtitles manually (avoiding YouTube anti-scraping IP blocks and rate limits 100%) and pastes the local file path (`.srt`, `.vtt`, `.txt`, `.json`) into the chat. The engine parses it instantly with zero network friction and zero GPU overhead.

Built on four proven industry frameworks:
- **Mortimer Adler & Charles Van Doren (*How to Read a Book*)**: Analytical comprehension before evaluation. Decouple understanding from judgment. Zero opinion auditing, debunking, or moralizing.
- **John Sweller (*Cognitive Load Theory*) & Chip/Dan Heath (*Made to Stick*)**: The Golden Ratio of density. 0% conversational fluff, 100% core propositions, grounded with 1–2 concrete real-world anchors per thesis to eliminate the "abstraction trap".
- **William Zinsser (*On Writing Well*) & Paul Graham**: Lucid, vigorous American English with active verbs and natural reading rhythm.
- **Li Xiaolai (李笑来) & NLPM Engineering**: Operational definitions, explicit causal mechanisms (`Condition -> Action -> Result`), and deterministic file contracts.

---

## 1. Invocation Matrix

| Trigger Command / Pattern | Execution Mode | Target Input Source | Deterministic Action |
| :--- | :--- | :--- | :--- |
| `digest: <Path or Text>` *(Primary)* | Local Subtitle Ingestion | Local `.srt / .vtt / .txt / .json` file path or raw text | Parse timestamps and dialogue instantly, derive clean title from filename, synthesize English digest, save to Obsidian, open file |
| `yt: <Path or URL>` | Subtitle or URL Digest | Subtitle file path or YouTube URL | If local file: ingest immediately. If URL: try lightweight API fetch; fail fast if blocked |
| `整理字幕 <Path>` / `分析字幕 <Path>` | Subtitle File Distillation | Local subtitle file path | Direct ingestion of user-provided subtitle file without network scraping |
| Any path ending in `.srt / .vtt / .txt / .json` + "整理" / "精读" | Contextual Auto-Trigger | Detected local file path | Automatically engage `youtube-digest` pipeline |
| `油管整理 <URL>` / `整理这个视频 <URL>` | Online URL Fallback | Target YouTube URL | Attempt lightweight online fetch; if captions blocked, prompt user to download file |

> [!IMPORTANT]
> **Disambiguation Boundaries**:
> - If user explicitly demands fallacy auditing, bias checks, or media deconstruction (`enzo:`, `打假`, `媒体批判`, `审判观点`), delegate to `enzo`.
> - If user explicitly requests Chinese lecture notes (`字幕整理`, `清洗字幕`), delegate to `youtube-transcript-editor`.
> - When user provides a local subtitle file or asks to distill video content into readable **English** without editorializing, ALWAYS invoke `youtube-digest`.

---

## 2. Ingestion & Resilient Execution Pipeline

```mermaid
flowchart TD
    A["User Input: Local Subtitle Path (.srt / .vtt / .txt / .json) or URL"] --> B{"Input Type"}
    B -- "Local Subtitle Path (Primary Golden Path)" --> C1["Direct Local Ingestion (fetch_youtube.py)<br>• Normalize quotes, escapes, and home directory '~'<br>• Parse SRT, VTT, JSON, or plain text<br>• Clean metadata tags and derive title from filename<br>• Zero network friction, 100% interception-proof"]
    B -- "YouTube URL (Secondary Convenience)" --> C2["Lightweight Online Fetch<br>• Try manual/auto English captions<br>• If blocked/missing: prompt user for local file (Zero GPU wasted)"]
    C1 --> D["Stage 2: Information Entropy Filtering<br>• Purge 100% of sponsors, channel subscriptions, and small talk<br>• Identify content archetype: Argumentative / Conversational / Procedural"]
    C2 -- "Captions Found" --> D
    D --> E["Stage 3: Golden-Ratio Analytical Synthesis<br>• Apply matching genre blueprint<br>• Apply Epistemic Attribution Fencing (neutrality without false claims)<br>• Anchor abstract principles to concrete real-world cases<br>• Enforce word count budget (1,200–3,500 words)"]
    E --> F["Stage 4: Dual Delivery & Verification<br>• Write to /YouTube Digests/<Title>.md<br>• Execute macOS 'open' command for instant popup<br>• Emit clickable Markdown link + physical evidence table"]
```

---

## 3. The Golden Ratio Density & Token Budget Standard

Avoid both catastrophic failure modes:

| Failure Mode | Symptoms | Root Cause | Skill Invariant Remediation |
| :--- | :--- | :--- | :--- |
| **The Fluff Swamp**<br>(Low Density) | Full of *"like", "you know", "in today's video", "don't forget to hit subscribe", sponsor plugs* | Verbatim or light transcription | **Hard Zero-Tolerance**: 100% deletion of greetings, sponsor segments, banter, and repetitive filler. |
| **The Abstraction Trap**<br>(Hyper-Density) | Dry bullet points: *"Optimize feedback loops. Focus on long-term value. Iterate rapidly."* | Excessive summarization stripping context | **Mandatory Concrete Anchors**: Retain the speaker's specific stories, experiments, numbers, analogies, and operational mechanisms. |

### Quantified Reading-Time & Word-Count Budgets

| Video Duration | Target Reader Time | Word Count Target | Structural Allocation |
| :--- | :---: | :---: | :--- |
| **Short** ($\le 15$ min) | 3 – 5 min | **800 – 1,300 words** | 1 Brief + 2–3 Thematic Sections + 1 Concrete Anchor each |
| **Medium** ($15 – 45$ min) | 6 – 9 min | **1,500 – 2,500 words** | Full Blueprint + 4–6 Thematic Sections + 1–2 Concrete Anchors each |
| **Deep / Long** ($> 45$ min) | 10 – 15 min | **2,800 – 4,000 words** | Comprehensive Arc + All Major Segments + Nuanced Deep Dives |

---

## 4. Genre-Adaptive Structural Blueprints

Dynamically classify the subtitle content into one of three structural archetypes:

### Archetype A: Argumentative & Conceptual (TED Talks, Video Essays, Keynotes)
*Use when: A speaker presents a coherent thesis and defends it.*
1. **Frontmatter & 60-Second Executive Brief**: Core question, central thesis, primary mental model.
2. **Structural Roadmap**: Visual/bulleted argument arc.
3. **Section-by-Section Deep Dive** (`[MM:SS]`):
   - **Core Proposition**: The explicit claim advanced.
   - **Causal Mechanism**: How/why it functions.
   - **Concrete Situational Anchors**: Specific real-world case studies, metrics, experiments.
   - **Key Verbatim Quotes**: Memorable aphorisms.
4. **Signature Terminology & Operational Definitions**: Coined terms with precise boundaries.
5. **Pragmatic Takeaways & Action Framework**: Concrete application rules (`Condition -> Action -> Result`).

### Archetype B: Multi-Topic Interview & Conversational (Podcasts, Panels, Q&As)
*Use when: Multiple speakers discuss diverse, non-linear topics (Lex Fridman, Joe Rogan, All-In).*
1. **Frontmatter & Participant Roster**: Context, guests, background friction.
2. **Macro Thematic Map**: Timeline breakdown of major discussion blocks.
3. **Topic-by-Topic Deconstruction** (`[MM:SS]`):
   - **Topic Overview & Tension**: What sparked the debate?
   - **Divergent Perspectives**: Speaker A's stance vs. Speaker B's counterpoint.
   - **Unfiltered War Stories & Concrete Anecdotes**: Personal histories, insider disclosures.
4. **Standout Epiphanies & Unresolved Questions**: Counter-intuitive insights and open frontiers.

### Archetype C: Procedural & Technical (Tutorials, Coding Walkthroughs, How-Tos)
*Use when: The video teaches a tool, workflow, or technical sequence.*
1. **Objective & Final Deliverable**: What is being built/configured?
2. **Prerequisites & Tool Stack**: Versions, libraries, dependencies.
3. **Step-by-Step Execution Blueprint** (`[MM:SS]`):
   - Sequential numbered phases with exact commands, parameters, and configuration paths.
4. **Critical Gotchas & Failure Modes**: Pitfalls, breaking points, and how to debug them.
5. **Verification Checklist**: Step-by-step verification commands to confirm success.

---

## 5. Epistemic Attribution Fencing (Attributed Neutrality)

To uphold Mortimer Adler's "comprehension before evaluation" without becoming an unwitting amplifier of pseudoscience or unverified speculation:
- **Strictly Prohibited (Naive Endorsement)**: Writing controversial assertions in authoritative, objective declarative voice (e.g. `Mechanism: Fasting for 72 hours cures autoimmune diseases by...`).
- **Mandatory Invariant (Attributed Fencing)**: Always frame claims with neutral epistemic attribution:
  - *"The speaker argues that..."*
  - *"According to the presenter's model..."*
  - *"The author asserts that X causes Y, citing a personal case study where..."*
- This faithfully captures the author's internal logic with 100% fidelity while preserving objective boundaries for the reader.

---

## 6. Operational Invariants

1. **Zero-Network-Dependency for Local Files**:
   - When a local file path is provided, bypass all internet calls. Parse the file offline instantly.
2. **Zero-GPU Resource Protection**:
   - Strictly prohibit running local Whisper or heavy GPU ASR jobs for YouTube video digests.
3. **Strict Neutrality with Attribution**:
   - Zero unsolicited preaching, fact-checking lectures, or moralizing.
   - Accurately represent the speaker's internal logic and perspective with 100% fidelity.
4. **Idiomatic English Exclusivity**:
   - Write all syntheses in modern, clear, accessible American English (`en-US`).
   - Use active voice, plain language, and concrete verbs (William Zinsser / Paul Graham standard).
5. **Physical File Delivery**:
   - Save the primary digest to:
     ```text
     ${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube Digests/<Sanitized_Title>.md
     ```
   - Automatically trigger macOS system open:
     ```bash
     open "${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube Digests/<Sanitized_Title>.md"
     ```
   - Always return a clickable GitHub-style Markdown link:
     `[<Sanitized_Title>.md](file://${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube%20Digests/<Sanitized_Title>.md)`

---

## 7. Runnable Input/Output Contract

### Input Example (User pastes local subtitle file)
```text
digest: ~/Downloads/Lex_Fridman_410_Sam_Altman.en.srt
```

### Execution Steps
1. Run:
   ```bash
   python3 ~/.gemini/config/skills/youtube-digest/scripts/fetch_youtube.py "~/Downloads/Lex_Fridman_410_Sam_Altman.en.srt" --json
   ```
2. Parse JSON output:
   - `title`: Extracted and cleaned (e.g. "Lex Fridman 410 Sam Altman")
   - `transcript`: Formatted with timestamp markers
   - `raw_file`: Backup location in `/YouTube Digests/Raw Transcripts/`
3. Detect content archetype (`Interview / Conversational`).
4. Apply matching blueprint with Epistemic Attribution Fencing and Word-Count budgeting in clean English.
5. Write Markdown file to `${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube Digests/<Sanitized_Title>.md`.
6. Execute `open "${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube Digests/<Sanitized_Title>.md"`.
7. Output concise completion card with clickable link and physical verification metrics.

### Output Card Payload
```markdown
### 🎬 YouTube Digest Complete

- **Source**: [Lex Fridman 410 Sam Altman](file://${HOME}/Downloads/Lex_Fridman_410_Sam_Altman.en.srt)
- **Archetype**: Multi-Topic Interview / Conversational
- **File**: [Lex Fridman 410 Sam Altman.md](file://${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube%20Digests/Lex%20Fridman%20410%20Sam%20Altman.md)
- **Raw Transcript**: [Lex Fridman 410 Sam Altman (Raw Transcript).txt](file://${VAULT_DIR:-$HOME/Documents/AI_Workspace}/YouTube%20Digests/Raw%20Transcripts/Lex%20Fridman%20410%20Sam%20Altman%20(Raw%20Transcript).txt)
- **Density Profile**: 2,450 words | 100% Fluff Purged | 6 Major Debates | 4 Concrete Anecdotes Retained

*(Document has been opened automatically)*
```

---

## 8. Acceptance Criteria

1. **Local File Ingestion**: 100% offline success when user provides downloaded `.srt`, `.vtt`, `.json`, or `.txt` file, with automatic path normalization (quotes, escapes, tilde).
2. **Title Sanitization**: 100% automatic extraction of clean titles from noisy filenames (stripping resolution tags, secondary language extensions).
3. **Zero Network / GPU Friction**: Zero internet requests and 0% GPU utilization during local subtitle processing.
4. **Archetype Precision**: 100% alignment between content structure (Argumentative vs. Interview vs. Tutorial) and chosen structural blueprint.
5. **Information Density**: 100% removal of filler words, sponsor mentions, and engagement begging while adhering to quantified word-count budgets.
6. **Epistemic Integrity**: Zero authorial bias inserted, with all speculative claims fenced under neutral attribution (`The speaker contends...`).
7. **Physical Grounding**: Digest `.md` file verified on disk (`file:///...`) with non-zero byte size and triggered via `open`.
