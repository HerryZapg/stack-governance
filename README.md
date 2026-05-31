# stack-governance

Cursor Agent Skill — global stack guardian for any workspace. Audits dependencies and versions via Context7 before scaffolding; enforces `stack approved` gate; ships a Python toolchain for contract checks and CI.

## Install as Cursor skill

```bash
git clone https://github.com/HerryZapg/stack-governance.git ~/.cursor/skills/stack-governance
```

Windows (PowerShell):

```powershell
git clone https://github.com/HerryZapg/stack-governance.git "$env:USERPROFILE\.cursor\skills\stack-governance"
```

Or via the skills CLI:

```bash
npx skills add HerryZapg/stack-governance
```

## Use in Cursor

1. Open any project in Cursor.
2. Mention `@stack-governance` or describe a stack / greenfield / dependency question.
3. After the audit table: `stack approved` (or `stack approved with risks: …`).
4. Agent runs S4–S6 (requirements, preflight, implement).

Full pipeline: [`references/full-pipeline.md`](references/full-pipeline.md)  
Minimal ritual: [`references/minimal-ritual.md`](references/minimal-ritual.md)

## Install toolchain into a project repo

Copies `scripts/lib/stack_*.py`, docs templates, optional CI workflow and Cursor gate rule into your application repository.

```powershell
& "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\install_toolchain.ps1" `
  -Target "D:\path\to\your-repo" -InstallGate -InstallCiWorkflow -Force
```

```bash
~/.cursor/skills/stack-governance/scripts/install_toolchain.sh /path/to/your-repo \
  --install-gate --install-ci-workflow --force
```

## Verify locally

Requires Python 3.12+.

```bash
python scripts/run_mechanical_evals.py
```

## Structure

| Path | Purpose |
|------|---------|
| `SKILL.md` | Skill definition (Cursor reads this) |
| `references/` | Pipeline, triggering, Context7 budget, gap remediation |
| `scripts/` | Contract, audit, scaffold, install helpers |
| `templates/` | Examples for consumer repos (CI, hooks, docs, gate rule) |
| `evals/` | Mechanical eval definitions |

## License

MIT — see [LICENSE](LICENSE).
