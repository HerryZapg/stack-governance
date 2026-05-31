# Authoring decisions

Reasoning behind non-obvious choices in `SKILL.md`. Future maintainers should read this before reverting any of these.

## 1. `disable-model-invocation` is intentionally not declared

Cursor defaults to auto-invocation when the field is absent. We rely on that.

Reason: this skill's entire value proposition is to fire ambient — when the user says "let's deploy", "I'll add Redis", or "what do I need on a fresh machine" — without the user ever naming the skill. Declaring `disable-model-invocation: true` would force explicit invocation and defeat the guardian model. Declaring it `false` adds noise without changing behaviour.

If a future profile turns the global default to opt-in, then add `disable-model-invocation: false` explicitly here.

## 2. Description is "pushy" on purpose

The Anthropic skill-creator guide warns about under-triggering and explicitly recommends a more assertive description ("Make sure to use this skill whenever..."). We follow that advice. The description lists concrete trigger phrases the user is likely to actually type, not just abstract intents.

## 3. Four layers, not three

Earlier drafts had three layers (Discover, Advisory, Preflight). The current shape adds Requirements as Layer 2 because user-feature need and repo-declared deps drift apart fast. Conflating them led to false negatives ("FastAPI is in pyproject.toml so we are fine" — but the new feature wants OAuth, which requires authlib, which is not).

Layer order — Discover, Requirements, Advisory, Preflight — is the order in which they answer disjoint questions, which is also the order in which a human would naturally ask.

## 4. Quick start before the layers

The detailed four-layer body is unavoidable; a busy reader needs a 5-line happy path. The Quick start does not duplicate the layers, it points to them.

## 5. Imperative tone with explanations

Skill-creator guidance: prefer imperative form, but explain the why. We follow that. Each hard rule (never silently downgrade, never `resolved` without `library_id`, never reimplement scripts in prose) carries a one-line rationale, not just an ALL-CAPS NEVER.

## 6. Cross-platform commands

`py -3` is Windows-only. Adding `python3` and `uv run` alternatives next to it costs ~3 chars per layer and prevents the skill from failing in WSL, Linux CI, or macOS.

## 7. Sample interaction in SKILL.md, not in references

Trigger accuracy benefits from concrete dialogue examples. Keeping it in SKILL.md (not buried in references/) ensures the example is loaded into context whenever the skill fires, which is exactly when it is needed for grounding.

## 8. Report table is conditional

The wrap-up table (Technology | In requirement? | In repo? | Context7 | Action) is mandatory only when ≥3 technologies are involved. For single-technology questions the table adds noise; the agent should answer in prose.

## 9. references/ split rationale

| File | Rationale for separation |
|------|--------------------------|
| `manifests-checklist.md` | Long table; consulted only during Layer 1; no value to load every time the skill fires. |
| `context7-status.md` | Schema-level reference; consulted during Layer 3 only. |
| `scaffold-new-repo.md` | Only relevant when porting; vast majority of invocations skip it. |
| `authoring-decisions.md` | This file — internal, never needed at runtime. |

## 10. Workspace location

Eval runs and iterations live in `~/.cursor/skills/stack-governance-workspace/` as a sibling of the skill, per Anthropic's skill-creator convention. Storing them inside the skill directory would cause them to get packaged into the `.skill` artifact, which is wrong.

## 11. v3.1 — Phase 0 + MODE A/B instead of four layers only

v2 assumed every invocation had a repo and ran Discover → Requirements → Advisory → Preflight. Greenfield prompts ("quiero crear un SaaS") collapsed because there were no manifests. v3.1 adds Phase 0 classification first:

