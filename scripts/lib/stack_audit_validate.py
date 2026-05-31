#!/usr/bin/env python3
"""Mechanical validation for stack-governance half-A artifacts (S0–S3).

Enforces G4 / G4-ext / G-C7-BUDGET on disk:
  - docs/stack-advisory.json (context7.status resolved → library_id + recommended)
  - docs/stack-c7-state.json (verified resolved → library_id)
  - docs/approved-pins.json (evidence resolved → library_ids or advisory proof)

Usage:
  py -3 scripts/lib/stack_audit_validate.py --repo .
  py -3 scripts/lib/stack_audit_validate.py --repo . --phase pre-approve --strict
  STACK_AUDIT_STRICT=1 py -3 scripts/lib/stack_audit_validate.py --repo .
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

INVALID_LIBRARY_ID = frozenset(
    {
        "current",
        "latest",
        "tbd",
        "n/a",
        "na",
        "none",
        "unknown",
        "placeholder",
        "pending",
        "null",
    }
)


def normalize_id(package: str) -> str:
    key = package.lstrip("@")
    return key.replace("/", "-").replace("_", "-").lower()


def is_valid_library_id(value: Any) -> bool:
    if value is None:
        return False
    if not isinstance(value, str):
        return False
    lid = value.strip()
    if not lid or lid.lower() in INVALID_LIBRARY_ID:
        return False
    if not lid.startswith("/"):
        return False
    if len(lid) < 3:
        return False
    return True


def normalize_c7_block(override: dict[str, Any]) -> dict[str, Any]:
    """Support nested context7 and legacy flat status/library_id on override root."""
    ctx = dict(override.get("context7") or {})
    if not ctx.get("status") and override.get("status"):
        ctx["status"] = override["status"]
    if not ctx.get("library_id") and override.get("library_id"):
        ctx["library_id"] = override["library_id"]
    if not ctx.get("recommended") and override.get("recommended"):
        ctx["recommended"] = override["recommended"]
    if not ctx.get("status"):
        ctx["status"] = "pending"
    return ctx


def validate_advisory(advisory: dict[str, Any]) -> list[str]:
    """Validate docs/stack-advisory.json context7_overrides."""
    errors: list[str] = []
    overrides = advisory.get("context7_overrides") or {}
    if not isinstance(overrides, dict):
        return ["[audit] stack-advisory.json: context7_overrides must be an object"]
    for tid, raw in overrides.items():
        if not isinstance(raw, dict):
            errors.append(f"[audit] advisory override '{tid}' must be an object")
            continue
        ctx = normalize_c7_block(raw)
        status = str(ctx.get("status") or "pending").lower()
        pkg = raw.get("package") or tid
        if status == "resolved":
            if not is_valid_library_id(ctx.get("library_id")):
                errors.append(
                    f"[audit] advisory '{tid}' ({pkg}): status=resolved requires valid "
                    f"context7.library_id (Context7 path starting with /)"
                )
            rec = raw.get("recommended") or ctx.get("recommended")
            if not rec or not str(rec).strip():
                errors.append(
                    f"[audit] advisory '{tid}' ({pkg}): status=resolved requires recommended version/range"
                )
        if status == "registry" and ctx.get("library_id") and not is_valid_library_id(
            ctx.get("library_id")
        ):
            errors.append(f"[audit] advisory '{tid}': registry entry has invalid library_id")
    return errors


def validate_c7_state(state: dict[str, Any]) -> list[str]:
    """Validate docs/stack-c7-state.json verified list."""
    errors: list[str] = []
    verified = state.get("verified") or []
    if not isinstance(verified, list):
        return ["[audit] stack-c7-state.json: verified must be an array"]
    for item in verified:
        if not isinstance(item, dict):
            errors.append("[audit] stack-c7-state verified items must be objects")
            continue
        pkg = item.get("package") or item.get("id") or "?"
        status = str(item.get("status") or "resolved").lower()
        if status == "resolved" and not is_valid_library_id(item.get("library_id")):
            errors.append(
                f"[audit] stack-c7-state verified '{pkg}': status=resolved requires library_id "
                f"(use record --verified pkg:resolved:/org/lib)"
            )
    pending_t1 = state.get("pending_tier1") or []
    if pending_t1 and not verified:
        errors.append(
            "[audit] stack-c7-state: pending_tier1 non-empty but verified empty — "
            "complete C7 or shrink pending before stack approved"
        )
    return errors


def _library_id_for_package(
    package: str,
    pin_data: dict[str, Any],
    advisory: dict[str, Any] | None,
) -> str | None:
    library_ids = pin_data.get("library_ids") or {}
    tid = normalize_id(package)
    for key in (package, tid):
        lid = library_ids.get(key)
        if is_valid_library_id(lid):
            return lid  # type: ignore[return-value]
    if advisory:
        ov = (advisory.get("context7_overrides") or {}).get(tid) or {}
        if isinstance(ov, dict):
            ctx = normalize_c7_block(ov)
            lid = ctx.get("library_id")
            if is_valid_library_id(lid):
                return lid  # type: ignore[return-value]
    return None


def validate_approved_pins(
    pin_data: dict[str, Any],
    advisory: dict[str, Any] | None = None,
) -> list[str]:
    """Validate docs/approved-pins.json evidence + library_ids."""
    errors: list[str] = []
    evidence = pin_data.get("evidence") or {}
    if not isinstance(evidence, dict):
        return ["[audit] approved-pins.json: evidence must be an object"]
    allowed_ev = frozenset(
        {"resolved", "registry", "manual", "pending", "skipped", "unverified"}
    )
    for package, ev in evidence.items():
        evs = str(ev).lower()
        if evs not in allowed_ev:
            errors.append(
                f"[audit] approved-pins evidence['{package}']={ev!r} invalid "
                f"(use {', '.join(sorted(allowed_ev))})"
            )
            continue
        if evs != "resolved":
            continue
        if not _library_id_for_package(package, pin_data, advisory):
            errors.append(
                f"[audit] approved-pins evidence['{package}']=resolved requires "
                f"library_ids['{package}'] or advisory context7.library_id"
            )
    library_ids = pin_data.get("library_ids") or {}
    if isinstance(library_ids, dict):
        for package, lid in library_ids.items():
            if not is_valid_library_id(lid):
                errors.append(
                    f"[audit] approved-pins library_ids['{package}']={lid!r} is not a valid Context7 id"
                )
    return errors


def check_audit_artifacts(
    repo: Path,
    *,
    phase: str = "all",
    strict: bool = False,
    with_c7_log: bool = False,
) -> tuple[int, list[str]]:
    """
    phase: pre-approve | post-close | all
    Returns (exit_code, lines). exit 1 when errors and strict.
    """
    lines: list[str] = []
    errors: list[str] = []
    warnings: list[str] = []

    docs = repo / "docs"
    advisory_path = docs / "stack-advisory.json"
    c7_path = docs / "stack-c7-state.json"
    pins_path = docs / "approved-pins.json"

    advisory: dict[str, Any] | None = None
    if advisory_path.is_file():
        try:
            advisory = json.loads(advisory_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"[audit] stack-advisory.json: invalid JSON ({exc})")

    if phase in ("pre-approve", "all"):
        if c7_path.is_file():
            try:
                state = json.loads(c7_path.read_text(encoding="utf-8"))
                errors.extend(validate_c7_state(state))
            except json.JSONDecodeError as exc:
                errors.append(f"[audit] stack-c7-state.json: invalid JSON ({exc})")
        elif strict and phase == "pre-approve":
            warnings.append(
                "[audit] no docs/stack-c7-state.json (optional for lite audits; "
                "required when [C7-BUDGET] was emitted)"
            )
        if advisory is not None:
            errors.extend(validate_advisory(advisory))

    if phase in ("post-close", "all"):
        if pins_path.is_file():
            try:
                pin_raw = json.loads(pins_path.read_text(encoding="utf-8"))
                if "pins" not in pin_raw and all(isinstance(v, str) for v in pin_raw.values()):
                    pin_data = {"pins": pin_raw, "evidence": {}, "library_ids": {}}
                else:
                    pin_data = pin_raw
                errors.extend(validate_approved_pins(pin_data, advisory))
            except json.JSONDecodeError as exc:
                errors.append(f"[audit] approved-pins.json: invalid JSON ({exc})")
        elif phase == "post-close" and strict:
            errors.append("[audit] post-close phase requires docs/approved-pins.json")

    log_strict = with_c7_log or os.environ.get("STACK_C7_LOG_STRICT", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    if log_strict or (repo / "docs" / "stack-c7-log.jsonl").is_file():
        try:
            from stack_c7_log import validate_log

            lcode, llines = validate_log(repo, strict=log_strict)
            lines.extend(llines)
            if lcode != 0:
                errors.append("[audit] stack-c7-log validation failed")
        except ImportError:
            lines.append("[audit] stack_c7_log.py not found; skip log check")

    for w in warnings:
        lines.append(w)
    for e in errors:
        lines.append(e)

    if errors:
        lines.insert(0, f"[audit] FAIL {len(errors)} violation(s) (phase={phase}, strict={strict})")
        return (1 if strict else 0), lines
    lines.insert(0, f"[audit] OK (phase={phase})")
    return 0, lines


def parse_verified_token(part: str) -> dict[str, str]:
    """
    Formats:
      pkg
      pkg:resolved
      pkg:resolved:/org/lib
      pkg:registry
    """
    part = part.strip()
    if not part:
        raise ValueError("empty verified token")
    if part.count(":") >= 2:
        pkg, status, lid = part.split(":", 2)
        return {"package": pkg.strip(), "status": status.strip(), "library_id": lid.strip()}
    if ":" in part:
        pkg, status = part.split(":", 1)
        out: dict[str, str] = {"package": pkg.strip(), "status": status.strip()}
        return out
    return {"package": part, "status": "resolved"}


def validate_verified_records(items: list[dict[str, Any]], *, force: bool) -> list[str]:
    errors: list[str] = []
    for item in items:
        pkg = item.get("package", "?")
        status = str(item.get("status") or "resolved").lower()
        if status == "resolved" and not is_valid_library_id(item.get("library_id")):
            if force:
                errors.append(
                    f"[warn] verified '{pkg}' resolved without library_id (--force allowed)"
                )
            else:
                errors.append(
                    f"[audit] verified '{pkg}': use pkg:resolved:/org/lib "
                    f"(got {item.get('library_id')!r})"
                )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument(
        "--phase",
        choices=("pre-approve", "post-close", "all"),
        default="all",
        help="Which artifact sets to validate",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 on violations (also when STACK_AUDIT_STRICT=1)",
    )
    parser.add_argument(
        "--with-c7-log",
        action="store_true",
        help="Validate docs/stack-c7-log.jsonl (also when STACK_C7_LOG_STRICT=1)",
    )
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    strict = args.strict or os.environ.get("STACK_AUDIT_STRICT", "").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    code, lines = check_audit_artifacts(
        repo, phase=args.phase, strict=strict, with_c7_log=args.with_c7_log
    )
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
