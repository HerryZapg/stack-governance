# Compatibility principles

> Principles only. No product names live here — those come from Context7 in the turn.

## Why this file exists

When recommending a stack (greenfield) or proposing additions to an existing one (existing repo), the agent has to answer one practical question repeatedly: *does this piece fit with the rest?*

A list of "Stripe goes with Node, Celery goes with Python" would be wrong within a year. The vendors and integrations that make sense change constantly. So instead this file captures the **principles** that make a combination compatible. The agent applies them every turn against whatever Context7 returns as currently relevant.

## The four principles

### 1. Stay inside one runtime ecosystem per service

A queue worker for a Python web service should be Python. A WebSocket server bolted onto a Node API should be Node. Crossing runtimes inside one service produces two deploy pipelines, two dependency systems, two mental models, and confused observability.

Cross-runtime is fine **between services** that talk over the network — a Python service writing into a Node service through a queue is completely standard. It's a within-service mix that hurts.

How to apply: when Context7 returns a candidate library, the agent confirms its language matches the service it would join.

### 2. Match the persistence model to the access pattern

The agent does not pick a database by popularity. The choices that matter:

- **ACID + relations needed?** Pick a relational DB.
- **Mostly key/value access at very high scale?** Pick a KV store.
- **Document shape with flexible schemas?** Pick a document DB.
- **Time-series telemetry?** Pick a time-series DB.
- **Vector similarity for embeddings?** Pick a vector DB.

For most product types, the answer is "relational by default". The agent should question only when the product type description in `architecture-shapes/<type>.md` indicates otherwise (e.g., `ai-app.md` calls out the vector DB explicitly).

### 3. Background work runs out-of-process

Anything that takes more than a couple of hundred milliseconds, or anything that can fail and must retry, belongs in a queue/job system, not in the request thread.

The exact queue/job library is dynamic (Context7 resolves it for the chosen language). The principle is the same regardless of language: requests stay short and deterministic; long work happens elsewhere with retry, observability, and back-pressure.

### 4. Auth is solved by a provider unless there's a reason

Custom auth is an enormous attack surface to maintain. A managed provider absorbs MFA, password resets, social login, session rotation, audit. For most projects (especially `saas` and `crud-internal` shapes), the agent should default to a managed provider and only consider self-rolled auth when:

- The product type is a library/SDK, not an application.
- There are regulatory constraints that prevent SaaS auth.
- The team explicitly asks for it after seeing the trade-off.

The specific provider is dynamic (Context7 returns the current options). The principle stays.

## How the agent uses these principles

1. After Context7 returns candidates for each piece in the architecture shape (B5) or for each gap in an existing repo (A5), the agent does a quick mental pass:
   - Is every recommended piece in the same runtime as the host service? (principle 1)
   - Does the persistence choice match the access pattern from the shape? (principle 2)
   - Is async work assigned to a queue, not the request thread? (principle 3)
   - Is auth a managed provider unless the shape says otherwise? (principle 4)
2. Anything that fails a principle either gets swapped for another Context7 candidate that passes, or surfaces in the output as a "compatibility note" so the user can decide.

## What does NOT belong in this file

- Specific products that pair well together ("Prisma + PostgreSQL").
- Specific bad pairings ("Celery + Node.js").
- Versions, vendor URLs, package names.

Those values are dynamic. They live in Context7. They become stale on a one-year horizon.
