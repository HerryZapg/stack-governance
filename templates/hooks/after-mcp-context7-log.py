#!/usr/bin/env python3
"""Cursor afterMCPExecution hook — append Context7 calls to docs/stack-c7-log.jsonl (P4B).

Install: copy to .cursor/hooks/ and register in .cursor/hooks.json (see hooks.stack-governance.example.json).
Fails open (exit 0) so MCP is never blocked.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LIB_ID_RE = re.compile(r"/[\w.-]+/[\w.-]+(?:/[\w.-]+)?")
C7_TOOLS = frozenset({"resolve-library-id", "query-docs"})


def _normalize_tool_name(name: str) -> str:
    n = (name or "").strip()
    if n.startswith("mcp__"):
        parts = n.split("__")
        return parts[-1] if parts else n
    return n


def _parse_json_field(raw: str | dict | None) -> dict:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return {}


def _extract_library_id_from_result(result_json: str | dict | None) -> str:
    text = ""
    if isinstance(result_json, dict):
        text = json.dumps(result_json)
    elif isinstance(result_json, str):
        try:
            parsed = json.loads(result_json)
            if isinstance(parsed, dict):
                if parsed.get("library_id"):
                    return str(parsed["library_id"])
                if parsed.get("libraryId"):
                    return str(parsed["libraryId"])
                text = json.dumps(parsed)
            else:
                text = result_json
        except json.JSONDecodeError:
            text = result_json
    for match in LIB_ID_RE.findall(text):
        if len(match) > 3:
            return match
    return ""


def _package_from_library_id(library_id: str) -> str:
    parts = library_id.strip("/").split("/")
    return parts[-1] if parts else "unknown"


def _find_repo(roots: list[str]) -> Path | None:
    candidates = [Path(r) for r in roots if r]
    candidates.append(Path.cwd())
    seen: set[Path] = set()
    for base in candidates:
        for root in (base, base / "pm"):
            try:
                resolved = root.resolve()
            except OSError:
                continue
            if resolved in seen:
                continue
            seen.add(resolved)
            if (resolved / "scripts" / "lib" / "stack_c7_log.py").is_file():
                return resolved
            if (resolved / "docs").is_dir():
                return resolved
    return None


def _append_log(repo: Path, entry: dict) -> None:
    try:
        sys.path.insert(0, str(repo / "scripts" / "lib"))
        from stack_c7_log import append_entry  # type: ignore

        append_entry(
            repo,
            package=entry["package"],
            tool=entry["tool"],
            library_id=entry.get("library_id", ""),
            note=entry.get("note", ""),
        )
        return
    except Exception:
        pass
    path = repo / "docs" / "stack-c7-log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    entry.setdefault("schema_version", 1)
    entry.setdefault("ts", datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"))
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool = _normalize_tool_name(str(payload.get("tool_name", "")))
    if tool not in C7_TOOLS:
        return 0

    roots = payload.get("workspace_roots") or []
    repo = _find_repo([str(r) for r in roots])
    if repo is None:
        return 0

    tool_input = _parse_json_field(payload.get("tool_input"))
    result_json = payload.get("result_json")

    library_id = ""
    package = ""
    note = ""

    if tool == "resolve-library-id":
        package = str(tool_input.get("libraryName") or tool_input.get("library_name") or "unknown")
        library_id = _extract_library_id_from_result(result_json)
        note = (tool_input.get("query") or "")[:120]
    elif tool == "query-docs":
        library_id = str(tool_input.get("libraryId") or tool_input.get("library_id") or "")
        if not library_id.startswith("/"):
            library_id = _extract_library_id_from_result(result_json) or library_id
        package = _package_from_library_id(library_id) if library_id else "unknown"
        note = (tool_input.get("query") or "")[:120]

    if tool == "query-docs" and not library_id.startswith("/"):
        return 0

    entry = {
        "tool": tool,
        "package": package,
        "library_id": library_id,
        "note": note,
        "hook": "afterMCPExecution",
    }
    try:
        _append_log(repo, entry)
    except OSError:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
