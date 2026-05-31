#!/usr/bin/env python3
"""Append-only Context7 audit log (P4B).

Agents append one JSON line per MCP call; validate cross-checks library_ids
in approved-pins / stack-c7-state.

Usage:
  py -3 scripts/lib/stack_c7_log.py append --package fastapi --tool query-docs --library-id /fastapi/fastapi
  py -3 scripts/lib/stack_c7_log.py validate --repo .
  STACK_C7_LOG_STRICT=1 py -3 scripts/lib/stack_c7_log.py validate --repo . --strict
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from stack_audit_validate import is_valid_library_id, normalize_id

SCHEMA_VERSION = 1
ALLOWED_TOOLS = frozenset({"resolve-library-id", "query-docs", "registry-check"})


def log_path(repo: Path) -> Path:
    return repo / "docs" / "stack-c7-log.jsonl"


def append_entry(
    repo: Path,
    *,
    package: str,
    tool: str,
    library_id: str = "",
    note: str = "",
    turn: int | None = None,
) -> Path:
    path = log_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    if tool not in ALLOWED_TOOLS:
        raise ValueError(f"tool must be one of {sorted(ALLOWED_TOOLS)}")
    entry = {
        "schema_version": SCHEMA_VERSION,
        "ts": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "tool": tool,
        "package": package,
    }
    if library_id:
        entry["library_id"] = library_id
    if note:
        entry["note"] = note
    if turn is not None:
        entry["turn"] = turn
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return path


def read_entries(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    entries: list[dict] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError as exc:
            entries.append({"_parse_error": str(exc), "_line": line_no})
    return entries


def library_ids_from_repo(repo: Path) -> dict[str, str]:
    """package -> library_id required for log validation."""
    required: dict[str, str] = {}
    pins_path = repo / "docs" / "approved-pins.json"
    if pins_path.is_file():
        data = json.loads(pins_path.read_text(encoding="utf-8"))
        library_ids = data.get("library_ids") or {}
        evidence = data.get("evidence") or {}
        for pkg, ev in evidence.items():
            if str(ev).lower() != "resolved":
                continue
            lid = library_ids.get(pkg) or library_ids.get(normalize_id(pkg))
            if is_valid_library_id(lid):
                required[pkg] = lid  # type: ignore[assignment]
    c7_path = repo / "docs" / "stack-c7-state.json"
    if c7_path.is_file():
        state = json.loads(c7_path.read_text(encoding="utf-8"))
        for item in state.get("verified") or []:
            if str(item.get("status", "resolved")).lower() != "resolved":
                continue
            pkg = item.get("package") or ""
            lid = item.get("library_id")
            if pkg and is_valid_library_id(lid):
                required.setdefault(pkg, lid)  # type: ignore[arg-type]
    return required


def validate_log(repo: Path, *, strict: bool) -> tuple[int, list[str]]:
    lines: list[str] = []
    errors: list[str] = []
    path = log_path(repo)
    required = library_ids_from_repo(repo)

    if not required:
        lines.append("[c7-log] OK (no resolved packages require log entries)")
        return 0, lines

    if not path.is_file():
        msg = (
            f"[c7-log] missing {path.relative_to(repo)} but {len(required)} resolved package(s) "
            "need Context7 trace (append after each query-docs)"
        )
        if strict:
            errors.append(msg)
        else:
            lines.append(f"[c7-log] WARN {msg}")
        return (1 if strict and errors else 0), lines + errors

    entries = read_entries(path)
    logged_ids: set[str] = set()
    for ent in entries:
        if ent.get("_parse_error"):
            errors.append(f"[c7-log] line {ent.get('_line')}: invalid JSON")
            continue
        lid = ent.get("library_id")
        if is_valid_library_id(lid):
            logged_ids.add(str(lid).strip())

    for pkg, lid in required.items():
        if lid not in logged_ids:
            errors.append(
                f"[c7-log] no log entry for package '{pkg}' library_id {lid} "
                f"(append --package {pkg} --tool query-docs --library-id {lid})"
            )

    if errors:
        lines.insert(0, f"[c7-log] FAIL {len(errors)} gap(s)")
        return 1, lines + errors
    lines.insert(0, f"[c7-log] OK ({len(entries)} entries, {len(required)} packages traced)")
    return 0, lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_app = sub.add_parser("append", help="Append one Context7 call record")
    p_app.add_argument("--repo", default=".", help="Repository root")
    p_app.add_argument("--package", required=True)
    p_app.add_argument("--tool", required=True, choices=sorted(ALLOWED_TOOLS))
    p_app.add_argument("--library-id", default="")
    p_app.add_argument("--note", default="")
    p_app.add_argument("--turn", type=int, default=None)

    p_val = sub.add_parser("validate", help="Validate log covers resolved library_ids")
    p_val.add_argument("--repo", default=".", help="Repository root")
    p_val.add_argument("--strict", action="store_true")

    args = parser.parse_args()
    repo = Path(args.repo).resolve()

    if args.cmd == "append":
        if args.tool in ("resolve-library-id", "query-docs") and not is_valid_library_id(args.library_id):
            print(
                "[c7-log] error: --library-id required (Context7 path starting with /)",
                file=__import__("sys").stderr,
            )
            return 1
        path = append_entry(
            repo,
            package=args.package,
            tool=args.tool,
            library_id=args.library_id,
            note=args.note,
            turn=args.turn,
        )
        print(f"[ok] appended to {path}")
        return 0

    strict = args.strict or os.environ.get("STACK_C7_LOG_STRICT", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    code, out = validate_log(repo, strict=strict)
    for line in out:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
