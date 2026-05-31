---
name: stack-governance
description: |
  GLOBAL stack guardian (~/.cursor/skills/stack-governance) — one skill runs the
  full production pipeline for ANY workspace: Phase 0 (MODE A/B/HYBRID), Context7
  audit with gate (no scaffold until stack approved), continuar stack for C7 budget,
  persist stack-advisory.json, preflight check-env, bootstrap plan, then hand off
  to implementation. Bundled toolchain (scripts/lib, scaffold_repo). Use on dev,
  deploy, greenfield, mega-spec stack section, pin-set JSON, audit dependencies,
  set up project, fresh machine, stack/version questions, add auth/payments/AI,
  or yellow banners — even without naming this skill. Mega-spec product build
  after audit: @stack-governance or .cursor/rules/stack-governance-gate.mdc.
  See references/triggering.md (EJECUTA/implement-now are NOT auto-triggers).
---

# Stack governance

**One global skill, one pipeline.** Install once at `~/.cursor/skills/stack-governance/`; it applies to every project path you open in Cursor (Kōdo, pm, greenfield, monorepo). You do not need a separate repo skill, six tools, or a checklist of other skills for stack truth.

This skill keeps technology choices honest and current. It refuses to recommend libraries, versions, or stacks from training memory; every concrete recommendation is verified against Context7 or marked `pending` / `unverified`.

## Full pipeline (read this first)

Operational map: **`references/full-pipeline.md`**. Phases **S0→S6** in one thread:

| Phase | What happens | User phrase |
|-------|----------------|-------------|
| **S0** | Phase 0: MODE + audit depth | (your first message) |
| **S1** | Audit table, LEGACY/GAP, **no code** | — |
| **S2** | More C7 on pending | `continuar stack` |
| **S3** | Freeze approved stack | `stack approved` or `stack approved with risks: …` |
| **S4** | `stack-requirements.json` + `stack-advisory.json` (any repo) | (after S3) |
| **S5** | `check-env` or manual preflight | (agent runs) |
| **S6** | Bootstrap plan + implement or handoff | agent continues |

**Only three phrases for the user to remember:** (1) initial prompt, (2) `continuar stack` if `[C7-BUDGET]`, (3) `stack approved`.

**Minimal ritual (max ROI):** install → `@` + spec → `stack approved` → after install: `py -3 scripts/lib/stack_contract.py --strict`. See `references/minimal-ritual.md`.

Optional: `@stack-governance` on message 1 if auto-trigger fails — same pipeline.

Optional: copy `templates/stack-governance-gate.mdc` into `.cursor/rules/` when mega-specs under-trigger the skill without `@` — see `references/triggering.md`. The rule duplicates G-STACK-GATE only; it is not a second product.

**Not part of this skill (optional later):** framework skills (Next/UI), Dependabot — the skill mentions them once at S6; they do not replace S1–S3.

## When the skill should fire

- Greenfield intents: "I want to build X", "quiero crear una API/SaaS/dashboard", "starter for…", "what stack should I use".
- Existing-repo intents: "add Stripe to this repo", "agrega auth", `npm run dev`, `dev.ps1`, `docker compose up`, "should I upgrade Y".
- Onboarding: "fresh machine", "preparar la maquina", "set up the project".
- Stack questions: "best version of X", "current version of Y", "is Z still supported".
- Mega-spec / PRD with a **stack or pin-set section** (audit first — not permission to scaffold in turn 1).
- The user pasted a yellow banner: `REQUIREMENTS GAP`, `CONTEXT7`, `MCP-COVERAGE`, `WARNING`, `LEGACY`.

**Not triggers for this skill alone:** "EJECUTA AHORA", "implement now", "build the full app now" — those are product-implementation pressure. If only those phrases appear, rely on **`@stack-governance`** or install **`stack-governance-gate.mdc`** (`references/triggering.md`).

If the request is purely about code style, refactoring within a single file, or unrelated debugging, the skill does not fire.

## When the skill should NOT run

