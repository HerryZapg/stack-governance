#!/usr/bin/env python3
"""ROI-9 checkpoint: verify G-STACK-CLOSE artifacts exist and are valid.

Usage:
  py -3 scripts/lib/stack_roi_verify.py --repo .
  py -3 scripts/lib/stack_roi_verify.py --repo . --require-s6
  STACK_FORBID_ALLOW_THEATER=1 py -3 scripts/lib/stack_roi_verify.py --repo .
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


def verify_roi9(
    repo: Path,
    *,
    require_s6: bool = False,
    forbid_theater: bool | None = None,
) -> tuple[int, list[str]]:
    lines: list[str] = []
    errors: list[str] = []

    if forbid_theater is None:
        forbid_theater = os.environ.get("STACK_FORBID_ALLOW_THEATER", "").strip().lower() in (
            "1",
            "true",
            "yes",
        ) or os.environ.get("CI", "").strip().lower() in ("true", "1")

    approved = repo / "docs" / "approved-pins.json"
    report = repo / "docs" / "stack-close-report.json"
    s6 = repo / "docs" / "STACK_S6_BOOTSTRAP.md"

    if not approved.is_file():
        errors.append("[roi9] FAIL docs/approved-pins.json missing (run stack_close after stack approved)")
    else:
        try:
            pins_data = json.loads(approved.read_text(encoding="utf-8"))
            pins = pins_data.get("pins") if isinstance(pins_data, dict) else None
            if not isinstance(pins, dict) or not pins:
                errors.append("[roi9] FAIL approved-pins.json has no pins object")
            else:
                lines.append(f"[roi9] OK approved-pins.json ({len(pins)} pins)")
        except json.JSONDecodeError as exc:
            errors.append(f"[roi9] FAIL invalid approved-pins.json: {exc}")

    if not report.is_file():
        errors.append(
            "[roi9] FAIL docs/stack-close-report.json missing "
            "(run stack_close.py in same turn as stack approved)"
        )
    else:
        try:
            data = json.loads(report.read_text(encoding="utf-8"))
            if not data.get("ok"):
                errors.append(
                    "[roi9] FAIL stack-close-report.json ok=false "
                    f"(audit_exit={data.get('audit_exit')} contract_exit={data.get('contract_exit')})"
                )
            else:
                lines.append(
                    f"[roi9] OK stack-close-report.json (closed {data.get('closed_at', '?')}, "
                    f"{data.get('pin_count', '?')} pins)"
                )
            if forbid_theater and data.get("allow_theater"):
                errors.append("[roi9] FAIL close used --allow-theater (forbidden in CI/production)")
        except json.JSONDecodeError as exc:
            errors.append(f"[roi9] FAIL invalid stack-close-report.json: {exc}")

    if require_s6 and not s6.is_file():
        errors.append("[roi9] FAIL docs/STACK_S6_BOOTSTRAP.md missing (re-run stack_close.py)")
    elif s6.is_file():
        lines.append("[roi9] OK STACK_S6_BOOTSTRAP.md present")

    if errors:
        lines.insert(0, f"[roi9] FAIL {len(errors)} gap(s)")
        return 1, lines + errors
    lines.insert(0, "[roi9] OK — ROI-9 artifacts verified")
    return 0, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument(
        "--require-s6",
        action="store_true",
        help="Require docs/STACK_S6_BOOTSTRAP.md (default in CI workflows)",
    )
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"error: not a directory: {repo}", file=sys.stderr)
        return 2
    code, out = verify_roi9(repo, require_s6=args.require_s6)
    for line in out:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
