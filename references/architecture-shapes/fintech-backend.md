# Architecture shape: fintech-backend

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Project handles money, payments, subscriptions, payouts, refunds, KYC, ledgers, banking, lending, or anything where a financial transaction is recorded and audited.

## Inherent concerns

- **Idempotency**: same external event must not be processed twice (network retries, webhook duplicates).
- **Money is integer cents** (or a fixed-point/decimal type). Floats are forbidden for amounts.
- **Audit log is append-only**: every state transition recorded with `who/when/what/before/after`.
- **Webhook signatures must be verified** server-side before any DB write.
- **Async processing** for anything that touches the payment provider (network can fail; the user response cannot block on it).
- **Reconciliation**: a job that compares your ledger against the provider's ledger periodically.
- **PII / PCI scope minimization**: no card numbers in your DB; only provider tokens.
- **Time-zone discipline**: all timestamps in UTC; display logic only at the edge.

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Language runtime | execution environment | `"current LTS for <lang>"` |
| Web framework | HTTP routing, validation | `"<lang> web framework current"` |
| Relational DB | atomic transactions, joins | `"PostgreSQL current LTS"` |
| ORM / query builder | safe SQL, migrations | `"<lang> ORM current"` |
| Migration tool | schema evolution | usually shipped with ORM |
| Payment provider SDK | tokenization, charges, webhooks | `"<provider> <lang> SDK current"` |
| Queue / job runner | retry, async webhooks, reconciliation | `"<lang> distributed task queue current"` |
| Auth (managed or self) | user identity for end-users + admin | `"<lang> auth library current"` |
| Observability (errors + metrics) | incident response, audit | `"<lang> error tracking current"`, `"OpenTelemetry <lang> current"` |
| Secret management | API keys, webhook secrets | runtime-specific (Vault, env, etc.) |
| Deploy target | uptime, rollback, regions | `"<provider> deploy <lang> 2026"` |

## Critical principles (non-negotiable)

1. **No money in floats**. Validate ORM column type before merging.
2. **No webhook handler that writes to DB before signature verification**.
3. **No payment side-effect inside the request thread** (always queue + retry).
4. **No silent failures** in webhook processors — every error reaches observability.
5. **Idempotency key on every external mutation** (charge, refund, payout).

## Anti-patterns to flag (will surface as warnings)

- Storing PAN (card number) in your DB.
- Using SQLite for production money flows (no MVCC for high concurrency under load).
- Custom auth from scratch when a managed provider covers the use case.
- Floats for currency amounts.
- Webhook endpoint without signature verification.
- Polling the provider as primary sync (webhooks should be primary, polling is reconciliation only).

## What Context7 must resolve before recommending

For each piece in the table above, the agent runs `resolve-library-id` + `query-docs` and confirms:

- a specific version is current (not just "exists").
- status indicates active/maintenance, not EOL/deprecated.
- if the user requested a specific tech (e.g. "use Stripe"), the agent verifies the Python SDK current major still receives updates.

If C7 fails for any piece, **G9 fires for that piece only** and the agent triggers G9-DISCOVER (search for an MCP that covers the gap) before asking the user how to proceed.

## What MUST NOT live in this file

- Specific product names ("Stripe", "Adyen", "Braintree").
- Specific versions ("Python 3.13", "FastAPI 0.128").
- Specific deploy targets ("Railway", "Fly.io").

Those values are dynamic and live in Context7.