- Pure UX/copy, legal text, or product requirements with **no** technology decision.
- Refactor inside one file when manifests and dependencies are unchanged.
- User already sent **`stack approved`** or **`stack approved with risks`** this thread and only asks to implement the approved table.
- User explicitly says "skip stack audit" — then do not gate; say once that governance was waived.

## Phase 0 — Project classification (always first)

Before doing anything technology-specific, the agent decides which mode applies. This is what previous versions of the skill missed.

```
manifests present  +  user works inside the repo   → MODE A (existing repository)
no repo, user describes an idea                    → MODE B (greenfield)
partial repo (e.g., frontend only, asks for backend) → MODE HYBRID (A for what exists, B for what's missing)
ambiguous                                          → ask one clarifying question, then re-classify
```

Output the classification explicitly (one line) so the user can correct it before the agent commits to a mode.

Also output **audit depth** on the same line: `lite` | `standard` | `full` (see `references/context7-budget.md`). Default: `standard` when the user supplies a pin-set or mega-spec stack section; `full` for MODE B B5 across a whole shape; `lite` only when the user asks for a one-screen quick check or a single library.

### Binding rule (G5)

Modes A and HYBRID need a real path on disk. Without one, the agent does not pretend layers ran:

1. If a workspace is open in Cursor, treat its root as the path and say so.
2. Otherwise ask once: "What is the absolute path to the repo?".
3. Restate the path in the response so the user can verify, then proceed.

If the user is in MODE B (greenfield) **or** explicitly says "this is hypothetical / planning / antes de empezar el repo", the path requirement is waived; the agent labels all output `(greenfield recommendation, no implementation yet)` or `(hypothetical, no repo bound)` as appropriate.

The reason this matters: an agent describing manifests, gaps, or preflight from a user's prose produces plausible-but-fictional governance — recommendations that look right but were never verified against any file. That output is more dangerous than a refusal because nobody downstream can tell it was fictional.

## Core rules (apply in every turn)

These rules exist because the skill's value depends on the agent not improvising the parts that have to be true.

