#!/usr/bin/env python3
"""
Dynamic Runtime Evaluation Suite for mochi-speaking-coach (Rule 8 Pass@100% Gate).
Tests:
1. Static NLPM hygiene check (`~/.local/bin/nlpm-check --strict`)
2. Live Mochi conversation extraction + fallback to most recent spoken conversation
3. SLA telemetry calculation (word counts, turn counts, pronunciation_gaps parsing)
4. Idempotent MCP expression injection & deduplication (`already_exists` on duplicate)
5. Anki export file generation under `/tmp/mochi_anki_exports/`
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path.home() / ".gemini/config/skills/mochi-speaking-coach"
CLI_SCRIPT = SKILL_DIR / "scripts" / "mochi_coach.py"
NLPM_CHECK = Path.home() / ".local" / "bin" / "nlpm-check"


def test_nlpm_hygiene() -> None:
    import importlib.machinery
    import importlib.util

    loader = importlib.machinery.SourceFileLoader("nlpm_check", str(NLPM_CHECK))
    spec = importlib.util.spec_from_loader("nlpm_check", loader)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["nlpm_check"] = mod
    spec.loader.exec_module(mod)

    findings: list = []
    mod.check_skill_frontmatter(SKILL_DIR, findings)
    assert len(findings) == 0, f"nlpm-check skill frontmatter findings: {findings}"

    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for required_section in [
        "## 1. Invocation Matrix",
        "## 2. Architecture & SLA Execution Pipeline",
        "## 3. Concrete Input / Output Contracts",
        "## 4. Second Language Acquisition (SLA) Hard Invariants",
        "## 5. Acceptance Criteria",
    ]:
        assert required_section in skill_text, f"Missing section: {required_section}"


def test_extract_spoken_fallback() -> None:
    res = subprocess.run(
        [sys.executable, str(CLI_SCRIPT), "extract"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert res.returncode == 0, f"extract failed: {res.stderr}"
    data = json.loads(res.stdout)
    assert data.get("ok") is True
    assert data["telemetry"]["user_turns"] >= 1, "Expected fallback to a conversation with >= 1 spoken user turn"
    assert data["telemetry"]["total_user_words"] > 0


def test_extract_query_rachel() -> None:
    res = subprocess.run(
        [sys.executable, str(CLI_SCRIPT), "extract", "--query", "Rachel", "--strict-active"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert res.returncode == 0, f"extract --query Rachel failed: {res.stderr}"
    data = json.loads(res.stdout)
    assert data.get("ok") is True
    assert "Rachel" in data["reviewed_title"] or data["character_name"] == "Rachel"
    assert len(data["expressions"]) >= 5


def test_inject_deduplication() -> None:
    # Injecting an already-existing expression in Rachel's conversation must return status=already_exists without duplicating
    existing_item = [
        {
            "text": "This price is quoted on an FOB Shenzhen basis, excluding ocean freight and marine insurance.",
            "meaning": "这个价格是按深圳离岸价（FOB Shenzhen）报的，不含海运费和海运保险。",
        }
    ]
    res = subprocess.run(
        [
            sys.executable,
            str(CLI_SCRIPT),
            "inject",
            "--conversation-id",
            "D4E6CF9E-4877-4AF0-8FFA-09D5748BDF9F",
            "--items-json",
            json.dumps(existing_item, ensure_ascii=False),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert res.returncode == 0, f"inject deduplication failed: {res.stderr}"
    data = json.loads(res.stdout)
    assert data.get("ok") is True
    assert data["saved_count"] == 0
    assert data["results"][0]["status"] == "already_exists"


def test_export_anki() -> None:
    items = [
        {
            "text": "Our standard lead time is 25 working days after receiving your deposit.",
            "meaning": "我们的标准交货期是收到定金后的 25 个工作日。",
            "gap": "Upgraded from 'need 25 days to make'",
        }
    ]
    res = subprocess.run(
        [
            sys.executable,
            str(CLI_SCRIPT),
            "export-anki",
            "--title",
            "Foreign_Trade_Interview",
            "--items-json",
            json.dumps(items, ensure_ascii=False),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert res.returncode == 0, f"export-anki failed: {res.stderr}"
    data = json.loads(res.stdout)
    assert data.get("ok") is True
    export_path = Path(data["file_path"])
    assert export_path.exists() and export_path.stat().st_size > 0


def main() -> int:
    tests = [
        ("test_nlpm_hygiene", test_nlpm_hygiene),
        ("test_extract_spoken_fallback", test_extract_spoken_fallback),
        ("test_extract_query_rachel", test_extract_query_rachel),
        ("test_inject_deduplication", test_inject_deduplication),
        ("test_export_anki", test_export_anki),
    ]
    passed = 0
    for name, fn in tests:
        fn()
        print(f"[PASS] {name}")
        passed += 1
    print(f"\nAll {passed}/{len(tests)} dynamic evaluations passed (Pass@100%).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
