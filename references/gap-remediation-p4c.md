# P4C — Benchmark 9/10 (C7, close/S6, mid-MVP deps)

Targets the three blockers that cap disciplined ritual at ~7.5–8/10:

| Blocker | P4C mechanism | Acceptance |
|---------|---------------|------------|
| **C7 cupo 6/msg** | `stack_c7_planner.py` — tier sort, turn plan, registry batch one-liner | Agent runs `plan` at S1; ≤3 C7 turns for 15-pin commerce set |
| **Agent skips close/S6** | `stack_close.py` writes `stack-close-report.json` + `STACK_S6_BOOTSTRAP.md`; `stack_gate` verifies report | `check-env` fails if approved but no valid close report (strict) |
| **Deps mid-MVP sin re-aprobar** | `stack_unapproved.py` + `stack_contract --block-unapproved` in `check-env` | `npm install foo` → `dev.ps1` / check-env exit 1 UNAPPROVED |

## Ritual delta (user unchanged)

0. `install_toolchain -InstallGate` (use `-Force` on skill upgrade)
1. `@stack-governance` + spec → **Shell** `stack_c7_planner.py plan --from-requirements` (or `--pins`)
2. `continuar stack` (planner says how many turns left)
3. `stack approved` → validate + **stack_close** (same turn) → paste checklist + S6 file
4. `REALIZAR EL MVP` — only steps in `docs/STACK_S6_BOOTSTRAP.md`
5. Every `check-env` / `dev.ps1`: contract strict + block unapproved

## New rules (SKILL.md)

- **G-C7-PLAN** — Before spending C7 in S1, run planner; paste turn plan; batch tier-3 via `registry-batch-cmd`.
- **G-CLOSE-VERIFY** — After `stack_close`, `docs/stack-close-report.json` must exist with `audit_exit`/`contract_exit` 0.
- **G-UNAPPROVED** — No new manifest dependency without updating `approved-pins` + re-close; enforced by contract/check-env.

## Env vars

| Variable | Default when `approved-pins.json` exists | Effect |
|----------|------------------------------------------|--------|
| `STACK_BLOCK_UNAPPROVED` | `1` (set `0` to disable) | `stack_contract --block-unapproved` |
| `STACK_POST_CLOSE_VERIFY` | `1` | `stack_gate` requires valid `stack-close-report.json` |
| `STACK_AUDIT_STRICT` | `1` in CI | audit validate strict |

## Scripts

| Script | Role |
|--------|------|
| `scripts/lib/stack_c7_planner.py` | `plan`, `briefing`, `registry-cmd` |
| `scripts/lib/stack_unapproved.py` | `check` — deps in manifests not in approved |
| `scripts/stack_close.py` | + close report, S6 bootstrap, unapproved post-contract |
| `scripts/stack_gate.py` | + close report verify |

## Evals / mechanical

- Eval 18: c7-planner turn estimate for commerce pin-set
- Eval 19: unapproved dep blocks check-env
- Eval 20: missing close report fails gate
- `contract_fixtures/run_p4c_smoke.py` in `run_mechanical_evals.py`

## Score target

| Dimension | Pre-P4C | Post-P4C (disciplined ritual) |
|-----------|---------|-------------------------------|
| C7 efficiency | 7.5 | **9** (planned turns, no wasted resolve) |
| Close/S6 mechanical | 7 | **9** (report + S6 on disk, gate verify) |
| Mid-MVP drift | 6 | **9** (unapproved blocked at dev) |
| **Global** | **7.7** | **~9** |
