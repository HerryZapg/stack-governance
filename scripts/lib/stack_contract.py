#!/usr/bin/env python3
"""
Verify docs/approved-pins.json against manifests found in the repo.

Flat pins only. Uses manifest_index (same as discover/check).
Scoped monorepo keys: apps/web:next (path without package.json).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lockfile_index import format_lockfile_suffix, index_lockfiles, lockfile_counts
from manifest_index import (
    ManifestIndexResult,
    build_manifest_index,
    lookup_pin,
    parse_pin_key,
)
from version_match import versions_match


def load_pins(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "pins" in data and isinstance(data["pins"], dict):
        raw = data["pins"]
    elif all(isinstance(v, str) for v in data.values()):
        raw = data
    else:
        raise ValueError("approved-pins.json must be { pins: {...} } or a flat map")
    return {k: str(v) for k, v in raw.items() if not str(k).startswith("_")}


def check_lockfile_drift(
    pins: dict[str, str],
    lock_index: dict[str, tuple[str, str]],
) -> list[str]:
    drift: list[str] = []
    for key, want in pins.items():
        scope, dep = parse_pin_key(key)
        pkg = dep if scope else key
        hit = lock_index.get(pkg)
        if not hit:
            continue
        locked_ver, where = hit
        if not versions_match(want, locked_ver):
            drift.append(
                f"[contract] LOCKFILE DRIFT {key}: approved {want}, locked {locked_ver} ({where})"
            )
    return drift


def check_contract(
    repo: Path,
    approved_path: Path,
    *,
    strict: bool = False,
    with_lockfiles: bool = False,
    block_unapproved: bool = False,
    index: ManifestIndexResult | None = None,
) -> tuple[int, list[str]]:
    pins = load_pins(approved_path)
    result = index if index is not None else build_manifest_index(repo)

    has_manifests = bool(result.flat or result.pyproject_all)

    drift: list[str] = []
    missing: list[str] = []

    if has_manifests:
        for key, want in pins.items():
            scope, dep = parse_pin_key(key)
            lookup_key = dep if scope else key

            hit = lookup_pin(lookup_key, scope, result)
            if not hit:
                missing.append(f"[contract] MISSING {key}={want}")
                continue
            got, where = hit
            if not versions_match(want, got):
                drift.append(f"[contract] DRIFT {key}: approved {want}, found {got} ({where})")

    def _conflict_dep(line: str) -> str:
        # [contract] CONFLICT react: multiple specs ...
        try:
            return line.split("CONFLICT", 1)[1].strip().split(":")[0].strip()
        except IndexError:
            return ""

    def _all_pins_scoped_for(dep: str) -> bool:
        keys_for_dep = [k for k in pins if parse_pin_key(k)[1] == dep or k == dep]
        if not keys_for_dep:
            return False
        return all(parse_pin_key(k)[0] is not None for k in keys_for_dep)

    active_conflicts: list[str] = []
    for line in result.conflicts:
        dep_name = _conflict_dep(line)
        if not dep_name:
            continue
        if _all_pins_scoped_for(dep_name):
            continue
        if dep_name in pins or any(parse_pin_key(k)[1] == dep_name for k in pins):
            active_conflicts.append(line)

    lock_drift: list[str] = []
    lock_suffix = ""
    if with_lockfiles:
        lock_index = index_lockfiles(repo)
        lock_drift = check_lockfile_drift(pins, lock_index)
        counts = lockfile_counts(repo)
        lock_suffix = format_lockfile_suffix(counts)
        if lock_suffix:
            lock_suffix = f", {lock_suffix}"

    if not has_manifests and not lock_suffix:
        return 0, ["[contract] pending: no package.json, pom.xml, or pyproject.toml under repo"]

    lines = [
        f"[contract] checked {len(pins)} pins — "
        f"{len(result.flat)} keys from {result.pkg_files} package.json, "
        f"{result.pom_files} pom.xml, {result.pyproject_files} pyproject.toml"
        + (lock_suffix if with_lockfiles else ""),
    ]
    unapproved_lines: list[str] = []
    if block_unapproved and has_manifests:
        try:
            from stack_unapproved import check_unapproved

            ucode, unapproved_lines = check_unapproved(repo, approved_path, index=result)
        except ImportError:
            unapproved_lines = ["[unapproved] stack_unapproved.py not found; run install_toolchain"]
            ucode = 0
        if ucode != 0:
            lines.extend(unapproved_lines)
            return 1, lines

    lines.extend(active_conflicts)
    lines.extend(drift)
    lines.extend(lock_drift)
    lines.extend(missing)
    lines.extend(unapproved_lines)

    if active_conflicts or drift or lock_drift:
        return 1, lines
    if strict and missing:
        return 1, lines
    return 0, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", default=".", help="Repo root")
    parser.add_argument(
        "approved",
        nargs="?",
        default="",
        help="Path to approved-pins.json (default: docs/approved-pins.json under repo)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 if any pin is MISSING (use after npm install / mvn)",
    )
    parser.add_argument(
        "--with-lockfiles",
        action="store_true",
        help="Also compare pins to package-lock.json, uv.lock, and poetry.lock",
    )
    parser.add_argument(
        "--block-unapproved",
        action="store_true",
        help="Fail if manifests list dependencies not in approved-pins (mid-MVP guard)",
    )
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    approved = Path(args.approved).resolve() if args.approved else repo / "docs" / "approved-pins.json"

    if not approved.is_file():
        print("[contract] no approved-pins file; nothing to check")
        return 0

    block = args.block_unapproved or __import__("os").environ.get(
        "STACK_BLOCK_UNAPPROVED", ""
    ).strip().lower() in ("1", "true", "yes")
    code, lines = check_contract(
        repo,
        approved,
        strict=args.strict,
        with_lockfiles=args.with_lockfiles,
        block_unapproved=block,
    )
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