| Rule | What it asks | Why |
|------|--------------|-----|
| **P-EXEC** | Every operative claim cites the tool that produced it (Read, Glob, Grep, Shell, CallMcpTool). No tool, no claim. | Prevents narrating output that was never produced. |
| **P-DYN** | Specific product names (Stripe, Prisma, BullMQ, etc.) appear only when Context7 returned them this turn or when explicitly tagged `unverified` for the user to confirm. | Specific products age fast; the model's memory has a cutoff. |
| **G4** | If Context7 was not called in this turn for a piece, that piece's advisory stays `pending`. No invented `library_id`, no placeholder strings like `"current"` or `"latest"`. | Stale-but-fictional is worse than honestly missing. |
| **G4-ext** | In greenfield, every piece in the stack proposal must have evidence of an actual Context7 call this turn. Pieces without evidence are `pending`, declared. | A greenfield without per-piece verification is just a guess. |
| **G5** | MODE A / HYBRID need a real repo path; without it, refuse layers or label output hypothetical. | See "Binding rule" above. |
| **G6** | Legacy/deprecation status is read from Context7 each turn — never from a list in this skill. | A static legacy list ages within months; the truth lives upstream. |
| **G9** | When Context7 cannot give a confident answer for a piece (no resolve, empty docs, ambiguous match, stale docs, no versions), fire `[MCP-COVERAGE]` for that piece, run G9-DISCOVER, and ask the user how to proceed. Other pieces continue. | Every skill needs an honest failure mode for its primary information source. |
| **G-STACK-GATE** | Do not create or change dependency manifests (`package.json`, `pyproject.toml`, lockfiles) or run scaffold/install until the user writes **`stack approved`** or **`stack approved with risks`**. Read-only discovery and audits are allowed before that. | Mega-specs otherwise jump straight to code on stale pins. |
| **G-STACK-CLOSE** | When the user sends **`stack approved`** (or **with risks**), run **S4→S5→S6 in the same turn** — do not stop at the audit summary. Shell repo-local `scripts/stack_close.py` (or skill global fallback; see `references/stack-close.md`), paste the checklist, then emit S6 bootstrap before app code. | Closes the pipeline; without this, value stops at S2. |
| **G-C7-BUDGET** | Context7 MCP allows max **3 `resolve-library-id` + 3 `query-docs` per user message**. Run **`stack_c7_planner.py plan`** first (G-C7-PLAN); spend calls only on the current turn's `c7_packages`; batch tier-3 via registry. At `[C7-BUDGET]`, write **`docs/stack-c7-state.json`**; on `continuar stack`, run **`stack_c7_state.py briefing`** (and optional **`stack_c7_planner.py briefing`**). Never label `resolved` without C7 `query-docs` + `library_id`. | `references/context7-budget.md`, `references/continuar-stack.md`, `references/gap-remediation-p4c.md` |
| **G4-MECH** | Half-A artifacts on disk must pass **`stack_audit_validate.py --strict`** before **stack approved** and again in **`stack_close`** (unless `--allow-theater`). `resolved` requires `library_id` (`/org/lib`); `approved-pins.json` uses `evidence` + `library_ids`. | `references/gap-remediation-p4a.md` |
| **G4-LOG** | After each Context7 `resolve-library-id` / `query-docs`, append **`docs/stack-c7-log.jsonl`** via `stack_c7_log.py append`. Validate with `--with-c7-log` or `STACK_C7_LOG_STRICT=1` before close. | `references/gap-remediation-p4b.md` |
| **G-C7-PLAN** | Before spending C7 in S1 (≥4 technologies), Shell **`stack_c7_planner.py plan`** (`--from-requirements`, `--pins`, or `--packages`); paste briefing; tier-3 via **`registry-cmd`** in one Shell (P-EXEC). | `references/gap-remediation-p4c.md` |
| **G-CLOSE-VERIFY** | After **`stack_close.py`**, repo must have **`docs/stack-close-report.json`** with `ok: true`. `check-env` / `stack_gate` fail if missing (unless `STACK_POST_CLOSE_VERIFY=0`). | P4C |
| **G-UNAPPROVED** | After approval, every manifest dependency must appear in **`approved-pins`** (or `_allow_unlisted`). `check-env` runs **`stack_contract --block-unapproved`** by default. New dep → re-audit + **`stack approved`** + close. | P4C |

`P-EXEC` and `G4` together are what makes this skill different from a generic stack advisor: claims are tied to tools that ran in the same turn. **G4-MECH** makes that provable in JSON, not only in chat.

### Context7 budget (mandatory when ≥4 technologies)

Read `references/context7-budget.md` when the pin-set or shape has more than three pieces. In short:

1. Spend the 6 C7 calls on tier-1 (AI, payments, auth, imports in spec snippets), then tier-2.
2. Run `npm view` / `pip index` for standard pins in the same turn; status = `registry`, not `resolved`.
3. End with `[C7-BUDGET]` if tier-1/2 remain `pending`; wait for **`continuar stack`** or user approval.
4. Apply **G-STACK-GATE** until **`stack approved`**.

### Mega-spec and pinned stack JSON

When the user pastes a long spec with a dependencies / stack section and asks to build:

- Classify MODE B or HYBRID; depth **`standard`** minimum.
- Audit **only** the stack slice in turn 1 (table + LEGACY/GAP + snippet conflicts). Do not implement catalog, UX, or routes in that turn.
- If the spec names commerce/AI shapes, Read `references/architecture-shapes/ecommerce.md` and/or `ai-app.md` for gap hints — verify named backends (e.g. Medusa) even when absent from the pin JSON.
- Cross-check **code samples** in the spec against C7 for tier-1 SDKs; emit `[LEGACY]` when APIs in the spec do not match current SDK docs.

### End every audit turn (S1/S2) with the control block

Always close S1 or S2 with the **Siguiente paso (stack-governance)** block from `references/full-pipeline.md`. Do not mix "here is the storefront plan" in the same turn as an open audit.

