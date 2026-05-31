#!/usr/bin/env python3
"""
Detect dependencies present in manifests but absent from docs/approved-pins.json.

Blocks mid-MVP `npm install <new>` without stack re-approval when wired in check-env.

Usage:
  python scripts/lib/stack_unapproved.py --repo .
  python scripts/lib/stack_unapproved.py --repo . --approved docs/approved-pins.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from manifest_index import ManifestIndexResult, build_manifest_index, parse_pin_key

# Tooling often added without being in the epic pin-set — still flag in strict mode;
# repos can list these under approved-pins "_allow_unlisted" to silence.
DEFAULT_ALLOW_UNLISTED = frozenset(
    {
        "eslint",
        "eslint-config-next",
        "prettier",
        "typescript",
        "@types/node",
        "@types/react",
        "@types/react-dom",
        "autoprefixer",
        "postcss",
        "tailwindcss",
        "turbo",
        "husky",
        "lint-staged",
        "rimraf",
        "cross-env",
        "dotenv",
        "dotenv-cli",
    }
)


def load_pins(path: Path) -> tuple[dict[str, str], set[str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    allow = set(data.get("_allow_unlisted") or [])
    allow |= set(DEFAULT_ALLOW_UNLISTED)
    if "pins" in data and isinstance(data["pins"], dict):
        raw = data["pins"]
    elif all(isinstance(v, str) for v in data.values()):
        raw = {k: v for k, v in data.items() if not str(k).startswith("_")}
    else:
        raise ValueError("approved-pins.json must have pins object")
    pins = {k: str(v) for k, v in raw.items() if not str(k).startswith("_")}
    approved_names: set[str] = set()
    for key in pins:
        scope, dep = parse_pin_key(key)
        approved_names.add(dep if scope else key)
    return pins, approved_names | allow


def collect_manifest_deps(result: ManifestIndexResult) -> dict[str, tuple[str, str]]:
    """dep_name -> (spec, where) — first occurrence wins."""
    deps: dict[str, tuple[str, str]] = {}
    for name, (spec, where) in result.flat.items():
        if name not in deps:
            deps[name] = (spec, where)
    for name, entries in result.pyproject_all.items():
        if name not in deps and entries:
            spec, where = entries[0]
            deps[name] = (spec, where)
    return deps


def find_unapproved(
    repo: Path,
    approved_path: Path,
    *,
    index: ManifestIndexResult | None = None,
) -> list[tuple[str, str, str]]:
    if not approved_path.is_file():
        return []
    _, approved_names = load_pins(approved_path)
    result = index if index is not None else build_manifest_index(repo)
    manifest_deps = collect_manifest_deps(result)
    unapproved: list[tuple[str, str, str]] = []
    for dep, (spec, where) in sorted(manifest_deps.items()):
        if dep in approved_names:
            continue
        unapproved.append((dep, spec, where))
    return unapproved


def check_unapproved(
    repo: Path,
    approved_path: Path,
    *,
    index: ManifestIndexResult | None = None,
) -> tuple[int, list[str]]:
    if not approved_path.is_file():
        return 0, ["[unapproved] no approved-pins.json; skip"]

    unapproved = find_unapproved(repo, approved_path, index=index)
    if not unapproved:
        return 0, ["[unapproved] all manifest dependencies are listed in approved-pins (or allowlist)"]

    lines = [
        f"[unapproved] FAIL {len(unapproved)} dependency(ies) not in docs/approved-pins.json",
        "Add pin + evidence to approved-pins, user sends stack approved, run stack_close.py",
        "Or add package name to approved-pins _allow_unlisted for dev-only tooling.",
    ]
    for dep, spec, where in unapproved[:40]:
        lines.append(f"  UNAPPROVED {dep}={spec} ({where})")
    if len(unapproved) > 40:
        lines.append(f"  … +{len(unapproved) - 40} more")
    return 1, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument(
        "--approved",
        default="",
        help="Path to approved-pins.json (default docs/approved-pins.json)",
    )
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    approved = (
        Path(args.approved).resolve()
        if args.approved
        else repo / "docs" / "approved-pins.json"
    )
    code, lines = check_unapproved(repo, approved)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
