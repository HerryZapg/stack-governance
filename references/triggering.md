# Triggering — description vs gate vs @mention

> Prevents the router from treating "EJECUTA AHORA" as "skip stack audit and scaffold".

## Three ways to activate governance

| Mechanism | When | Effect |
|-----------|------|--------|
| **Auto-trigger** (skill `description`) | User asks stack/dev/greenfield/audit/banners | Full pipeline S0–S6 when Cursor loads the skill |
| **`@stack-governance`** | User names the skill | Same pipeline; use when auto-trigger fails |
| **`.cursor/rules/stack-governance-gate.mdc`** | `alwaysApply: true` in project | G-STACK-GATE on mega-spec / scaffold intents **without** `@` |

## What is NOT a trigger to skip the gate

These phrases appear in mega-specs but mean **implement the product**, not **skip stack audit**:

- "EJECUTA AHORA"
- "implement now"
- "build the full storefront"
- "do not ask questions"

When the skill fires on such a prompt (or the gate rule is present), turn 1 is **S1 audit only** — no `package.json`, no app routes until `stack approved`.

## Description wording (v3.4+)

The skill `description` intentionally **does not** list `implement now` / `ejecuta` as primary triggers.

It instead triggers on:

- Stack audit intents: `audit dependencies`, `stack`, pin-set JSON, mega-spec **stack section**
- Dev/preflight: `npm run dev`, `check-env`, yellow banners
- Greenfield stack choice: "what stack should I use", new feature needing new tech

For mega-spec product implementation after audit: user sends **`stack approved`** or uses **`@stack-governance`** for S4–S6.

## Recommended project setup (production)

1. Global skill at `~/.cursor/skills/stack-governance/` (bundled toolchain inside).
2. Per repo: `install_toolchain.sh <repo> --install-gate` once.
3. First epic message: paste block from `docs/STACK_EPIC_START.md` (scaffold copies template).
4. After audit: `stack approved` triggers **G-STACK-CLOSE** — agent runs `stack_close.py` same turn (`references/stack-close.md`).

## Eval: anti-Kōdo

See `evals/eval-anti-kodo.md` — measures ambient behavior without `@` (with and without gate rule).