### After `stack approved` (G-STACK-CLOSE — mandatory, same turn)

The user message **`stack approved`** / **`stack approved with risks: …`** is not a farewell — it starts S4–S6 immediately.

1. **Write** `docs/approved-pins.json` from the frozen table (`pins`, `evidence`, `library_ids` for each C7-resolved piece — `templates/docs/approved-pins.example.json`).
2. **Shell** `stack_audit_validate.py --phase post-close --strict` then **`stack_close.py`** (writes **`stack-close-report.json`**, **`STACK_S6_BOOTSTRAP.md`**) — cite exit codes (P-EXEC). Paste **Stack cerrado** checklist.
3. **S6 Handoff** — Read and follow **`docs/STACK_S6_BOOTSTRAP.md`**; extend in chat only if needed; do not add undeclared dependencies.
4. **Post-install** — `check-env` / `dev.ps1`: `stack_contract --strict --block-unapproved` + `stack_gate` (close report verify).

Do not reply only "send stack approved" if the user already approved. Do not write storefront `package.json` before step 3 unless bootstrap step 1 explicitly requires it.

Epic template for activation: `templates/docs/STACK_EPIC_START.md` (copied to repo on scaffold).

---

## MODE A — Existing repository

Goal: understand the repo, find gaps for the requested feature, propose stack-compatible additions, all verified.

| Phase | Goal | Tools |
|-------|------|-------|
| A1 | Read manifests really present | Glob + Read |
| A2 | Detect existing capabilities (auth, payments, queue, cache, realtime, ORM, observability, CI/CD) | Grep |
| A3 | Status check via Context7 for every detected tech (G6 — emit `[LEGACY]` if EOL/deprecated) | CallMcpTool user-context7 |
| A4 | Diff feature requirements vs capabilities — emit `[REQUIREMENTS GAP]` per missing piece | Read |
| A5 | Advisory via Context7 for every gap (G4); fire G9 + G9-DISCOVER on coverage failure | CallMcpTool |
| A6 | Preflight against the user's machine (`scripts/check-env.*` if present, else manual checks) | Shell |
| A7 | Implementation plan, compatibility-checked against `references/compatibility-principles.md` | Read |

For full operational detail of each phase (what to do when manifests are absent, how to handle static-only projects, what counts as evidence), read `references/existing-repo-flow.md`.

### MODE A — what to never do

- Recommend a library without a Context7 call this turn.
- Report a tech as "active" without checking C7's status field.
- Treat "the user mentioned X library" as confirmation X is current. Verify anyway.
- Skip A3 because "this stack is well-known" — boring stacks deprecate parts silently.

### MODE A — preflight banners

The yellow banners `WARNING`, `CONTEXT7`, `REQUIREMENTS GAP` come from the wrapper scripts (`check-env.*`, `stack-requirements.*`) when the repo has them; the agent prints the same names in markdown when running checks manually. Banner semantics:

- `[REQUIREMENTS GAP] <id>` — capability needed for the feature is not in any manifest.
- `[CONTEXT7] <id>` — at least one entry in `docs/stack-advisory.json` is `unresolved`. User decides before deploy.
- `[WARNING] <id>` — machine below floor or tooling missing.
- `[LEGACY] <id>` — Context7 reports the tech as EOL/deprecated/maintenance-only.
- `[MCP-COVERAGE] <id>` — Context7 cannot give a confident answer; G9 protocol active. See `references/mcp-coverage.md`.

For static / frontend-only repos (no Node/Python build), preflight reduces to: target browser baseline, static-server availability (`python -m http.server` or `npx serve`), and a "open devtools and report" step the user runs.

---

## MODE B — Greenfield project

Goal: act as a solution architect. Turn intent into an architecture shape (no products), then turn the shape into a verified concrete stack (Context7 per piece), then ask for approval before any bootstrap.

