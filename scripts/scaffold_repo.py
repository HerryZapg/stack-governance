#!/usr/bin/env python3
"""Scaffold the stack-governance toolchain into a target repository.

The skill bundle includes scripts/lib/, check-env wrappers, and JSON templates
under this skill directory. --source defaults to the skill root (no pm repo required).

Usage:
    python scripts/scaffold_repo.py --target <repo-path>
    python scripts/scaffold_repo.py --target <repo-path> --dry-run
    python scripts/scaffold_repo.py --target <repo-path> --force
    python scripts/scaffold_repo.py --source <other-reference> --target <repo>

See references/scaffold-new-repo.md and scripts/install_toolchain.ps1
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Iterable

SKILL_ROOT = Path(__file__).resolve().parent.parent

EMPTY_ADVISORY = {
    "schema_version": 3,
    "last_reviewed": None,
    "context7_overrides": {},
}

EMPTY_REQUIREMENTS = {
    "schema_version": 1,
    "feature": "<describe-feature>",
    "required_technologies": [],
}

LAYOUT: list[tuple[str, str, str]] = [
    ("scripts/lib/stack_check.py", "scripts/lib/stack_check.py", "copy"),
    ("scripts/lib/stack_discover.py", "scripts/lib/stack_discover.py", "copy"),
    ("scripts/lib/stack_requirements.py", "scripts/lib/stack_requirements.py", "copy"),
    ("scripts/lib/manifest_index.py", "scripts/lib/manifest_index.py", "copy"),
    ("scripts/lib/stack_contract.py", "scripts/lib/stack_contract.py", "copy"),
    ("scripts/lib/version_match.py", "scripts/lib/version_match.py", "copy"),
    ("scripts/lib/contract_fixtures/README.md", "scripts/lib/contract_fixtures/README.md", "copy"),
    ("scripts/lib/contract_fixtures/run_smoke.py", "scripts/lib/contract_fixtures/run_smoke.py", "copy"),
    ("scripts/lib/contract_fixtures/run_audit_smoke.py", "scripts/lib/contract_fixtures/run_audit_smoke.py", "copy"),
    ("scripts/lib/contract_fixtures/run_p4c_smoke.py", "scripts/lib/contract_fixtures/run_p4c_smoke.py", "copy"),
    ("scripts/check-env.ps1", "scripts/check-env.ps1", "copy"),
    ("scripts/check-env.sh", "scripts/check-env.sh", "copy"),
    ("scripts/stack-requirements.ps1", "scripts/stack-requirements.ps1", "copy"),
    ("scripts/stack-requirements.sh", "scripts/stack-requirements.sh", "copy"),
    ("templates/docs/stack-requirements.example.json", "docs/stack-requirements.example.json", "copy"),
    ("templates/docs/stack-advisory.example.json", "docs/stack-advisory.example.json", "copy"),
    ("templates/docs/approved-pins.example.json", "docs/approved-pins.example.json", "copy"),
    ("templates/docs/STACK_EPIC_START.md", "docs/STACK_EPIC_START.md", "copy"),
    ("templates/docs/COMPLIANCE_PAYMENTS_PII.md", "docs/COMPLIANCE_PAYMENTS_PII.md", "copy"),
    ("templates/docs/stack-c7-state.example.json", "docs/stack-c7-state.example.json", "copy"),
    ("scripts/lib/stack_c7_state.py", "scripts/lib/stack_c7_state.py", "copy"),
    ("scripts/lib/stack_c7_planner.py", "scripts/lib/stack_c7_planner.py", "copy"),
    ("scripts/lib/stack_unapproved.py", "scripts/lib/stack_unapproved.py", "copy"),
    ("scripts/lib/stack_roi_verify.py", "scripts/lib/stack_roi_verify.py", "copy"),
    ("scripts/lib/stack_audit_validate.py", "scripts/lib/stack_audit_validate.py", "copy"),
    ("scripts/lib/stack_c7_log.py", "scripts/lib/stack_c7_log.py", "copy"),
    ("scripts/stack_close.py", "scripts/stack_close.py", "copy"),
    ("scripts/scaffold_repo.py", "scripts/scaffold_repo.py", "copy"),
    ("scripts/run_mechanical_evals.py", "scripts/run_mechanical_evals.py", "copy"),
    ("templates/hooks/pre-commit-stack-contract.sh", "scripts/hooks/pre-commit-stack-contract.sh", "copy"),
    ("templates/hooks/post-stack-approved.sh", "scripts/hooks/post-stack-approved.sh", "copy"),
    ("scripts/lib/maven_index.py", "scripts/lib/maven_index.py", "copy"),
    ("scripts/lib/manifest_guard.py", "scripts/lib/manifest_guard.py", "copy"),
    ("scripts/lib/manifest_snapshot.py", "scripts/lib/manifest_snapshot.py", "copy"),
    ("scripts/lib/lockfile_index.py", "scripts/lib/lockfile_index.py", "copy"),
    ("scripts/lib/maven_effective.py", "scripts/lib/maven_effective.py", "copy"),
    ("scripts/stack_gate.py", "scripts/stack_gate.py", "copy"),
    (
        "templates/github/workflows/stack-governance-contract.yml",
        ".github/workflows/stack-governance-contract.yml",
        "copy",
    ),
]

POLICY_FILE = ("docs/stack-policy.md", "docs/stack-policy.md", "copy")

TEMPLATES: list[tuple[str, dict, str]] = [
    ("docs/stack-advisory.json", EMPTY_ADVISORY, "ensure"),
    ("docs/stack-requirements.json", EMPTY_REQUIREMENTS, "ensure"),
]

REQUIRED_BUNDLE = [SKILL_ROOT / rel for rel, _, _ in LAYOUT] + [SKILL_ROOT / POLICY_FILE[0]]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--source",
        default=None,
        help=f"Reference tree with toolchain (default: bundled skill root: {SKILL_ROOT})",
    )
    parser.add_argument("--target", required=True, help="Repo where the toolchain should be installed")
    parser.add_argument("--dry-run", action="store_true", help="Show actions without writing")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files in the target")
    parser.add_argument(
        "--include-policy",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Also copy docs/stack-policy.md (default true)",
    )
    parser.add_argument(
        "--with-ci",
        action="store_true",
        help="Append a preflight step to .github/workflows/ci.yml if present",
    )
    parser.add_argument(
        "--install-ci-workflow",
        action="store_true",
        help="Copy templates/github/workflows/stack-governance-contract.yml into the target repo",
    )
    parser.add_argument(
        "--install-cursor-hooks",
        action="store_true",
        help="Install .cursor/hooks for automatic Context7 log (P4B); see references/cursor-hooks-c7-log.md",
    )
    return parser.parse_args(argv)


def log(action: str, path: Path, dry_run: bool) -> None:
    prefix = "[dry-run] " if dry_run else "[ok] "
    print(f"{prefix}{action}: {path}")


def copy_file(src: Path, dst: Path, force: bool, dry_run: bool) -> str:
    if not src.is_file():
        return f"missing source: {src}"
    if dst.exists() and not force:
        log("skip (exists)", dst, dry_run)
        return ""
    if dry_run:
        log("would copy", dst, True)
        return ""
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    log("copied", dst, False)
    return ""


def ensure_template(dst: Path, payload: dict, dry_run: bool) -> None:
    if dst.exists():
        log("skip template (exists)", dst, dry_run)
        return
    if dry_run:
        log("would create template", dst, True)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    log("created template", dst, False)


CONTRACT_MARKER = "stack-governance contract"
PREFLIGHT_MARKER = "stack-governance preflight"

CONTRACT_STEP = """
      # stack-governance contract
      - name: Python 3.12 (stack contract)
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Stack contract (approved-pins vs manifests)
        run: python3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict
