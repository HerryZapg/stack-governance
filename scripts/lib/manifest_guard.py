#!/usr/bin/env python3
"""Detect manifest drift vs approved stack (snapshot hash or mtime fallback).

Usage:
  python scripts/lib/manifest_guard.py --repo .
  STACK_ALLOW_MANIFEST_DRIFT=1  # skip failure (emergency only)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from manifest_index import iter_manifests, rel
from manifest_snapshot import diff_snapshot

MANIFEST_FILES = ("package.json", "pyproject.toml", "pom.xml")
SLACK_SECONDS = 2.0


def find_newer_manifests(repo: Path, approved: Path) -> list[str]:
    if not approved.is_file():
        return []
    approved_mtime = approved.stat().st_mtime
    newer: list[str] = []
    for name in MANIFEST_FILES:
        for path in iter_manifests(repo, name):
            try:
                if path.stat().st_mtime > approved_mtime + SLACK_SECONDS:
                    newer.append(rel(repo, path))
            except OSError:
                continue
    return sorted(set(newer))


def check_guard(repo: Path, approved: Path) -> tuple[int, list[str]]:
    snapshot_path = repo / "docs" / "stack-manifest-snapshot.json"
    if snapshot_path.is_file():
        changed, removed = diff_snapshot(repo, snapshot_path)
        if not changed and not removed:
            return 0, ["[guard] manifest snapshot matches approved baseline"]
        if os.environ.get("STACK_ALLOW_MANIFEST_DRIFT") == "1":
            lines = [
                f"[guard] WARN snapshot drift allowed: {len(changed)} changed, {len(removed)} removed"
            ]
            lines.extend(f"  - {p}" for p in changed[:30])
            return 0, lines
        lines = [
            f"[guard] FAIL snapshot mismatch ({len(changed)} changed, {len(removed)} removed)",
            "Re-run stack approved + stack_close after manifest edits.",
        ]
        lines.extend(f"  changed: {p}" for p in changed[:30])
        lines.extend(f"  removed: {p}" for p in removed[:10])
        return 1, lines

    newer = find_newer_manifests(repo, approved)
    if not newer:
        return 0, ["[guard] manifests in sync with approved-pins timestamp (no snapshot file)"]
    if os.environ.get("STACK_ALLOW_MANIFEST_DRIFT") == "1":
        lines = [f"[guard] WARN drift allowed: {len(newer)} manifest(s) newer than approved-pins"]
        lines.extend(f"  - {p}" for p in newer)
        return 0, lines
    lines = [
        f"[guard] FAIL {len(newer)} manifest(s) modified after docs/approved-pins.json",
        "Re-run stack-governance audit and send stack approved, or run stack_close to refresh snapshot.",
    ]
    lines.extend(f"  - {p}" for p in newer)
    return 1, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument(
        "--approved",
        default="",
        help="Path to approved-pins.json (default: docs/approved-pins.json)",
    )
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    approved = (
        Path(args.approved).resolve()
        if args.approved
        else repo / "docs" / "approved-pins.json"
    )
    if not approved.is_file():
        print("[guard] no approved-pins.json; skip")
        return 0
    code, lines = check_guard(repo, approved)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
