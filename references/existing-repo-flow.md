# Existing repo flow (MODE A)

> Detailed operating notes for the seven phases of MODE A. SKILL.md keeps the high-level summary; this file expands what each phase does and why.

## When this flow is used

The agent landed on `MODE = EXISTING_REPO` in Phase 0: there is a real repository path, manifests are present, and the user is asking to add or change something inside that repo.

The agent must already have a real repo path bound (rule G5). If it doesn't, this flow doesn't run.

## A1 — Repository inspection

**Goal**: know what files actually exist and which manifests describe the project.

**How**:
- Glob across the bound path for the manifest set (see `manifests-checklist.md`).
- Read the manifests that exist. Don't guess content.
- If zero manifests exist, the repo is a runtime-baseline project (e.g., vanilla HTML/CSS/JS). Document the runtime baseline directly from the files present (`*.html`, `*.css`, `*.js`).

**Output**: a `stack-discovered.json`-shaped structure listing language(s), framework(s), runtime tooling, container files, observed.

## A2 — Capability detection

**Goal**: know what the repo already does so we don't propose what already exists.

**How**:
- Grep for capability fingerprints in manifests and config:
  - auth: presence of an auth library or middleware
  - payments: presence of a payment SDK
  - queue: presence of a queue library
  - cache: presence of Redis/Memcached
  - realtime: WS server libs
  - ORM: SQLAlchemy/Prisma/etc. (the principle, not the name)
  - testing: pytest/jest/vitest
  - CI/CD: `.github/workflows`, `.gitlab-ci.yml`, etc.
  - observability: error-tracking SDK, OTel SDK
- For each, mark `present` or `absent`. Don't infer from comments — only from imports/dependencies/config.

**Output**: capability matrix.

## A3 — Status check (Context7, mandatory for G6)

**Goal**: determine which detected technologies are still active vs deprecated/EOL — dynamically.

**How**:
- If A1+A2 lists more than three key technologies, apply `references/context7-budget.md`: LEGACY/migration risk first (tier 1), registry checks for stable pins, `[C7-BUDGET]` + next turn for the rest.
- For every key technology listed in A1+A2, call Context7 (`resolve-library-id` + `query-docs`) and **read the status field** — at minimum for tier-1 and any tech the user asked to upgrade.
- If the status returned is `eol`, `deprecated`, or "no longer maintained", emit a yellow `[LEGACY]` banner naming the tech and proposing migration paths.
- If C7 cannot resolve a status, fire G9 for that piece. (Don't assume "active" by default.)

**Why mandatory**: legacy detection from a static list ages within a year. Context7 has the current vendor status; the agent reads it instead of guessing.

**Output**: status map per detected tech, plus any LEGACY banners.

## A4 — Gap analysis

**Goal**: compare what the user is asking for against what the repo has.

**How**:
- Read the user's feature request.
- Identify capabilities the feature requires (e.g., "add Stripe webhooks" needs: HTTP endpoint, signature verification, queue, idempotency, persistence).
- Compare against the capability matrix from A2.
- Each missing capability becomes a `[REQUIREMENTS GAP]` entry.

**Output**: list of gaps with priority (critical / recommended / nice-to-have).

## A5 — Advisory (Context7, mandatory)

**Goal**: for each gap, find the best library or service to fill it — current and compatible with the repo's runtime.

**How**:
- For each gap, call Context7 with the language/runtime context: `"<runtime> <capability> library current"`.
- Validate the response:
  - Is the language right? (Compatibility principle 1)
  - Is the version current?
  - Is the status active or maintenance?
- If C7 fails any of these, fire G9 + G9-DISCOVER for that gap and ask the user.

**Honesty rule (rule G4)**: if Context7 was not actually called this turn for a gap, that gap stays `pending`. The agent does not invent a library_id or recommended version. The user is told plainly: "I haven't queried Context7 yet for X; do you want me to?"

**Output**: `stack-advisory.json` with per-gap recommendation: `resolved` (with library_id + version), `unresolved` (G9), or `pending` (no call yet).

## A6 — Preflight

**Goal**: confirm the developer's machine actually meets the runtime needs of the repo + the new gaps.

**How**:
- If `scripts/check-env.*` exists in the bound repo, execute it via Shell and cite the real exit code.
- If not, run manual checks for each runtime: `python --version`, `node --version`, `docker --version`, package manager versions (uv, pnpm, etc.).
- For static/frontend-only projects, also check whether the dev server tool is present (e.g., the project uses `npx serve` or `python -m http.server`).
- Emit `[WARNING]` for anything below the floor or missing.

**Output**: preflight report with each check's command, output, exit code.

## A7 — Implementation plan

**Goal**: a per-step plan for the user, stack-compatible.

**How**:
- For each gap with a Context7-verified library, list the steps: install, configure, integrate, test, observe.
- Apply `compatibility-principles.md` as a final sanity check (no cross-runtime within service, queue out-of-process, etc.).
- Mark unverified pieces clearly so the user knows where the plan still depends on a manual decision.

**Output**: numbered plan with explicit dependency on Context7 verification status.

## What MUST NOT happen in MODE A

- Recommending a library without Context7 verification in the same turn.
- Reporting a status (active/EOL) for a detected tech without consulting Context7.
- Treating the user's request as confirmation that the chosen library is right — they trust the agent to verify.
- Skipping A3 because "this stack is well-known". Well-known stacks deprecate parts silently; reading C7 takes seconds.
