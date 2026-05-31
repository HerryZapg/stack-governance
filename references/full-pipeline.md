# Full pipeline — one skill (`stack-governance`)

> **Global skill path:** `~/.cursor/skills/stack-governance/` — applies to **any** Cursor workspace and repo path the user binds (G5). You do not need a second skill, a repo-specific skill stub, or a checklist of external tools for stack governance.

## What is NOT a separate product

| Item | Role |
|------|------|
| **`stack-governance` (this skill)** | Single orchestrator: audit, gate, multi-turn C7, approval, persist, preflight, handoff |
| **`stack-governance-gate.mdc`** | Optional **reminder** in `.cursor/rules/` when mega-specs under-trigger without `@` (see `references/triggering.md`). Duplicates G-STACK-GATE |
| **Bundled toolchain** | `scripts/lib/`, `scaffold_repo.py`, `install_toolchain.*` — copy into any repo without pm as source |
| **Context7 MCP** | Tool the skill calls (already in Cursor MCP config) — not a parallel workflow |
| **Framework skills** (e.g. Vercel Next) | Optional **after** phase HANDOFF — implementation quality, not stack truth |
| **Dependabot / `npm audit`** | Optional **after** `package.json` exists — CVE continuity, not LEGACY/spec gaps |

## Lifecycle (agent runs these phases in order)

```
S0 CLASSIFY → S1 AUDIT → [S2 CONTINUE]* → S3 APPROVE → S4 PERSIST → S5 PREFLIGHT → S6 HANDOFF
                              ↑ user: "continuar stack" (only if [C7-BUDGET])
```

### S0 — Classify (Phase 0)

- Print `MODE = A | B | HYBRID` and `audit depth = lite | standard | full`.
- Bind workspace root or ask path once (G5).
- Mega-spec + pins → **standard**; do not default to lite.

### S1 — Audit (MODE A1–A5 / B1–B6 / HYBRID)

- Context7 tier-1/2 (6 calls max per **user message** — see `context7-budget.md`).
- Registry checks (`npm view` / `pip index`) for stable pins same turn.
- Table with evidence: `resolved` | `registry` | `pending` | `unverified`.
- `[LEGACY]`, `[REQUIREMENTS GAP]`, `[MCP-COVERAGE]` as needed.
- **G-STACK-GATE:** no `package.json`, no scaffold, no app code.

**End S1 with exactly one control block:**

```markdown
## Siguiente paso (stack-governance)
- Si hay pending por cupo C7 → envía: **continuar stack**
- Si el audit te basta → envía: **stack approved** o **stack approved with risks: …**
- No implemento hasta una de esas frases.
```

### S2 — Continue (same skill, new user message)

Triggered only when user sends **`continuar stack`** (or **`continuar stack: medusa, openai`** to narrow).

1. Run `py -3 scripts/lib/stack_c7_state.py briefing` (or Read `docs/stack-c7-state.json`).
2. Spend the next 6 C7 calls on **pending tier-1/2** from that briefing — reuse `library_id` from `verified`.
3. Update state: `stack_c7_state.py record --turn N` with new verified + smaller pending.
4. Merge into the same summary table; repeat control block until no tier-1/2 pending or user approves.

See `references/continuar-stack.md`.

### S3 — Approve (user message) → triggers G-STACK-CLOSE

User sends **`stack approved`** or **`stack approved with risks: …`** (name option A/B/C if offered).

- Freeze the approved table as **ground truth**.
- Write `docs/approved-pins.json` with `pins`, `evidence`, and `library_ids` for every `evidence: resolved` (P4A).
- Agent runs mechanical check (P-EXEC):

```powershell
py -3 scripts/lib/stack_audit_validate.py --repo <path> --phase post-close --strict
```

- **Do not end the turn here.** Immediately run S4–S6 (same message handling).

### S4–S5 — Persist + preflight (executable)

On the **bound repo path**:

1. Write `docs/approved-pins.json` (see `templates/docs/approved-pins.example.json`).
2. Shell:

```bash
python ~/.cursor/skills/stack-governance/scripts/stack_close.py \
  --repo <absolute-path> \
  --pins docs/approved-pins.json \
  --scaffold-if-missing
```

3. Paste the script output block **## Stack cerrado (S4–S6 checklist)** into the reply (P-EXEC).

Details: `references/stack-close.md`. The script updates `stack-advisory.json`, `stack-requirements.json`, runs `stack_check.py -y --write-discovery`, `stack_contract.py` (S4d), and `check-env.*` when present.

### S4d — Contract (same turn as S4–S5, or post-install)

- `stack_close.py` runs `stack_contract.py` when possible (pending/MISSING ok before manifests exist).
- **After** `npm install` / `mvn`, agent or user re-runs from repo root:

```powershell
py -3 scripts/lib/stack_contract.py
```

Exit **1** on DRIFT only. Not a Context7 re-audit. See `references/contract-check.md`.

### S6 — Handoff (agent prose, same turn)

After S4–S5:

1. **Numbered bootstrap plan** — approved pins, env vars, scaffold order (no full app yet unless step 1 is `npx create-next-app`).
2. **Implementation** — proceed if user asked to build; else: *"Stack cerrado. Listo para implementar Kōdo V5 / usar skill de framework."*
3. **Post-bootstrap** — `stack_contract.py` after deps installed; Dependabot / `npm audit` when manifests exist; re-run governance on major bumps (not on every feature prompt).

## User phrases (only three to remember)

| Phrase | Phase |
|--------|-------|
| *(initial prompt + mega-spec)* | S0–S1 |
| `continuar stack` | S2 |
| `stack approved` / `stack approved with risks: …` | S3 → S4–S6 |

Optional: `@stack-governance` on message 1 if auto-trigger failed — still the **same** pipeline.

## What the Kōdo test proved

Using only `@stack-governance` completed **S0–S1** well. Full production utility requires the user (or agent after approval) to continue **S2–S6 in the same thread** — not different products.

## Activation template (v3.5)

Copy `templates/docs/STACK_EPIC_START.md` to `docs/STACK_EPIC_START.md` on scaffold, or paste its block as the first chat message. Use with `install_toolchain -InstallGate`.

## Install toolchain into a repo (v3.4)

```bash
python ~/.cursor/skills/stack-governance/scripts/scaffold_repo.py --target /path/to/repo
# or
~/.cursor/skills/stack-governance/scripts/install_toolchain.sh /path/to/repo --install-gate
```

Details: `references/scaffold-new-repo.md`.

## Limits (honest, cannot merge into one message)

- **6 Context7 calls per user message** — S2 exists for that reason; the skill owns it, not a "second skill".
- **Framework coding depth** — after HANDOFF, a framework skill is optional acceleration, not a replacement for S1–S3.
- **CVE bots** — external CI; skill reminds at S6, does not configure GitHub for you unless asked.
