# Installing stack-governance in a project

Two pieces: **toolchain** (scripts + JSON) and **gate rule** (optional, for mega-specs).

## One command (recommended)

From the global skill root:

```bash
~/.cursor/skills/stack-governance/scripts/install_toolchain.sh /path/to/repo --install-gate
```

Windows:

```powershell
& "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\install_toolchain.ps1" `
  -Target "D:\your-repo" -InstallGate
```

This runs `scaffold_repo.py` (bundled `--source` = skill root), copies `stack-governance-gate.mdc` into `.cursor/rules/`, and adds `docs/STACK_EPIC_START.md` + `approved-pins.example.json`.

Manual equivalent:

```bash
python ~/.cursor/skills/stack-governance/scripts/scaffold_repo.py --target /path/to/repo
```

See `references/scaffold-new-repo.md` for flags (`--dry-run`, `--force`, `--with-ci`).

Reload Cursor after installing the gate rule.

## Gate rule only (repo already has scripts)

```bash
mkdir -p /path/to/your-repo/.cursor/rules
cp "$HOME/.cursor/skills/stack-governance/templates/stack-governance-gate.mdc" \
   /path/to/your-repo/.cursor/rules/stack-governance-gate.mdc
```

Windows:

```powershell
New-Item -ItemType Directory -Force -Path "D:\your-repo\.cursor\rules"
Copy-Item "$env:USERPROFILE\.cursor\skills\stack-governance\templates\stack-governance-gate.mdc" `
  "D:\your-repo\.cursor\rules\stack-governance-gate.mdc"
```

## What the gate rule does

| Behavior | Detail |
|----------|--------|
| `alwaysApply: true` | Every chat in that workspace sees the gate |
| Blocks | New/changed manifests, scaffold, `npm install` for greenfield until `stack approved` |
| Allows | Read-only audit, Context7, `npm view`, planning tables |
| Multi-turn | Expects `[C7-BUDGET]` + `continuar stack` when pins exceed C7 quota |

Triggering vs description: `references/triggering.md`.

## Combine with repo rules

If the repo has `scripts/check-env.*` and `docs/stack-*.json`:

1. `stack-governance-gate.mdc` — process (S0–S3 gate).
2. `runtime-and-stack-versions.mdc` — floors + advisory file semantics (optional).

Keep both short; full pipeline is in the global skill `references/full-pipeline.md`.

## When not to install the gate

- Mature repo, governance on demand only — `@stack-governance` per thread.
- User explicitly waives audit — remove the rule file.

## Maintainer

When updating G-STACK-GATE or C7 tiers, align `SKILL.md`, `templates/stack-governance-gate.mdc`, and `references/context7-budget.md`.
