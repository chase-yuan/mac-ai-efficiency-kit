---
name: dev-team
description: "Multi-agent autonomous engineering assembly line based on Li Xiaolai's dev-team architecture. Trigger when user says 'dev-team:', 'dev-team', '开发团队', '装配线开发', '流水线开发', 'agent-team', 'dev_team', or asks to develop complex features with strict role isolation (Scout, Planner, Tester, Coder, Auditor, Releaser). Enforces clean context boundaries, TDD red-to-green gates, refute-mode audits, and physical verification."
---

# Dev-Team: Autonomous Multi-Agent Engineering Assembly Line

Orchestrate complex software engineering tasks across strictly isolated subagent roles. Prevent context contamination, enforce TDD red-green gates, and execute independent refute-mode audits before code release.

---

## 1. Operational Invariants & Boundary Rules

1. **Context Isolation Invariant**: Each role operates strictly within its own subagent context. The Auditor inspects only the Task Plan and the Git Diff; the Auditor must never receive the Coder's internal reasoning or conversational scratchpad.
2. **Test Immutability Invariant**: Baseline test assertions and existing test files are read-only and immutable. The Coder is prohibited from deleting, commenting out, or weakening test assertions to force a green exit code. All test changes during bugfixes must be additive regression cases.
3. **Red-Before-Green Gate**: The Tester must execute newly written test cases and physically confirm a failing exit code (Exit Code != 0) before the Coder is permitted to write implementation code.
4. **Bounded Remediation Circuit**: If the Auditor returns a `REJECT` or `CONDITIONAL` verdict, the Coder is allowed at most 2 remediation attempts. If the third audit attempt fails, halt the pipeline and emit a blocking diagnostic log to the user.
5. **Single Release Authority**: Only the Releaser role is authorized to perform `git commit`, `git tag`, or branch merges. All prior roles operate in scratch or working-tree isolation.

---

## 2. 6-Role Specialization & Model Allocation Matrix

| Role Name | Primary Responsibility | Tool Permissions | AGY Model Allocation |
| :--- | :--- | :--- | :--- |
| **`_scout` (侦察兵)** | Scan repository, map file footprint, trace entry points and dependencies | Read-only, Shell (`ls`, `find`, `grep`) | `Model: flash` (Fast, low-cost) |
| **`_planner` (架构规划师)** | Translate task into checkable acceptance criteria and atomic steps | Read-only, Document analysis | `Model: pro` (High-reasoning) |
| **`_tester` (TDD 测试员)** | Write test cases from Plan before code exists; confirm red-light failure | Edit test files, Shell (Test runners) | `Model: pro` (High-reasoning) |
| **`_coder` (极简程序员)** | Implement minimal passing code under Occam's razor; achieve green-light exit code | Edit implementation files, Shell | `Model: inherit` |
| **`_auditor` (独立红队审计)** | Execute refute-mode review of Diff against Plan; check boundary failure cases | Read-only, Shell (Inspectors) | `Model: pro` (Isolated context) |
| **`_releaser` (发版门禁员)** | Verify physical evidence table, commit atomic changes, clean working tree | Edit, Shell (`git commit`) | `Model: flash` (Low-cost gate) |

---

## 3. Deterministic Pipeline Execution Sequence

```mermaid
flowchart TD
    Task["用户输入任务目标"] --> Pre["0. 初始化隔离工作区<br>.dev-team/YYYYMMDD-HHMM-slug/"]
    Pre --> S1["1. 调度 _scout: 侦察受影响的代码与依赖地图"]
    S1 --> S2["2. 调度 _planner: 制定可验证验收标准 (plan.md)"]
    S2 --> S3["3. 调度 _tester: 编写测试用例并运行，确认红灯报错"]
    S3 --> S4["4. 调度 _coder: 编写最小实现代码，运行测试直到全绿"]
    S4 --> S5["5. 调度 _auditor: 独立上下文对抗审查 (Diff vs Plan)"]
    S5 -- "发现缺陷 (≤ 2 次重试)" --> S4
    S5 -- "VERDICT: PASS" --> S6["6. 调度 _releaser: 执行 Git 原子提交与物理归档"]
    S6 --> Done["输出 6 列物理交付验收证据表"]
```

### Step 0: Preconditions & Handoff Setup
* Record starting commit: `git rev-parse HEAD`.
* Verify clean working tree via `git status --porcelain`.
* Create isolated handoff directory: `.dev-team/<YYYYMMDD-HHMM>-<slug>/`.
* Ensure `.dev-team/.gitignore` contains `*` to prevent artifact leakage into git tracking.

### Step 1: Scout Survey
* Invoke `_scout` with target repository path and task description.
* Output saved to `.dev-team/<slug>/brief.md`.

### Step 2: Planning & Acceptance Criteria
* Invoke `_planner` with `brief.md` and task constraints.
* Every acceptance criterion must specify a runnable test name or CLI verification command.
* Output saved to `.dev-team/<slug>/plan.md`.

### Step 3: TDD Red Gate
* Invoke `_tester` to write test cases based on `plan.md`.
* Execute test suite. Physical pass condition: Process exits with non-zero exit code (red light proven).
* Output saved to `.dev-team/<slug>/tests.md`.

### Step 4: Minimal Implementation
* Invoke `_coder` with `plan.md` and failing test paths.
* Implement code under Single-File Locality ($\le 3$ files).
* Execute test suite. Physical pass condition: Process exits with exit code 0 (green light proven).

### Step 5: Independent Red-Team Audit
* Invoke `_auditor` in an **isolated subagent context**.
* Provide ONLY: (1) `plan.md`, (2) `git diff origin/main..HEAD`.
* Forbidden input: Coder's conversation transcript or scratchpad.
* Evaluation criteria: Logic soundness, concurrency hazards, boundary leaks, test immutability verification.
* Output saved to `.dev-team/<slug>/audit.md`.

### Step 6: Atomic Release & Gate Verification
* Verify all 5 phase artifacts exist on disk.
* Commit code via `git commit -m "<type>(<scope>): <summary>"`.
* Present structured verification table to user.

---

## 4. Standard Handoff Artifact Structure

```text
.dev-team/<YYYYMMDD-HHMM>-<task-slug>/
  brief.md        # Codebase topology and constraints (_scout)
  plan.md         # Checkable criteria and execution steps (_planner)
  tests.md        # Red-light failure receipt (_tester)
  code.md         # Implementation diff and green-light logs (_coder)
  audit.md        # Independent refute report with PASS verdict (_auditor)
```

---

## 5. Testable Acceptance Criteria

| Check Item | Validation Check | Expected Pass Condition |
| :--- | :--- | :--- |
| **Pipeline Artifacts** | `test -s .dev-team/<slug>/audit.md` | All 5 stage files exist and size > 0 bytes |
| **Test Immutability Gate** | `git diff --numstat origin/main -- tests/` | Zero line deletions on existing baseline tests |
| **Audit Verification** | `grep -E "^VERDICT:\s*PASS" .dev-team/<slug>/audit.md` | Match count == 1 |
| **Working Tree Cleanliness** | `git status --porcelain` | Zero uncommitted changes post-release |