| Phase | Goal | Tools |
|-------|------|-------|
| B1 | Intent extraction (domain, audience, features, explicit constraints) | (cognitive) |
| B2 | Product classification via `references/product-types.md` | Read |
| B3 | If user named specific tech, status check via Context7 (emit `[LEGACY]` if appropriate) | CallMcpTool |
| B4 | Read `references/architecture-shapes/<type>.md` for the abstract piece list | Read |
| B5 | Per-piece Context7 verification (G4-ext); fire G9 + G9-DISCOVER on coverage failure | CallMcpTool |
| B6 | Compatibility check against `references/compatibility-principles.md` | Read |
| B7 | Output proposal labeled "(greenfield recommendation, no implementation yet)" + approval gate | (cognitive) |
| B8 | Bootstrap plan generated only after explicit user approval | (cognitive) |

For full operational detail, read `references/greenfield-flow.md`.

### MODE B — what to never do

- Produce a stack proposal with named products in it that were not verified by Context7 this turn.
- Skip B3. Greenfield on EOL tech is the most expensive mistake to undo.
- Generate a bootstrap plan before B7's approval gate.

---

## MODE HYBRID

Used when the user has part of the system and asks for the rest (e.g., "I have a React frontend, build me the backend").

- Run MODE A on what exists (A1-A6) to understand it.
- Run MODE B on what's missing, treating the existing parts as constraints in B5.
- Apply `compatibility-principles.md` cross-cutting (the new parts must talk cleanly to the existing parts; same data formats, compatible auth models, etc.).
- Output combines: existing-repo state + missing-piece proposal + integration plan.

---

## G9 in detail (MCP coverage protocol)

When Context7 cannot give a confident answer, this is what happens:

1. Mark the piece `unverified`.
2. Emit `[MCP-COVERAGE] <piece>: <motivo>`.
3. Run G9-DISCOVER: ask Context7 itself, with queries like `"MCP server for <X>"`, `"<vendor> MCP integration"`, whether an MCP exists that covers the gap.
4. Present the user with options (a) verify manually, (b) propose an alternative from the same shape (only if Context7 confirms a substitute is current), (c) install the discovered MCP and retry, (d) accept the risk and label the piece `unverified` in the final plan.
5. Do not advance on this piece until the user answers. Other pieces continue.

The full protocol with output templates and examples lives in `references/mcp-coverage.md`. Read it whenever you suspect G9 might fire — it's faster than improvising the response format.

---

## Output format

When the conversation involves three or more technologies, end with this table so the user has a summary:

| Technology | In requirement? | In repo? | Context7 status | Action |
|------------|-----------------|----------|-----------------|--------|

For greenfield, the table reads:

| Piece | Recommendation | Context7 status | Compatibility note |
|-------|----------------|-----------------|--------------------|

For one-technology questions, prose is fine; adding the table just repeats the answer.

Always tell the user which yellow banners they will see if they execute the suggested commands, so the terminal output is not a surprise.

## Detecting an existing reference implementation in the repo

If a target repo already has the reference scripts shipped by `scripts/scaffold_repo.py` (`scripts/lib/stack_*.py`, `scripts/check-env.*`, `docs/stack-{requirements,advisory,policy,discovered}.json`), use them instead of reimplementing in chat. Duplicate logic drifts from the source of truth.

If those files don't exist and MODE A applies, do the JSON-only fallback per phase and offer to scaffold (`references/scaffold-new-repo.md`).

## Reference files

