# Scaffold stack-governance into another repository

Use this when the user wants the same guardian flow in a repo that does not yet have `scripts/lib/stack_*.py` or the `docs/stack-*.json` files.

The skill **bundles** the reference toolchain — you do not need the pm MVP repo as `--source`.

## Scripted path (preferred)

```bash
# From any directory — source defaults to the skill root
python ~/.cursor/skills/stack-governance/scripts/scaffold_repo.py --target <path-to-repo>

# Or use the install helper from the skill directory
./scripts/install_toolchain.sh /path/to/repo --install-gate
```

Windows:

```powershell
.\scripts\install_toolchain.ps1 -Target D:\path\to\repo -InstallGate
```

Optional flags for `scaffold_repo.py`:

| Flag | Effect |
|------|--------|
| `--dry-run` | Show what would be copied without writing |
| `--force` | Overwrite existing files in the target |
| `--include-policy` / `--no-include-policy` | Copy `docs/stack-policy.md` (default on) |
| `--with-ci` | Append preflight step to `.github/workflows/ci.yml` if present |
| `--source <path>` | Override bundled skill root (advanced; e.g. forked toolchain) |

The script copies:

| Source (skill bundle) | Target |
|------------------------|--------|
| `scripts/lib/stack_*.py` | `scripts/lib/` |
| `scripts/check-env.{ps1,sh}` | `scripts/` |
| `scripts/stack-requirements.{ps1,sh}` | `scripts/` |
| `scripts/stack_close.py` | `scripts/` |
| `scripts/scaffold_repo.py` | `scripts/` (re-scaffold / `--force` from repo) |
| `scripts/lib/contract_fixtures/*` | `scripts/lib/contract_fixtures/` |
| `docs/stack-policy.md` | `docs/` (if --include-policy) |
| `templates/docs/stack-requirements.example.json` | `docs/stack-requirements.example.json` |
| `templates/docs/stack-advisory.example.json` | `docs/stack-advisory.example.json` |
| `templates/docs/approved-pins.example.json` | `docs/approved-pins.example.json` |
| `templates/docs/STACK_EPIC_START.md` | `docs/STACK_EPIC_START.md` |

Empty templates created only if missing:

```json
// docs/stack-advisory.json
{ "schema_version": 3, "last_reviewed": null, "context7_overrides": {} }
```

```json
// docs/stack-requirements.json
{ "schema_version": 1, "feature": "<describe-feature>", "required_technologies": [] }
```

It does **not** touch `pyproject.toml`, `package.json`, or other manifests. Floors come from the target repo as-is.

## Manual path (no scripts)

If the target language stack differs (e.g. Django + Vue instead of FastAPI + Next), do the JSON-only minimum:

1. Create `docs/stack-policy.md` (copy from this skill's `docs/`).
2. Create `docs/stack-advisory.json` and `docs/stack-requirements.json` with the empty schemas above.
3. Add a one-line preflight reminder to the project's dev entry script.

Layers 1–3 work against pure JSON without Python helpers. Layer 4 (machine preflight) is optional until wrappers exist.

## Verification after scaffolding

Ask the agent to run Layer 1 against the new repo and report:

- How many technologies were discovered.
- Which ones are missing from `context7_overrides`.
- Whether `docs/stack-requirements.json` matches the user's intended feature.

If discovery returns zero technologies, manifests were not detected — recheck paths per `references/manifests-checklist.md`.

## Optional gate rule

Copy `templates/stack-governance-gate.mdc` → `<repo>/.cursor/rules/` for mega-spec workstreams where the skill under-triggers without `@`. See `references/triggering.md`.

## Optional pre-commit (post `stack approved`)

```bash
cp scripts/hooks/pre-commit-stack-contract.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

Runs `stack_contract.py --strict` when `docs/approved-pins.json` exists.

## Mechanical evals (skill maintainer)

```bash
python scripts/run_mechanical_evals.py
```

## CI: require approved pins

Set `STACK_REQUIRE_APPROVED=1` (or `check-env --require-approved` when supported) so CI fails if `docs/approved-pins.json` is missing after governance is mandatory.
