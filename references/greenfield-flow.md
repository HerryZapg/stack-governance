# Greenfield flow (MODE B)

> Detailed operating notes for the eight phases of MODE B. The agent acts as a solution architect here, not a repo analyzer.

## When this flow is used

The agent landed on `MODE = GREENFIELD` in Phase 0: there is no repository yet (or one explicitly empty), and the user is describing an idea to build from scratch.

The user has not committed to any concrete tech yet (or has committed only to runtime/language preferences).

## B1 — Intent extraction

**Goal**: understand what the user actually wants to build, in concrete capability terms.

**How**:
- Read the user's prompt as written. Don't paraphrase prematurely.
- Extract: domain ("payments", "chat", "internal admin"), audience (B2B / B2C / internal), critical features ("subscriptions", "search", "presence"), explicit constraints ("must use Python", "deploy on AWS").
- If the prompt is genuinely ambiguous (one sentence, no domain), ask up to 2 clarifying questions before continuing.

**Output**: a short paragraph capturing intent + a list of explicit constraints.

## B2 — Product classification

**Goal**: map intent to one (or a hybrid of two) entries in `product-types.md`.

**How**:
- Read `product-types.md` to find the closest type (saas, fintech, ai-app, ecommerce, realtime, crud-internal, marketplace).
- If none fits, the agent says so plainly and asks the user to refine; it doesn't force-fit.
- The chosen type points to one file in `architecture-shapes/<type>.md`. That file is read in B4.

**Output**: type + reason.

## B3 — User-named tech, status check (Context7, mandatory)

**Goal**: if the user asked for specific tech ("use Django", "use Node 16"), verify that tech is still appropriate today.

**How**:
- For each user-named technology, call Context7 and read the status.
- If the status indicates EOL/deprecated, emit `[LEGACY]` and explain the implication: building a new project on a deprecated runtime is a known anti-pattern. The agent does not refuse; it flags and asks the user to confirm or change course.
- This is the strongest place to fire `[LEGACY]`: a greenfield project starting on EOL tech is a hard mistake to undo later.

**Output**: confirmation that user-named tech is current, or `[LEGACY]` + alternatives proposal pending user decision.

## B4 — Architecture shape (read-only)

**Goal**: get the abstract list of pieces the project will need (without naming products).

**How**:
- Read `architecture-shapes/<type>.md`.
- Extract: required pieces, principles, anti-patterns, Context7 query templates.
- Apply user constraints from B1: if the user said "Python", every piece's runtime is Python.

**Output**: shape — a list of pieces (language, web framework, DB, ORM, queue, etc.) with no product names yet.

## B5 — Per-piece Context7 verification (mandatory)

**Goal**: turn the abstract shape into a concrete current stack, one piece at a time, all verified.

**How**:
- If the shape has more than three pieces, read `references/context7-budget.md` and run depth **`full`**: tier-1/2 via Context7 (6 calls per user message), tier-3 via registry checks, multi-turn with `continuar stack` until tier-1/2 are not `pending` or the user approves.
- For each piece in the shape, call Context7 using the query template from the shape file.
- Record: piece name, query, result (resolved + library_id + version, or unresolved/empty/stale).
- If a piece returns a clean result: mark it `verified` and capture the version.
- If a piece returns no useful result: fire G9 + G9-DISCOVER (see `mcp-coverage.md`). Mark it `unverified` and pause this piece. Other pieces continue.

**Honesty rule (G4-ext)**: every piece must have evidence of an actual Context7 call this turn. No piece is reported as `verified` without a Context7 call cited. Pieces without calls are reported `pending`.

**Output**: a stack proposal where each piece is one of `verified` / `unverified` / `pending`, with the Context7 evidence next to each verified one.

## B6 — Compatibility check

**Goal**: make sure the verified pieces actually fit together.

**How**:
- Run the verified pieces through `compatibility-principles.md`:
  - Same runtime within service?
  - Persistence matches access pattern?
  - Async work assigned to a queue, not request thread?
  - Auth via provider unless the shape said otherwise?
- Anything failing a principle: pick the next Context7 candidate that passes, or surface a "compatibility note" for the user.

**Output**: stack with notes (if any) attached.

## B7 — Output + approval gate

**Goal**: present the proposed stack to the user clearly, label everything honestly, and ask for go/no-go before any implementation.

**How**:
- Present a structured output:
  - Project type
  - Architecture shape file referenced
  - Per-piece table: piece, recommendation, status (verified/unverified/pending), Context7 evidence
  - Any LEGACY banners from B3
  - Any MCP-COVERAGE banners from B5
  - Any compatibility notes from B6
- Tag the whole output as "(greenfield recommendation, no implementation yet)".
- Ask the user: approve as-is, change something, or wait.

**Output**: the proposal + the question.

## B8 — Bootstrap plan (only on approval)

**Goal**: if the user approved the stack, generate a numbered bootstrap plan.

**How**:
- For each verified piece, list the install/init/configure steps.
- Pieces marked `unverified` are included with the explicit note "manual verification required before installing".
- The plan ends with the next layer of operational concerns (observability hooks, deploy target setup, etc.) only if the user said they want them in this turn.

**Output**: numbered plan, ready to execute or hand off to the user.

## What MUST NOT happen in MODE B

- Recommending a stack without per-piece Context7 verification.
- Naming specific products as if they were ground truth in turns where Context7 was not called.
- Skipping B3 (legacy check on user-named tech). Greenfield on EOL stack is the most expensive mistake to undo.
- Producing a bootstrap plan before the user approved the stack.
