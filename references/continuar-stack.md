# continuar stack — multi-turn audit (S2)

`continuar stack` is **not** a workaround for a broken skill. It is the designed way to spend **6 Context7 calls per user message** across several turns until tier-1/2 pieces are verified — so the agent can recommend the **best current stack** (the “house with windows”) before any build.

## Philosophy

| Turn | Role |
|------|------|
| **S1** | Architect: C7 on highest-risk pieces + registry on stable pins; freeze what is verified; list what is **pending**. |
| **S2+** | `continuar stack`: next 6 C7 calls on **pending only**; merge into same table; shrink pending. |
| **S3** | `stack approved`: freeze the full table as `approved-pins.json`. |
| **S4–S6** | Build to plan; `stack_contract --strict` checks manifests match pins. |

Each `continuar stack` turn **adds verified evidence**, not a new audit from scratch.

## Persistent handoff: `docs/stack-c7-state.json`

At end of S1 (when emitting `[C7-BUDGET]`), the agent **writes or updates** `docs/stack-c7-state.json` (see `templates/docs/stack-c7-state.example.json`).

Fields:

- `verified` — packages with `resolved` + `library_id` (reuse in next turn, skip resolve)
- `registry_only` — pins checked via npm/pip only
- `pending_tier1` / `pending_tier2` — next C7 targets with short `reason`
- `snippet_flags` — LEGACY / GAP from spec samples

### Shell helpers (P-EXEC)

Record after S1/S2:

```powershell
py -3 scripts/lib/stack_c7_state.py record --turn 1 `
  --feature "Kodo V5 storefront" --mode B --depth standard `
  --verified "ai:resolved:/vercel/ai,@anthropic-ai/sdk:resolved:/anthropics/anthropic-sdk" `
  --registry "next@14.2.15,react@18.3.1" `
  --pending-t1 '"@medusajs/js-sdk:commerce in spec"'
```

(P4A: `resolved` **must** include `library_id` from Context7 `resolve-library-id`, format `pkg:resolved:/org/lib`.)

After each Context7 call (P4B — G4-LOG):

```powershell
py -3 scripts/lib/stack_c7_log.py append --package fastapi --tool query-docs --library-id /fastapi/fastapi
```

(Quote scoped npm packages in PowerShell so `@` is not stripped.)

User sends **`continuar stack`** → agent runs **before** new C7 calls:

```powershell
py -3 scripts/lib/stack_c7_state.py briefing
py -3 scripts/lib/stack_c7_state.py validate --phase pre-approve --strict
```

Second command must exit **0** before recommending **stack approved** (G4-MECH).

Paste the **Stack continuar (S2 briefing)** block into the reply, then spend 6 C7 calls on the listed packages only.

Narrow scope: user may send **`continuar stack: medusa, openai`** — only those pending entries.

## Agent rules (S2)

1. Read `docs/stack-c7-state.json` (or run `briefing`).
2. Do **not** re-run full S1; do **not** scaffold.
3. Spend C7 on `pending_tier1` then `pending_tier2`.
4. Update `stack-c7-state.json` with `record --turn 2` (merge verified, shrink pending).
5. End with control block: `continuar stack` again or `stack approved`.

## Link to the “best house”

- **S1–S2 + continuar** = choose and verify the best windows (dynamic, Context7-backed).
- **stack approved** = client accepts the plan.
- **S4–S6 + contract** = build and prove the house matches the plan.

Without `stack-c7-state.json`, each continuar turn risks re-auditing from memory. With it, each turn **inherits** verified library_ids and focused pending work.