"""

PREFLIGHT_SNIPPET = (
    "\n      - name: stack-governance preflight\n"
    "        env:\n          CHECK_ENV_CI: \"1\"\n"
    "        run: ./scripts/check-env.sh --strict -y\n"
)


def _insert_after_checkout(text: str, snippet: str) -> str:
    """Insert snippet after each checkout step in jobs that lack stack_contract."""
    if "stack_contract.py" in text:
        return text
    out: list[str] = []
    lines = text.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        out.append(lines[i])
        if "uses: actions/checkout" in lines[i]:
            j = i + 1
            while j < len(lines) and lines[j].startswith("        "):
                out.append(lines[j])
                j += 1
            window = "".join(lines[j : j + 40])
            if "stack_contract.py" not in window:
                out.append(snippet)
            i = j
            continue
        i += 1
    return "".join(out)


def append_ci_step(target: Path, dry_run: bool) -> None:
    ci = target / ".github" / "workflows" / "ci.yml"
    if not ci.is_file():
        log("skip (no ci.yml)", ci, dry_run)
        return
    text = ci.read_text(encoding="utf-8")
    changed = False

    if CONTRACT_MARKER not in text and "stack_contract.py" not in text:
        new_text = _insert_after_checkout(text, CONTRACT_STEP)
        if new_text != text:
            text = new_text
            changed = True
            if dry_run:
                log("would insert stack contract step(s)", ci, True)
            else:
                log("inserted stack contract step(s)", ci, False)

    if PREFLIGHT_MARKER not in text:
        if dry_run:
            log("would append preflight step", ci, True)
        else:
            text = text + PREFLIGHT_SNIPPET
            changed = True
            log("appended preflight step", ci, False)
    elif not changed:
        log("skip (ci already wired)", ci, dry_run)
        return

    if changed and not dry_run:
        ci.write_text(text, encoding="utf-8")


def collect_layout(include_policy: bool) -> Iterable[tuple[str, str, str]]:
    yield from LAYOUT
    if include_policy:
        yield POLICY_FILE


def validate_bundle(source: Path) -> list[str]:
    missing = []
    for path in REQUIRED_BUNDLE:
        if not path.is_file():
            missing.append(str(path))
    return missing


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source = Path(args.source).resolve() if args.source else SKILL_ROOT
    target = Path(args.target).resolve()

    if not source.is_dir():
        print(f"error: source does not exist: {source}", file=sys.stderr)
        return 2
    if not target.is_dir():
        print(f"error: target repo does not exist: {target}", file=sys.stderr)
        return 2
    if source == target:
        print("error: source and target must be different", file=sys.stderr)
        return 2

    if source == SKILL_ROOT:
        missing = validate_bundle(source)
        if missing:
            print("error: skill bundle incomplete. Missing files:", file=sys.stderr)
            for m in missing:
                print(f"  - {m}", file=sys.stderr)
            return 2
        print(f"Using bundled toolchain from: {source}")

    errors: list[str] = []
    for src_rel, dst_rel, _kind in collect_layout(args.include_policy):
        err = copy_file(source / src_rel, target / dst_rel, args.force, args.dry_run)
        if err:
            errors.append(err)

    for tpl_rel, payload, _kind in TEMPLATES:
        ensure_template(target / tpl_rel, payload, args.dry_run)

    if args.with_ci:
        append_ci_step(target, args.dry_run)

    if args.install_ci_workflow:
        wf_src = source / "templates/github/workflows/stack-governance-contract.yml"
        wf_dst = target / ".github/workflows/stack-governance-contract.yml"
        err = copy_file(wf_src, wf_dst, args.force, args.dry_run)
        if err:
            errors.append(err)

    if args.install_cursor_hooks:
        hook_src = source / "templates/hooks/after-mcp-context7-log.py"
        hook_dst = target / ".cursor/hooks/after-mcp-context7-log.py"
        err = copy_file(hook_src, hook_dst, args.force, args.dry_run)
        if err:
            errors.append(err)
        hooks_dst = target / ".cursor/hooks.json"
        hooks_src = source / "templates/hooks/hooks.stack-governance.example.json"
        if hooks_dst.exists() and not args.force:
            log("skip hooks.json (exists; merge manually or --force)", hooks_dst, args.dry_run)
        else:
            err = copy_file(hooks_src, hooks_dst, True, args.dry_run)
            if err:
                errors.append(err)

    if errors:
        print("\nWarnings:")
        for err in errors:
            print(f"  - {err}")
        print("\nReview the warnings above. The toolchain may be partial.")

    print("\nNext steps:")
    print("  1. Edit docs/stack-requirements.json for your feature.")
    print("  2. Run discovery: python scripts/lib/stack_check.py (see docs/stack-policy.md).")
    print("  3. Refresh docs/stack-advisory.json via stack-governance S4 (Context7).")
    print("  4. Preflight: ./scripts/check-env.sh -y  (Windows: check-env.ps1 -Yes)")
    print("  5. Optional: copy templates/stack-governance-gate.mdc -> .cursor/rules/")
    print("  6. After stack approved: py -3 scripts/stack_close.py --repo <path> --pins docs/approved-pins.json")
    if args.install_cursor_hooks:
        print("  7. Reload Cursor after installing .cursor/hooks.json (Context7 auto-log).")

    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
