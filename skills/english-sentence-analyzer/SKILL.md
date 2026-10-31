---
name: english-sentence-analyzer
description: "Trigger when user provides English text, sentences, or short paragraphs for intensive linguistic deconstruction (e.g. '精读', '分析句子', '逐句精读', 'sentence-analyze:', '#', '//'). Performs sentence-by-sentence intensive reading, GA/RP phonetic IPA transcription, literal and idiomatic translations, syntax tree breakdown, and CEFR B2+ vocabulary extraction, saving compact study notes to Obsidian."
---

# English Sentence Analyzer

## Invocation Matrix

| Trigger | Mode | Input Arguments | Deterministic Action |
| :--- | :--- | :--- | :--- |
| `sentence-analyze:` / `精读` / `分析句子` / `#` / `//` | Sentence / Short Passage | English sentence or paragraph | Generate phonetic IPA, literal/idiomatic translation, syntax tree, and CEFR B2+ vocab table |

> [!IMPORTANT]
> **Strict Operational Boundary (严禁越界整本书制作)**:
> This skill is **strictly dedicated to single sentences, quotes, and short study passages**.
> For any whole-book processing, EPUB compilation, audio alignment, chunked reader generation, or Audible release, **NEVER use this skill**. Route 100% exclusively to the industrial pipeline (`interactive-audiobook-reader-pipeline`).

---

## Linguistic Breakdown Pipeline

For each analyzed English sentence, output the following structured components:
1. **Phonetic Guide**: IPA transcription with syllable stress and connected speech markers (GA/RP).
2. **Dual Translation**:
   - `Literal (直译)`: Maps syntactic structure to expose English grammatical logic.
   - `Idiomatic (意译)`: Natural Chinese rendering matching native conversational flow.
3. **Syntactic Deconstruction**: Highlights main clauses, subordinate clauses, participial modifiers, and grammatical pivots.
4. **Vocabulary & Collocation Table**:

| Word / Phrase | IPA | Part of Speech | Contextual Meaning | Core Collocation / Synonym |
| :--- | :--- | :--- | :--- | :--- |
| **{{TERM}}** | `/.../` | n./v./adj. | {{CONTEXTUAL_DEF}} | {{COLLOCATION}} |

---

## Invariants & Operational Boundaries

1. **Explicit Grammar Parsing**: Annotate exact clause roles and participial modifier targets.
2. **Phonetic Standards**: All IPA transcriptions must adhere to standard GA (General American) or RP notation.
3. **Artifact Persistence**: Save sentence analysis files to `${VAULT_DIR:-$HOME/Documents/AI_Workspace}/English/Sentence Analysis/`.
4. **Zero Pipeline Collision**: Reject any directory-level batch processing; prompt user to use `pipeline.py` instead.

---

## Runnable Input/Output Contract

### Input
```text
sentence-analyze: The subtle art of not giving a fuck is about confronting painful truths.
```

### Output Payload
```markdown
### 1. Phonetics & Stress
`/ðə ˈsʌtl ɑːrt əv nɑːt ˈɡɪvɪŋ ə fʌk ɪz əˈbaʊt kənˈfrʌntɪŋ ˈpeɪnfl truːðz/`

### 2. Dual Translation
- **Literal**: 这种不在乎的精妙艺术，是关于直面痛苦的真相。
- **Idiomatic**: 所谓的洒脱与不在乎，本质上是敢于直面那些令人痛苦的真相。

### 3. Syntax Breakdown
- `Subject`: The subtle art [of not giving a fuck] (Gerundial phrase modifying 'art')
- `Predicate`: is
- `Predicative`: about confronting painful truths

### 4. Vocabulary
| Term | IPA | POS | Meaning | Collocation |
| :--- | :--- | :--- | :--- | :--- |
| **subtle** | `/ˈsʌtl/` | adj. | 精妙的，微妙的 | subtle difference |
| **confront** | `/kənˈfrʌnt/` | v. | 正视，直面 | confront the reality |
```

---

## Acceptance Criteria

1. **Coverage**: Analyzes 100% of sentences in input snippet without skipping complex clauses.
2. **Vocabulary Extraction**: Extracts all CEFR B2+ terms into the structured table.
3. **Purity**: Zero interference with whole-book audiobook production pipeline.
