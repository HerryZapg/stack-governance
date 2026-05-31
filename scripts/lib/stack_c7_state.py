#!/usr/bin/env python3
"""
Persist Context7 audit progress between turns (S1 → continuar stack → S2…).

The agent writes docs/stack-c7-state.json at [C7-BUDGET]; on continuar stack,
run `briefing` to load prioritized context for the next 6 C7 calls.

Not a replacement for Context7 — structured handoff so each turn builds the best stack.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path


def default_state(feature: str = "", mode: str = "", audit_depth: str = "standard") -> dict:
    return {
        "schema_version": 1,
        "feature": feature,
        "mode": mode,
        "audit_depth": audit_depth,
        "turn": 0,
        "last_updated": date.today().isoformat(),
        "verified": [],
        "registry_only": [],
        "pending_tier1": [],
        "pending_tier2": [],
        "snippet_flags": [],
        "notes": "",
    }


def load_state(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    state["last_updated"] = date.today().isoformat()
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def merge_packages(existing: list, new_items: list, key: str = "package") -> list:
    by_key = {item[key]: item for item in existing if item.get(key)}
    for item in new_items:
        k = item.get(key)
        if k:
            by_key[k] = item
    return list(by_key.values())


def record_turn(
    state: dict,
    *,
    turn: int,
    feature: str = "",
    mode: str = "",
    audit_depth: str = "",
    verified: list | None = None,
    registry_only: list | None = None,
    pending_tier1: list | None = None,
    pending_tier2: list | None = None,
    snippet_flags: list | None = None,
    notes: str = "",
) -> dict:
    if not state:
        state = default_state(feature, mode, audit_depth)
    if feature:
        state["feature"] = feature
    if mode:
        state["mode"] = mode
    if audit_depth:
        state["audit_depth"] = audit_depth
    state["turn"] = turn
    if verified is not None:
        state["verified"] = merge_packages(state.get("verified", []), verified)
    if registry_only is not None:
        state["registry_only"] = merge_packages(state.get("registry_only", []), registry_only)
    if pending_tier1 is not None:
        state["pending_tier1"] = pending_tier1
    if pending_tier2 is not None:
        state["pending_tier2"] = pending_tier2
    if snippet_flags is not None:
        state["snippet_flags"] = merge_packages(state.get("snippet_flags", []), snippet_flags, key="snippet")
    if notes:
        state["notes"] = notes
    return state


def next_c7_priority(state: dict) -> list[str]:
    out: list[str] = []
    for block in ("pending_tier1", "pending_tier2"):
        for item in state.get(block) or []:
            pkg = item.get("package") or item.get("id")
            if pkg and pkg not in out:
                out.append(pkg)
    return out


def format_briefing(state: dict) -> str:
    if not state:
        return "[stack-c7-state] No docs/stack-c7-state.json — run audit turn 1 first or create from template."

    turn = state.get("turn", 0)
    lines = [
        "## Stack continuar (S2 briefing)",
        f"- Feature: {state.get('feature', '(unset)')}",
        f"- MODE: {state.get('mode', '?')} | depth: {state.get('audit_depth', 'standard')} | after turn: {turn}",
        "",
        "### Spend next 6 Context7 calls on (order)",
    ]
    priority = next_c7_priority(state)
    if priority:
        for i, pkg in enumerate(priority, 1):
            reason = ""
            for block in ("pending_tier1", "pending_tier2"):
                for item in state.get(block) or []:
                    if item.get("package") == pkg:
                        reason = item.get("reason", "")
                        tier = item.get("tier", block)
                        reason = f" ({tier}{': ' + reason if reason else ''})"
            lines.append(f"{i}. `{pkg}`{reason}")
    else:
        lines.append("(none — tier-1/2 pending empty; offer **stack approved** if audit table is complete)")

    verified = state.get("verified") or []
    if verified:
        lines.extend(["", "### Already verified (do not re-resolve unless pin changed)"])
        for v in verified[:20]:
            pkg = v.get("package", "?")
            st = v.get("status", "resolved")
            lid = v.get("library_id", "")
            lines.append(f"- `{pkg}` — {st}" + (f" `{lid}`" if lid else ""))
        if len(verified) > 20:
            lines.append(f"- … +{len(verified) - 20} more")

    reg = state.get("registry_only") or []
    if reg:
        lines.extend(["", "### Registry-only this thread (npm view / pip — no C7)"])
        for r in reg[:15]:
            lines.append(f"- `{r.get('package', '?')}` @ {r.get('version', '?')}")

    flags = state.get("snippet_flags") or []
    if flags:
        lines.extend(["", "### Spec snippet flags"])
        for f in flags:
            lines.append(f"- [{f.get('flag', 'NOTE')}] {f.get('snippet', '')}: {f.get('detail', '')}")

    if state.get("notes"):
        lines.extend(["", "### Notes", state["notes"]])

    lines.extend(
        [
            "",
            "### Rules this turn",
            "- G-STACK-GATE: still no package.json / scaffold until **stack approved**",
            "- Update this file after S2 with new verified + shrunk pending",
            "- Reuse library_id from verified list when calling query-docs",
        ]
    )
    return "\n".join(lines)


def parse_verified_list(raw: str, *, force: bool = False) -> tuple[list[dict], list[str]]:
    """Parse --verified tokens; errors unless --force when resolved lacks library_id."""
    items: list[dict] = []
    errors: list[str] = []
    if not raw.strip():
        return items, errors
    try:
        from stack_audit_validate import parse_verified_token, validate_verified_records
    except ImportError:
        parse_verified_token = None  # type: ignore[assignment]

    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if parse_verified_token:
            try:
                item = parse_verified_token(part)
            except ValueError:
                errors.append(f"[c7-state] invalid verified token: {part!r}")
                continue
        elif ":" in part:
            pkg, st = part.split(":", 1)
            item = {"package": pkg.strip(), "status": st.strip()}
        else:
            item = {"package": part, "status": "resolved"}
        items.append(item)

    if parse_verified_token:
        errors.extend(validate_verified_records(items, force=force))
    return items, errors


def parse_item_list(raw: str) -> list[dict]:
    """pkg or pkg:reason or pkg@version"""
    items: list[dict] = []
    if not raw.strip():
        return items
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if ":" in part and "@" not in part.split(":", 1)[0]:
            pkg, reason = part.split(":", 1)
            items.append({"package": pkg.strip(), "reason": reason.strip()})
        elif "@" in part:
            pkg, ver = part.rsplit("@", 1)
            items.append({"package": pkg.strip(), "version": ver.strip()})
        else:
            items.append({"package": part})
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_brief = sub.add_parser("briefing", help="Print S2 handoff for continuar stack")
    p_brief.add_argument("repo", nargs="?", default=".", help="Repo root")

    p_val = sub.add_parser("validate", help="Run stack_audit_validate on repo docs")
    p_val.add_argument("repo", nargs="?", default=".", help="Repo root")
    p_val.add_argument(
        "--phase",
        choices=("pre-approve", "post-close", "all"),
        default="pre-approve",
    )
    p_val.add_argument("--strict", action="store_true")

    p_rec = sub.add_parser("record", help="Record audit progress after S1/S2")
    p_rec.add_argument("repo", nargs="?", default=".")
    p_rec.add_argument("--turn", type=int, required=True)
    p_rec.add_argument("--feature", default="")
    p_rec.add_argument("--mode", default="")
    p_rec.add_argument("--depth", default="standard")
    p_rec.add_argument("--verified", default="", help="pkg:status or pkg, comma-separated")
    p_rec.add_argument("--registry", default="", help="pkg@version, comma-separated")
    p_rec.add_argument("--pending-t1", default="", help="pkg:reason, comma-separated")
    p_rec.add_argument("--pending-t2", default="", help="pkg:reason, comma-separated")
    p_rec.add_argument("--notes", default="")
    p_rec.add_argument(
        "--force",
        action="store_true",
        help="Allow verified:resolved without library_id (not recommended)",
    )

    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    path = repo / "docs" / "stack-c7-state.json"

    if args.cmd == "briefing":
        state = load_state(path)
        print(format_briefing(state))
        return 0

    if args.cmd == "validate":
        try:
            from stack_audit_validate import check_audit_artifacts
        except ImportError:
            print("[c7-state] stack_audit_validate.py not found", file=sys.stderr)
            return 2
        code, out = check_audit_artifacts(
            repo, phase=args.phase, strict=args.strict
        )
        for line in out:
            print(line)
        return code

    if args.cmd == "record":
        state = load_state(path) or default_state(args.feature, args.mode, args.depth)
        verified, verr = parse_verified_list(args.verified or "", force=args.force)
        blocking = [e for e in verr if e.startswith("[audit]")]
        for e in verr:
            print(e)
        if blocking and not args.force:
            print("[c7-state] record aborted: fix --verified format (pkg:resolved:/org/lib)", file=sys.stderr)
            return 1
        state = record_turn(
            state,
            turn=args.turn,
            feature=args.feature or state.get("feature", ""),
            mode=args.mode or state.get("mode", ""),
            audit_depth=args.depth or state.get("audit_depth", "standard"),
            verified=verified or None,
            registry_only=parse_item_list(args.registry) or None,
            pending_tier1=parse_item_list(args.pending_t1) or None,
            pending_tier2=parse_item_list(args.pending_t2) or None,
            notes=args.notes,
        )
        save_state(path, state)
        print(f"[ok] wrote {path}")
        print(format_briefing(state))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