- `references/architecture-shapes/<type>.md` — seven shape-only files (fintech-backend, saas, ai-app, ecommerce, realtime, crud-internal, marketplace). Read the one matching the project type in B4.
- `references/product-types.md` — taxonomy used in B2 to pick the right shape.
- `references/compatibility-principles.md` — the four principles applied in A7 and B6 to make sure pieces fit.
- `references/existing-repo-flow.md` — full operational detail for MODE A's seven phases.
- `references/greenfield-flow.md` — full operational detail for MODE B's eight phases.
- `references/mcp-coverage.md` — G9 + G9-DISCOVER protocol with examples.
- `references/manifests-checklist.md` — manifests to scan in A1 and the `stack-discovered.json` schema.
- `references/context7-status.md` — meanings of `resolved` / `unresolved` / `manual` / `skipped` / `pending` and the `stack-advisory.json` schema.
- `references/context7-budget.md` — C7 3+3 limit, audit depths, tiers, multi-turn `continuar stack`, mega-spec protocol.
- `references/continuar-stack.md` — S2 handoff via `docs/stack-c7-state.json` + `stack_c7_state.py briefing`.
- `references/full-pipeline.md` — **single orchestration map** S0–S6; what is one skill vs optional extras.
- `references/cursor-rules-install.md` — optional `.mdc` amplifier when skill under-triggers.
- `references/scaffold-new-repo.md` — porting the bundled toolchain into a target repo.
- `references/triggering.md` — description vs `@` vs gate rule; mega-spec phrases that are not triggers.
- `references/stack-close.md` — **G-STACK-CLOSE** executable S4–S5 (`stack_close.py`).
- `references/minimal-ritual.md` — install + `@` + spec + contract checkpoint (ROI playbook).
- `references/gap-remediation-p0.md` — P0 closure (scaffold stack_close, CI contract, doc sync).
- `references/gap-remediation-p1.md` — P1 (semver CONFLICT, CI errors, mechanical evals, require-approved).
- `references/gap-remediation-p2.md` — P2 (Maven BOM, manifest guard, CI workflow, pnpm workspace).
- `references/gap-remediation-p3.md` — P3 (lockfiles, snapshot hash, stack_gate, maven effective).
- `references/gap-remediation-p4a.md` — P4A (mejor casa: mechanical G4 / c7-state / evidence on disk).
- `references/gap-remediation-p4b.md` — P4B (uv/poetry lockfiles + Context7 JSONL log).
- `references/gap-remediation-p4c.md` — P4C (C7 planner, close verify, unapproved deps → benchmark 9).
- `references/gap-remediation-roi9.md` — **ROI-9** install + epic ritual + CI anti-theater + compliance humano.
- `references/cursor-hooks-c7-log.md` — optional Cursor hook for automatic C7 log append.
- `references/contract-check.md` — `stack_contract.py` after bootstrap.
- `references/authoring-decisions.md` — design rationale (for maintainers of this skill).

## Scripts (bundled in this skill)

- `scripts/lib/stack_{check,discover,requirements,audit_validate,c7_state,c7_planner,unapproved}.py` — discovery, requirements gap, advisory merge, **half-A evidence validator**, C7 handoff + **turn planner**, **unapproved dep guard**.
- `scripts/check-env.{ps1,sh}` / `scripts/stack-requirements.{ps1,sh}` — machine preflight wrappers.
- `scripts/scaffold_repo.py` — copy bundled toolchain into any repo (`--target` required; `--source` defaults to skill root).
- `scripts/stack_close.py` — **after `stack approved`**: persist pins, discover, preflight, contract check, emit checklist.
- `scripts/lib/stack_contract.py` — post-bootstrap: `approved-pins.json` vs all `package.json` / `pom.xml` / `pyproject.toml` (semver + monorepo CONFLICT). See `references/gap-remediation-plan.md`.
- `scripts/install_toolchain.{ps1,sh}` — one-liner: scaffold into cwd + optional `--install-gate`.

## Templates

- `templates/stack-governance-gate.mdc` — Cursor rule (`alwaysApply: true`) for stack audit before scaffold; Strategy 6.

## Casos validados en producción

- 2026-05-24 — Dashboard de Monitoreo de Servidores (HTML + CSS + JS vanilla, sin manifests, SVG inline, JSON estático).
  - Resultado: exitoso tras una iteración. El skill v2 no manejaba "zero manifests" (G1) ni "static-server preflight" (G2). Tras el ajuste, el output del skill cita directamente la sección correspondiente sin improvisar.
