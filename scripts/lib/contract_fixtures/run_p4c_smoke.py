#!/usr/bin/env python3
"""Smoke tests for P4C: C7 planner, unapproved deps, close report (evals 18-20)."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from stack_c7_planner import build_turn_plan, classify_tier, registry_batch_cmd  # noqa: E402
from stack_roi_verify import verify_roi9  # noqa: E402
from stack_unapproved import check_unapproved, find_unapproved  # noqa: E402


def test_c7_planner_tiers() -> None:
    assert classify_tier("stripe") == 1
    assert classify_tier("react") == 3
    assert classify_tier("next") == 2
    pkgs = {
        "stripe": "14.0.0",
        "ai": "4.0.0",
        "next": "15.0.0",
        "react": "18.3.0",
        "tailwindcss": "3.4.0",
    }
    plan = build_turn_plan(pkgs)
    assert plan["estimated_user_turns"] >= 1
    assert plan["tier1_count"] >= 2
    assert plan["tier3_count"] >= 1
    assert registry_batch_cmd(pkgs)


def test_unapproved_detection() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    (docs / "approved-pins.json").write_text(
        json.dumps({"pins": {"next": "15.0.0"}, "evidence": {"next": "registry"}}, indent=2),
        encoding="utf-8",
    )
    pkg = root / "package.json"
    pkg.write_text(
        json.dumps(
            {
                "name": "test",
                "dependencies": {"next": "15.0.0", "lodash": "^4.17.21"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    found = find_unapproved(root, docs / "approved-pins.json")
    deps = {f[0] for f in found}
    assert "lodash" in deps
    code, lines = check_unapproved(root, docs / "approved-pins.json")
    assert code == 1
    assert any("UNAPPROVED" in ln for ln in lines)
    shutil.rmtree(root, ignore_errors=True)


def test_close_report_schema() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    report = {
        "schema_version": 1,
        "closed_at": "2026-05-25",
        "audit_exit": 0,
        "contract_exit": 0,
        "ok": True,
    }
    (docs / "stack-close-report.json").write_text(json.dumps(report), encoding="utf-8")
    (docs / "approved-pins.json").write_text(
        json.dumps({"pins": {"next": "15"}}, indent=2),
        encoding="utf-8",
    )
    gate = Path(__file__).resolve().parents[2] / "stack_gate.py"
    if gate.is_file():
        import subprocess

        r = subprocess.run(
            [sys.executable, str(gate), "--repo", str(root)],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stdout + r.stderr
    shutil.rmtree(root, ignore_errors=True)


def test_roi_verify() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    (docs / "approved-pins.json").write_text(
        json.dumps({"pins": {"next": "15.0.0"}, "evidence": {"next": "registry"}}, indent=2),
        encoding="utf-8",
    )
    (docs / "stack-close-report.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "ok": True,
                "allow_theater": False,
                "pin_count": 1,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (docs / "STACK_S6_BOOTSTRAP.md").write_text("# S6\n", encoding="utf-8")
    code, _ = verify_roi9(root, require_s6=True, forbid_theater=True)
    assert code == 0
    bad = json.loads((docs / "stack-close-report.json").read_text(encoding="utf-8"))
    bad["allow_theater"] = True
    (docs / "stack-close-report.json").write_text(json.dumps(bad), encoding="utf-8")
    code2, lines2 = verify_roi9(root, forbid_theater=True)
    assert code2 == 1
    assert any("allow-theater" in ln for ln in lines2)
    shutil.rmtree(root, ignore_errors=True)


def main() -> int:
    test_c7_planner_tiers()
    test_unapproved_detection()
    test_close_report_schema()
    test_roi_verify()
    print("p4c_fixtures: all smoke tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
