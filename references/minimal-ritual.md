# Minimal ritual (maximum ROI)



**Install once → `@stack-governance` → spec → `stack approved` → `stack_close` → implement → contract `--strict`.**



## ROI-9 checklist (~9/10 when disciplined)

See **`references/gap-remediation-roi9.md`** for the full plan. Short form:

1. `install_toolchain -InstallGate -InstallCiWorkflow -Force`
2. Epic message 1: `docs/STACK_EPIC_START.md` + `@stack-governance`
3. You: `stack approved` (or `with risks`)
4. Agent: `stack_close.py` + `stack_roi_verify.py`
5. CI on manifest PRs; `--allow-theater` forbidden in CI
6. Payments/PII: `docs/COMPLIANCE_PAYMENTS_PII.md` (human only)

## 1. Install (PowerShell, once per repo)



```powershell

cd "D:\path\to\repo"

& "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\install_toolchain.ps1" `

  -Target (Get-Location).Path `

  -InstallGate `

  -InstallCiWorkflow `

  -Force

```



Copies `scripts/stack_close.py`, `scripts/scaffold_repo.py`, and `scripts/lib/*` into the repo.



## 2. First chat message



Copy `docs/STACK_EPIC_START.md` — set `REPO_PATH`, paste **before** the spec.



## 3. After `stack approved` (P4A — evidence on disk)



Write `docs/approved-pins.json` with **`pins`**, **`evidence`**, and **`library_ids`** for every `evidence: resolved` (Context7 path `/org/lib`).

Validate, then close (same turn):



```powershell

py -3 scripts/lib/stack_audit_validate.py --repo (Get-Location) --phase post-close --strict

py -3 scripts/stack_close.py `

  --repo (Get-Location) `

  --pins docs/approved-pins.json `

  --scaffold-if-missing

py -3 scripts/lib/stack_roi_verify.py --repo (Get-Location) --require-s6

```



Before S1 C7 (≥4 packages), plan turns:

```powershell
py -3 scripts/lib/stack_c7_planner.py plan --repo (Get-Location) --from-requirements
```

During S1/S2 (`continuar stack`), persist handoff:



```powershell

py -3 scripts/lib/stack_c7_state.py record --turn 1 `

  --verified "ai:resolved:/vercel/ai" `

  --registry "next@14.2.15"

py -3 scripts/lib/stack_c7_state.py validate --phase pre-approve --strict

```



Fallback (skill global only): `~/.cursor/skills/stack-governance/scripts/stack_close.py`.



## 4. Contract check — **automatic** via check-env



After `stack approved`, `docs/approved-pins.json` exists. Every **`check-env`** / **`dev.ps1`** run also executes:



```text

stack_contract.py --strict --block-unapproved
stack_gate.py (close report verify)

```



| Exit | Meaning |

|------|---------|

| **0** | Pins match manifests (or no approved-pins yet → skipped) |

| **1** | **DRIFT**, **MISSING**, **CONFLICT**, **UNAPPROVED**, or missing **stack-close-report** — build/dev stops |



Manual (same as wired):



```powershell

py -3 scripts/lib/stack_contract.py --strict

npm run stack:contract

```



Pin keys must match manifest names exactly (`java.version`, not `java`). Monorepo: `apps/web:next` for scoped pins.



## What changed (less noise)



- `stack_discover` / `stack_check` / `stack_contract` share **`manifest_index`** (all `package.json`, `pom.xml`, `pyproject.toml`).

- Orphaned advisory warnings reduced (scoped package id alignment).



## Wired (mechanical)



- `scripts/check-env.ps1` and `check-env.sh` call **`stack_audit_validate`** then **`stack_contract --strict`** when approval artifacts exist (P4A + S4d).

- `dev.ps1` → inherits via `check-env -Yes`.

- `stack_close.py` → audit evidence + **STACK_S6_BOOTSTRAP.md** + **stack-close-report.json** + contract strict + block unapproved (P4C).
- `STACK_BLOCK_UNAPPROVED=0` disables mid-MVP guard (not recommended).

- `npm run stack:audit` / `stack:verify` — local checkpoints.



## Included in contract (P0/P1)



- **Semver:** approved `14.2.15` + manifest `^14.2.15` → OK (`version_match.py`).

- **`pyproject.toml`:** Python dependency names in `approved-pins` vs `[project.dependencies]`.

- **CONFLICT:** same npm package, different specs across workspaces → exit 1 unless every pin for that dep is scoped (`apps/a:react`).

- Details: `references/contract-check.md`.



## CI (recommended)



Add to every job that touches dependencies (see `references/gap-remediation-p0.md`):



```yaml

- run: python3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict

```



Or `scaffold_repo.py --with-ci` for preflight + contract markers.