- **MODE A** — existing repo (phases A1–A7 in `existing-repo-flow.md`).
- **MODE B** — greenfield (phases B1–B8 in `greenfield-flow.md`).
- **MODE HYBRID** — partial repo (A on what exists, B on what's missing).

The four-layer mental model still applies inside MODE A when the repo ships the reference scripts; the skill maps them to A1/A4/A5/A6 rather than renaming the scripts.

## 12. Dynamic-first — no static product lists on disk

Lists like `legacy-stack.json` or architecture templates naming "use Stripe + BullMQ" age within months. v3.1 deletes those and replaces them with:

- `architecture-shapes/*.md` — **what problems** each product type needs (idempotency, tenants, vector DB), not which vendor.
- Context7 in the turn — **which product and version** right now.

Rule **P-DYN**: a specific product name appears only after Context7 returned it this turn, or it is tagged `unverified` / `pending`.

## 13. G9 + G9-DISCOVER (MCP coverage)

When Context7 fails for a piece (no resolve, empty docs, false match, stale docs), v3.1 does not invent and does not silently skip. It emits `[MCP-COVERAGE]`, runs meta-queries in Context7 for an MCP that might cover the gap (`"MCP server for <X>"`), and asks the user (a) manual verify, (b) substitute with C7-verified alternative, (c) install discovered MCP, (d) accept risk. Full protocol: `references/mcp-coverage.md`.

This was a user requirement: Context7 is crucial but not exhaustive; the skill must alert when coverage is insufficient.

## 14. iteration-2 eval benchmark (2026-05-24)

Five evals, with-skill v3 vs old_skill v2 snapshot: **100% vs 68%** pass rate on assertions (+32 pp). Largest gains on greenfield (eval 4 SaaS +62.5 pp, eval 5 RAG/RENIEC G9 +66.7 pp). Viewer: `stack-governance-workspace/iteration-2/review.html`.

## 15. Strategy 6 — Cursor rule + C7 budget (2026-05-24)

**Problem:** Evals pass when the skill is forced, but mega-specs with "implement now" skip the skill and exhaust Context7 in one turn with fake `npm ✓` rows.

**Response:**

- `references/context7-budget.md` — tiers, `lite|standard|full`, multi-turn `continuar stack`, `registry` vs `resolved`.
- `G-STACK-GATE` / `G-C7-BUDGET` in SKILL.md — executable gates, not narrative.
- `templates/stack-governance-gate.mdc` — copy into `.cursor/rules/` for ambient enforcement (Strategy 6).
- `references/cursor-rules-install.md` — how to install without duplicating the whole skill in every repo.

**Why not a wrapper MCP:** Same API rate limits, high maintenance; multi-turn + registry checks + repo rule gives most of the benefit.

## 16. "When NOT to run" section

Prevents the skill from blocking pure UX/product edits and avoids re-auditing after explicit `stack approved` in the same thread.

## 17. v3.3 — One skill, not a scattered stack (user feedback)

Earlier docs listed: `.mdc`, `continuar stack`, `stack approved`, pm toolchain, Vercel skill, Dependabot as separate steps — that felt like six products and weakened perceived utility.

**Design fix:**

- **`references/full-pipeline.md`** — S0–S6 lifecycle inside one skill name.
- **Global by default** — `~/.cursor/skills/stack-governance/`; any workspace path (G5); pm/pm is a reference implementation, not a requirement.
- **`.mdc`** — optional under-trigger amplifier only; same rules as G-STACK-GATE in SKILL.md.
- **Framework / Dependabot** — S6 handoff checklist only; never "install another skill first" for stack audit.

**Hard limit that stays visible:** Context7 3+3 per user message → S2 `continuar stack` is still the same skill, not a second skill.

## 18. v3.4 — Bundled toolchain + anti-Kōdo evals + trigger alignment (2026-05-24)

**Problems (5-agent brutal review):**

1. Replication ~5.5/10 — `scaffold_repo.py` required an external pm repo as `--source`.
2. Eval 100% with `@` did not predict ambient mega-spec behavior (~14% gate without skill).
3. Skill `description` listed `implement now` / `ejecuta` — router competed with G-STACK-GATE.

**Response:**

- Ship `scripts/lib/`, wrappers, `docs/stack-policy.md`, JSON templates inside the skill; `--source` defaults to skill root.
- `scripts/install_toolchain.{ps1,sh}` for one-command repo install + optional gate copy.
- Eval **7** (ambient, no `@`, no `.mdc`) and **8** (gate `.mdc` only) — see `evals/eval-anti-kodo.md`.
- Remove `implement now` / `ejecuta` from `description`; document in `references/triggering.md`.
- Mega-spec implementation after S3 still uses `@stack-governance` or gate rule — not description auto-trigger on "EJECUTA".

## 19. v3.5 — G-STACK-CLOSE + stack_close.py (2026-05-24)

**Problem:** Pipeline stopped at S2; `stack approved` did not trigger S4–S6 in practice.

**Response:**

- **G-STACK-CLOSE** — same turn as approval; mandatory `stack_close.py` + S6 bootstrap.
- `scripts/stack_close.py` — verifiable persist + `stack_check -y --write-discovery` + `check-env`.
- `templates/docs/STACK_EPIC_START.md` + `approved-pins.example.json` — activation + S4 input.
- Gate `.mdc` post-approval section; eval 9 `stack-close-after-approval`.
