#!/usr/bin/env python3
"""Pre-implementation gate: require stack approval artifacts before scaffold/build.

Usage:
  python scripts/stack_gate.py --repo .
  STACK_ENFORCE_APPROVAL=1 python scripts/stack_gate.py --repo .
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent / "lib"
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from manifest_guard import check_guard  # noqa: E402
from manifest_snapshot import diff_snapshot  # noqa: E402
from stack_audit_validate import check_audit_artifacts  # noqa: E402


def verify_close_report(repo: Path) -> tuple[int, list[str]]:
    """Require stack_close.py to have run after stack approved (P4C)."""
    report_path = repo / "docs" / "stack-close-report.json"
    approved = repo / "docs" / "approved-pins.json"
    if not approved.is_file():
        return 0, []
    verify = os.environ.get("STACK_POST_CLOSE_VERIFY", "1").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    if not verify:
        return 0, ["[close] POST_CLOSE_VERIFY disabled"]
    if not report_path.is_file():
        return 1, [
            "[close] FAIL docs/stack-close-report.json missing",
            "[close] Run stack_close.py in the same turn as stack approved (G-STACK-CLOSE)",
        ]
    try:
        data = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return 1, [f"[close] FAIL invalid stack-close-report.json: {exc}"]
    if not data.get("ok"):
        return 1, [
            "[close] FAIL prior stack_close did not succeed (ok=false in report)",
            f"[close] audit_exit={data.get('audit_exit')} contract_exit={data.get('contract_exit')}",
            "[close] Re-run stack_close.py after fixing approved-pins / evidence",
        ]
    return 0, [f"[close] verified stack_close ({data.get('closed_at', '?')}, {data.get('pin_count', '?')} pins)"]


def check_gate(repo: Path) -> tuple[int, list[str]]:
    lines: list[str] = []
    approved = repo / "docs" / "approved-pins.json"
    snapshot = repo / "docs" / "stack-manifest-snapshot.json"

    enforce = os.environ.get("STACK_ENFORCE_APPROVAL", "").strip() in ("1", "true", "yes")
    audit_strict = enforce or os.environ.get("STACK_AUDIT_STRICT", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    c7_state = repo / "docs" / "stack-c7-state.json"

    if c7_state.is_file() or (repo / "docs" / "stack-advisory.json").is_file():
        phase = "post-close" if approved.is_file() else "pre-approve"
        acode, alines = check_audit_artifacts(repo, phase=phase, strict=audit_strict)
        lines.extend(alines)
        if acode != 0 and audit_strict:
            return acode, lines

    if enforce and not approved.is_file():
        lines.append("[gate] FAIL STACK_ENFORCE_APPROVAL=1 but docs/approved-pins.json is missing")
        lines.append("[gate] Run stack-governance audit, then user sends stack approved + stack_close.py")
        return 1, lines

    if approved.is_file():
        ccode, clines = verify_close_report(repo)
        lines.extend(clines)
        if ccode != 0:
            return ccode, lines

    if not approved.is_file():
        lines.append("[gate] no approved-pins.json (pre stack approved) — informational only")
        return 0, lines

    if snapshot.is_file():
        changed, removed = diff_snapshot(repo, snapshot)
        if changed or removed:
            if os.environ.get("STACK_ALLOW_MANIFEST_DRIFT") == "1":
                lines.append(f"[gate] WARN snapshot drift allowed ({len(changed)} changed, {len(removed)} removed)")
            else:
                lines.append(
                    f"[gate] FAIL manifest snapshot mismatch ({len(changed)} changed, {len(removed)} removed)"
                )
                lines.append("[gate] Re-run stack approved after manifest edits, or update approved-pins + stack_close")
                for p in changed[:20]:
                    lines.append(f"  changed: {p}")
                for p in removed[:10]:
                    lines.append(f"  removed: {p}")
                return 1, lines
        lines.append("[gate] manifest snapshot matches approved baseline")
        return 0, lines

    code, guard_lines = check_guard(repo, approved)
    lines.extend(guard_lines)
    return code, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Repository root")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    code, lines = check_gate(repo)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
