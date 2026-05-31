# Context7 budget and audit depth

> Operational rules for the hard MCP limit: **max 3 `resolve-library-id` + 3 `query-docs` per user message** (Context7 server descriptor). The skill stays honest (G4) while covering stacks larger than six pieces.

## Audit depth modes

Pick one mode at Phase 0 and state it in the output header.

| Mode | When | Context7 | Registry (`npm view` / `pip index`) | Turns |
|------|------|----------|--------------------------------------|-------|
| **lite** | Single-library question, or user asks "quick check" | Up to 6 calls on highest-risk pieces only | Optional for pins | 1 |
| **standard** | Pin-set JSON (3–15 deps), mega-spec stack section, MODE A add-feature | 6 calls/turn on **tier 1**; tier 2 next turn | **Required** for standard-tier pins in same turn | 1–3 |
| **full** | MODE B greenfield B5, shape with 8+ pieces | 6 calls/turn until shape covered or user stops | Only for version existence checks | 2+ |

**Gate rule (G-STACK-GATE):** In `standard` or `full`, do not create or modify `package.json`, `pyproject.toml`, lockfiles, or run scaffold/install until the user writes **`stack approved`** or explicitly overrides with **`stack approved with risks`**.

If tier-1 pieces remain `pending` only because of C7 budget, say so and offer turn 2 — do not mark them `resolved`.

## C7 turn planner (P4C — run before S1)

When the pin-set or shape has **≥4 technologies**, Shell first:

```bash
py -3 scripts/lib/stack_c7_planner.py plan --repo <path> --from-requirements
# or: --packages next,stripe,@medusajs/medusa
```

Writes `docs/stack-c7-plan.json` and prints how many user turns you need. **Do not** spend C7 on packages scheduled for turn 2+. Tier-3 pins: run the printed `registry-cmd` in one Shell (P-EXEC).

On **`continuar stack`**: `stack_c7_planner.py briefing` + `stack_c7_state.py briefing`.

## Priority tiers (per turn)

Spend the 6 Context7 calls in this order. Stop when budget is exhausted; list remainder as `pending (C7 budget — turn N+1)`.

### Tier 1 — always C7 first (migration / money / auth / AI)

- LLM SDKs, Vercel AI SDK, provider SDKs (`@anthropic-ai/sdk`, `openai`, etc.)
- Payment, billing, identity, KYC SDKs
- Auth libraries and session middleware
- Anything the spec's **code samples** import (snippets can be stale vs pins)

### Tier 2 — C7 if budget remains

- Web framework major (Next, FastAPI, Django, etc.)
- ORM, DB drivers with breaking majors
- Commerce headless (Medusa, Shopify API, etc.) when named in requirements but absent from manifests

### Tier 3 — registry only (same turn, no C7)

- React, TypeScript, Tailwind, Zustand, lodash-style utilities
- DevDependencies (eslint, prettier) unless user asked to upgrade them

Use Shell, cite command and output (P-EXEC):

```bash
npm view <pkg>@<version> version 2>/dev/null || npm view <pkg> version
```

Registry confirms **existence** of a pin; it does **not** prove API compatibility. Status column: `registry` (not `resolved`).

### Tier 4 — manual / G9

- Model IDs in prose (`claude-3-5-sonnet-…`), regional APIs, private packages
- One C7 query can bundle: `"current model IDs and streaming API for <provider> SDK <version>"`

## Saving resolve calls

- Reuse `library_id` from `docs/stack-advisory.json` or a prior turn in the same thread — skip `resolve-library-id` when ID is known.
- Combine concerns in one `query-docs` query (migration + streaming + recommended major).
- Do not re-resolve the same library in turn 2 unless the user changed the pin.

## Multi-turn protocol

End turn 1 with a block when `pending` count > 0 due to budget:

```
[C7-BUDGET] Context7 limit: 3 resolve + 3 query per message.
Verified this turn: <list>
Pending (reply "continuar stack" or send turn 2): <list>
Registry-only this turn: <list>
```

Turn 2: user says **`continuar stack`** → spend next 6 calls on pending tier-1/2 only; update table; repeat until no tier-1/2 pending or user approves.

## Evidence columns (summary table)

| Context7 status | Meaning |
|-----------------|--------|
| `resolved` | `query-docs` this turn (or same thread turn with cited evidence) + `library_id` |
| `registry` | `npm view` / `pip index` only — pin exists |
| `pending` | Not verified this turn; needs C7 or user decision |
| `unverified` | G9 fired |
| `manual` | Provider/model/docs URL; no library_id |

Never use `resolved` for `registry`-only rows (G4).

## Mega-spec and pinned JSON

When the user pastes a long product spec with a **stack / dependencies section**:

1. Phase 0: MODE B or HYBRID; depth **`standard`** (not lite unless user explicitly asks one screen).
2. Read pins from the spec; do not implement product sections in the same turn as the audit.
3. Turn 1 C7: tier 1 + tier 2 (budget permitting).
4. Shell: tier 3 pins in one batch.
5. Cross-check spec **code samples** vs C7 for tier-1 (LEGACY / breaking API).
6. G-STACK-GATE until `stack approved`.

Lite mode is inappropriate when the pin-set has >3 tier-1 packages or AI SDK + spec snippets coexist.