- 2026-05-24 — API de Procesamiento de Pagos (Python 3.11 + FastAPI 0.104 + SQLAlchemy 2.0 + Postgres 15, feature: webhooks de Stripe).
  - Resultado: exitoso tras dos iteraciones que dieron origen a las reglas G4 y G5.
  - G4 nació porque el primer output describió la advisory layer como si Context7 hubiera respondido, inventando `library_id` y versión de Stripe. El usuario detectó el teatro. La regla actual prohíbe esa improvisación: sin llamada a C7 en el turno, todo queda `pending` y el agente lo declara.
  - G5 nació porque el agente describió Layers 1/2/4 sin nunca abrir un manifest del repo, sin diffear deps, sin tocar la máquina del usuario. Era teatro de las cuatro capas. La regla actual exige binding del path antes de operar capas que dependen del repo, o etiquetado explícito como hipotético.
  - Revalidado con Context7 real: 5 calls (3 resolve + 2 query). Resultados que el skill tomó del MCP, no de memoria: `/stripe/stripe-python` v8 (patrón StripeClient, no la API legacy), `/sqlalchemy/alembic`, `/fastapi/fastapi` con latest distinto al que el modelo "recordaba". El delta de FastAPI 0.104 al actual fue mucho mayor que el que la memoria del modelo había sugerido.
- 2026-05-24 — Rediseño v3.1 (este SKILL.md) — añadidas las reglas G6, G9 (con G9-DISCOVER), P-DYN. Eliminadas listas estáticas de productos; toda especificidad pasa por Context7. Architecture-shapes ahora son shape-only (lo que un fintech-backend necesita, sin nombrar Stripe).
- 2026-05-24 — **Evals skill-creator iteration-2** (5 casos, with_skill v3 vs old_skill v2): pass rate **100% vs 68%** (+32 pp). Casos: OAuth FastAPI (MODE A), preflight dev, scaffold Django+Vue, greenfield SaaS B2B (MODE B), RAG legal Perú con RENIEC (G9 stress). El eval RENIEC validó G9: falsos matches de Context7 rechazados, G9-DISCOVER ejecutado, opciones (a/b/c/d) al usuario, resto del stack continuó. Artefactos: `~/.cursor/skills/stack-governance-workspace/iteration-2/review.html`, `benchmark.json`.
- 2026-05-24 — **v3.2 Strategy 6 + C7 budget**: `G-STACK-GATE`, `G-C7-BUDGET`, `references/context7-budget.md`, eval 6 mega-spec-pin-gate.
- 2026-05-24 — **v3.3 unified pipeline**: `references/full-pipeline.md` S0–S6; one global skill owns audit → continuar → approved → persist → preflight → handoff; `.mdc` demoted to optional amplifier.
- 2026-05-24 — **v3.4 production polish**: bundled `scripts/lib/` + templates; `scaffold_repo.py` default `--source` = skill root; eval 7–8 anti-Kōdo (ambient vs gate-only); description aligned — `implement now` / `ejecuta` removed from triggers (`references/triggering.md`).
- 2026-05-24 — **v3.4.1**: toolchain messages say `stack-governance`; `cursor-rules-install.md` documents `install_toolchain`; packaged `stack-governance.skill`.
- 2026-05-24 — **v3.5 G-STACK-CLOSE**: `stack_close.py`, `STACK_EPIC_START.md`, gate post-approval sequence, eval 9 stack-close.
- 2026-05-25 — **v3.6 P4A G4-MECH**: `stack_audit_validate.py`, evidence/`library_ids` on `approved-pins`, `stack_c7_state` validate, check-env + CI audit, evals 13–15.
- 2026-05-25 — **v3.7 P4B**: `uv.lock` / `poetry.lock` in contract `--with-lockfiles`; `stack_c7_log.jsonl` append + validate; snapshot tracks Python lockfiles.
- 2026-05-25 — **v3.8 P4C**: `stack_c7_planner.py` (turn budget); `stack_close` → `stack-close-report.json` + `STACK_S6_BOOTSTRAP.md`; `stack_unapproved` + `--block-unapproved`; `stack_gate` close verify; evals 18–20.
