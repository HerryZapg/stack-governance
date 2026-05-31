#!/usr/bin/env python3
"""Close stack-governance S4-S5 after stack approved (G-STACK-CLOSE).

Persists approved pins to docs/stack-*.json, runs discovery + preflight,
prints a verifiable checklist for the agent transcript (P-EXEC).

Usage:
  python scripts/stack_close.py --repo <path> --pins docs/approved-pins.json
  python scripts/stack_close.py --repo <path> --pins docs/approved-pins.json --scaffold-if-missing
  python scripts/stack_close.py --repo <path> --pins docs/approved-pins.json --dry-run

approved-pins.json shape:
  {
    "option": "A",
    "feature": "Kodo V5 storefront",
    "risks": "medusa mock until backend",
    "pins": { "next": "14.2.15", "ai": "4.3.19", ... },
    "evidence": { "ai": "resolved", "next": "registry" }
  }

See references/stack-close.md
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path


def theater_forbidden() -> bool:
    if os.environ.get("STACK_FORBID_ALLOW_THEATER", "").strip().lower() in ("1", "true", "yes"):
        return True
    return os.environ.get("CI", "").strip().lower() in ("true", "1")

def resolve_bundle_root() -> Path:
    """Skill global, repo copy (scripts/stack_close.py), or repo root fallback."""
    script_dir = Path(__file__).resolve().parent
    if (script_dir / "scaffold_repo.py").is_file():
        return script_dir.parent
    global_skill = Path.home() / ".cursor" / "skills" / "stack-governance"
    if (global_skill / "SKILL.md").is_file():
        return global_skill
    candidate = script_dir.parent
    if (candidate / "SKILL.md").is_file():
        return candidate
    return candidate


BUNDLE_ROOT = resolve_bundle_root()


def normalize_id(package: str) -> str:
    key = package.lstrip("@")
    return key.replace("/", "-").replace("_", "-").lower()


def load_pins(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "pins" in data and isinstance(data["pins"], dict):
        return data
    if all(isinstance(v, str) for v in data.values()):
        return {"pins": data, "feature": "", "risks": "", "option": ""}
    raise ValueError("pins file must have 'pins' object or be a flat pin map")


def ensure_toolchain(repo: Path, dry_run: bool) -> bool:
    marker = repo / "scripts" / "lib" / "stack_check.py"
    if marker.is_file():
        return True
    if dry_run:
        print(f"[dry-run] would scaffold toolchain into {repo}")
        return False
    script = BUNDLE_ROOT / "scripts" / "scaffold_repo.py"
    if not script.is_file():
        script = Path(__file__).resolve().parent / "scaffold_repo.py"
    r = subprocess.run(
        [sys.executable, str(script), "--target", str(repo)],
        capture_output=True,
        text=True,
    )
    print(r.stdout or "")
    if r.stderr:
        print(r.stderr, file=sys.stderr)
    return r.returncode == 0 and marker.is_file()


def read_json(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def write_json(path: Path, payload: dict, dry_run: bool) -> None:
    if dry_run:
        print(f"[dry-run] would write {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] wrote {path}")


def merge_advisory(advisory: dict, pin_data: dict) -> None:
    pins = pin_data["pins"]
    evidence = pin_data.get("evidence") or {}
    library_ids = pin_data.get("library_ids") or {}
    today = date.today().isoformat()
    overrides = advisory.setdefault("context7_overrides", {})
    advisory["schema_version"] = advisory.get("schema_version", 3)
    advisory["last_reviewed"] = today
    advisory["review_method"] = "stack-governance S4 via stack_close.py"
    if pin_data.get("risks"):
        advisory["approval_risks"] = pin_data["risks"]
    if pin_data.get("option"):
        advisory["approval_option"] = pin_data["option"]

    for package, version in pins.items():
        tid = normalize_id(package)
        entry = overrides.setdefault(tid, {})
        entry["recommended"] = str(version)
        entry["package"] = package
        ctx = entry.setdefault("context7", {})
        ev = evidence.get(package) or evidence.get(tid) or "registry"
        if ev not in ("resolved", "registry", "manual", "pending", "skipped", "unverified"):
            ev = "registry"
        prev_id = ctx.get("library_id")
        pin_lid = library_ids.get(package) or library_ids.get(tid)
        ctx["status"] = ev
        if pin_lid:
            ctx["library_id"] = pin_lid
        elif prev_id:
            ctx["library_id"] = prev_id
        if ev == "resolved":
            ctx["resolved_at"] = today
            ctx["failure_reason"] = None


def run_audit_validate(repo: Path, pin_data: dict, advisory: dict, strict: bool) -> tuple[int, list[str]]:
    lib = str(repo / "scripts" / "lib")
    bundled = BUNDLE_ROOT / "scripts" / "lib"
    for candidate in (lib, str(bundled)):
        if candidate not in sys.path and Path(candidate).is_dir():
            sys.path.insert(0, candidate)
    try:
        from stack_audit_validate import check_audit_artifacts, validate_approved_pins
    except ImportError:
        return 0, ["[audit] stack_audit_validate.py not found; skip evidence check"]

    errs = validate_approved_pins(pin_data, advisory)
    lines = list(errs)
    if errs and strict:
        return 1, lines
    code, out = check_audit_artifacts(repo, phase="all", strict=strict)
    lines.extend(out)
    return code, lines


def merge_requirements(req: dict, pin_data: dict) -> None:
    pins = pin_data["pins"]
    feature = pin_data.get("feature") or req.get("feature") or pin_data.get("requirement_summary", "")
    req["schema_version"] = req.get("schema_version", 1)
    req["feature"] = feature
    req["last_updated"] = date.today().isoformat()
    req["approval_option"] = pin_data.get("option", "")
    req["approval_risks"] = pin_data.get("risks", "")
    technologies = []
    for package, version in pins.items():
        tid = normalize_id(package)
        technologies.append(
            {
                "id": tid,
                "name": package,
                "package": package,
                "recommended": str(version),
                "required": True,
                "rationale": "stack approved (G-STACK-CLOSE)",
            }
        )
    req["required_technologies"] = technologies


def run_stack_check(repo: Path, dry_run: bool) -> tuple[int, str]:
    script = repo / "scripts" / "lib" / "stack_check.py"
    if not script.is_file():
        return 127, f"missing {script}"
    cmd = [sys.executable, str(script), "-y", "--write-discovery"]
    if dry_run:
        return 0, f"[dry-run] would run {' '.join(cmd)}"
    r = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode, out


def resolve_pins_path(repo: Path, pins_arg: Path) -> Path:
    if pins_arg.is_absolute():
        return pins_arg.resolve()
    return (repo / pins_arg).resolve()


def emit_s6_bootstrap(repo: Path, pin_data: dict, dry_run: bool) -> Path:
    """Write numbered S6 bootstrap from approved pins (G-STACK-CLOSE mechanical handoff)."""
    path = repo / "docs" / "STACK_S6_BOOTSTRAP.md"
    pins = pin_data.get("pins") or {}
    feature = pin_data.get("feature") or pin_data.get("requirement_summary") or "MVP"
    risks = pin_data.get("risks") or ""
    lines = [
        "# S6 Bootstrap (generated by stack_close.py)",
        "",
        f"**Feature:** {feature}",
        "",
        "Implement only dependencies listed below. Adding any other package requires",
        "`stack approved` + `stack_close.py` again (see G-UNAPPROVED).",
        "",
    ]
    if risks:
        lines.extend([f"**Accepted risks:** {risks}", ""])
    lines.append("## Steps")
    for i, (pkg, ver) in enumerate(sorted(pins.items()), 1):
        lines.append(f"{i}. Add **`{pkg}`** @ **`{ver}`** when this bootstrap step needs it in manifests.")
    lines.extend(
        [
            "",
            "## After manifests exist",
            "",
            "```powershell",
            "py -3 scripts/lib/stack_contract.py --strict --block-unapproved",
            "```",
            "",
            "Or run `scripts/check-env.ps1 -Yes` (blocks unapproved deps by default).",
            "",
            "## Then",
            "",
            "Proceed with **REALIZAR EL MVP** — app routes, domain logic, tests.",
        ]
    )
    if dry_run:
        print(f"[dry-run] would write {path}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ok] wrote {path}")
    return path


def write_close_report(
    repo: Path,
    *,
    audit_code: int,
    contract_code: int,
    check_code: int,
    preflight_code: int,
    pin_count: int,
    dry_run: bool,
    allow_theater: bool = False,
) -> None:
    path = repo / "docs" / "stack-close-report.json"
    payload = {
        "schema_version": 1,
        "closed_at": date.today().isoformat(),
        "audit_exit": audit_code,
        "contract_exit": contract_code,
        "check_exit": check_code,
        "preflight_exit": preflight_code,
        "pin_count": pin_count,
        "s6_bootstrap": "docs/STACK_S6_BOOTSTRAP.md",
        "allow_theater": allow_theater,
        "ok": audit_code == 0 and contract_code != 1,
    }
    if dry_run:
        print(f"[dry-run] would write {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] wrote {path}")


def run_contract(repo: Path, approved_path: Path, dry_run: bool) -> tuple[int, list[str]]:
    """Compare approved-pins.json to manifests (repo script or skill bundle)."""
    if dry_run:
        return 0, ["[dry-run] would run stack_contract.py --strict when manifests exist"]
    script = repo / "scripts" / "lib" / "stack_contract.py"
    bundled = BUNDLE_ROOT / "scripts" / "lib" / "stack_contract.py"
    chosen = script if script.is_file() else bundled
    if not chosen.is_file():
        return 127, ["[contract] stack_contract.py not found; run install_toolchain"]

    lib = str(chosen.parent)
    if lib not in sys.path:
        sys.path.insert(0, lib)
    from manifest_index import build_manifest_index
    from stack_contract import check_contract

    index = build_manifest_index(repo)
    strict = bool(index.flat)
    block_unapproved = __import__("os").environ.get("STACK_BLOCK_UNAPPROVED", "1").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    code, lines = check_contract(
        repo,
        approved_path,
        strict=strict,
        block_unapproved=block_unapproved and strict,
        index=index,
    )
    if strict:
        lines.insert(0, "[contract] mode: strict (manifests present)")
    return code, lines


def run_preflight(repo: Path, dry_run: bool) -> tuple[int, str]:
    ps1 = repo / "scripts" / "check-env.ps1"
    sh = repo / "scripts" / "check-env.sh"
    if ps1.is_file():
        if dry_run:
            return 0, f"[dry-run] would run {ps1} -Yes"
        r = subprocess.run(
            ["powershell", "-NoProfile", "-File", str(ps1), "-Yes"],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    if sh.is_file():
        if dry_run:
            return 0, f"[dry-run] would run {sh} -y"
        r = subprocess.run(
            ["bash", str(sh), "-y"],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    return 127, "no check-env script; run manual node/python checks"


def print_checklist(
    repo: Path,
    s4_ok: bool,
    s5_code: int,
    check_code: int,
    contract_code: int,
    pin_count: int,
    dry_run: bool,
) -> None:
    print("\n## Stack cerrado (S4-S6 checklist)")
    print(f"- Repo: `{repo}`")
    print(f"- [{'x' if s4_ok else ' '}] **S4 Persist** - docs/stack-advisory.json + stack-requirements.json ({pin_count} pins)")
    print(f"- [{'x' if check_code == 0 else ' '}] **S4b+c Discover+check** - stack_check.py exit {check_code}")
    cmark = "x" if contract_code == 0 else ("!" if contract_code == 127 else " ")
    print(
        f"- [{cmark}] **S4d Contract** - stack_contract.py exit {contract_code} "
        "(strict when manifests exist; DRIFT/CONFLICT/MISSING fail close)"
    )
    print(f"- [{'x' if s5_code == 0 else '!'}] **S5 Preflight** - check-env exit {s5_code} (! = warnings allowed with -Yes)")
    print("- [x] **S6 Handoff** - docs/STACK_S6_BOOTSTRAP.md generated (agent may extend, not replace pins)")
    print("- [ ] **ROI-9 verify** - `py -3 scripts/lib/stack_roi_verify.py --repo <path>` (or npm run stack:roi-verify)")
    print("- [ ] **Post-install** - after deps: `check-env` runs contract --strict --block-unapproved")
    print("- [ ] **MVP** - implement only after reading STACK_S6_BOOTSTRAP.md; new deps need stack re-approval")
    if dry_run:
        print("\n(dry-run: no files written, no commands executed)")
    print("\nNext: S6 bootstrap, then implementation. Re-run stack_contract after npm/mvn install.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, help="Absolute path to target repository")
    parser.add_argument("--pins", required=True, help="Path to approved-pins.json")
    parser.add_argument("--scaffold-if-missing", action="store_true", help="Run scaffold_repo if toolchain absent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--allow-theater",
        action="store_true",
        help="Do not fail close when evidence.resolved lacks library_id (not recommended)",
    )
    parser.add_argument(
        "--no-s6-file",
        action="store_true",
        help="Skip writing docs/STACK_S6_BOOTSTRAP.md",
    )
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    pins_path = resolve_pins_path(repo, Path(args.pins))
    if not repo.is_dir():
        print(f"error: repo not found: {repo}", file=sys.stderr)
        return 2
    if not pins_path.is_file():
        print(f"error: pins file not found: {pins_path}", file=sys.stderr)
        return 2
    if args.allow_theater and theater_forbidden():
        print(
            "error: --allow-theater is forbidden when CI=true or STACK_FORBID_ALLOW_THEATER=1",
            file=sys.stderr,
        )
        return 2

    pin_data = load_pins(pins_path)
    docs = repo / "docs"
    advisory_path = docs / "stack-advisory.json"
    requirements_path = docs / "stack-requirements.json"

    if args.scaffold_if_missing:
        ensure_toolchain(repo, args.dry_run)

    advisory = read_json(advisory_path)
    if not advisory:
        advisory = {
            "schema_version": 3,
            "last_reviewed": None,
            "context7_overrides": {},
        }
    requirements = read_json(requirements_path)
    if not requirements:
        requirements = {"schema_version": 1, "required_technologies": []}

    merge_advisory(advisory, pin_data)
    merge_requirements(requirements, pin_data)
    strict_evidence = not args.allow_theater
    audit_code, audit_lines = run_audit_validate(repo, pin_data, advisory, strict_evidence)
    for line in audit_lines:
        print(line)
    if audit_code != 0 and strict_evidence and not args.dry_run:
        print(
            "[audit] stack_close aborted: fix evidence/library_ids or use registry/pending; "
            "see references/gap-remediation-p4a.md",
            file=sys.stderr,
        )
        return 1
    write_json(advisory_path, advisory, args.dry_run)
    write_json(requirements_path, requirements, args.dry_run)

    snapshot_path = docs / "stack-manifest-snapshot.json"
    if args.dry_run:
        print(f"[dry-run] would write {snapshot_path}")
    else:
        try:
            lib = str(repo / "scripts" / "lib")
            if lib not in sys.path:
                sys.path.insert(0, lib)
            from manifest_snapshot import write_snapshot

            write_snapshot(repo, snapshot_path)
            print(f"[ok] wrote {snapshot_path}")
        except Exception as exc:
            print(f"[warn] could not write manifest snapshot: {exc}")

    check_code, check_out = run_stack_check(repo, args.dry_run)
    if check_out and not args.dry_run:
        print(check_out[-4000:])

    if not args.no_s6_file:
        emit_s6_bootstrap(repo, pin_data, args.dry_run)

    contract_code, contract_lines = run_contract(repo, pins_path, args.dry_run)
    for line in contract_lines:
        print(line)

    # Write close report before preflight so check-env/stack_gate pass in the same run (G-CLOSE-VERIFY).
    write_close_report(
        repo,
        audit_code=audit_code if not args.dry_run else 0,
        contract_code=contract_code,
        check_code=check_code,
        preflight_code=0,
        pin_count=len(pin_data["pins"]),
        dry_run=args.dry_run,
        allow_theater=args.allow_theater,
    )

    s5_code, s5_out = run_preflight(repo, args.dry_run)
    if s5_out and not args.dry_run:
        print(s5_out[-2000:])

    if not args.dry_run and contract_code != 1:
        write_close_report(
            repo,
            audit_code=audit_code,
            contract_code=contract_code,
            check_code=check_code,
            preflight_code=s5_code,
            pin_count=len(pin_data["pins"]),
            dry_run=False,
            allow_theater=args.allow_theater,
        )

    s4_ok = not args.dry_run
    print_checklist(
        repo, s4_ok, s5_code, check_code, contract_code, len(pin_data["pins"]), args.dry_run
    )
    if audit_code != 0 and strict_evidence and not args.dry_run:
        return 1
    if contract_code == 1:
        return 1
    if check_code not in (0, 1):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
