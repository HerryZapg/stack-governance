# Architecture shape: saas

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Multi-tenant product where each customer (organization) has its own users, billing, plans, and data isolation. Includes B2B SaaS, B2C SaaS, internal-platform-as-a-service.

## Inherent concerns

- **Tenant isolation**: every query filtered by `tenant_id`; no shared mutable state across tenants.
- **Plans + entitlements**: feature flags driven by the customer's plan.
- **Billing lifecycle**: trial → active → past_due → canceled, with state transitions auditable.
- **Onboarding**: signup, email verification, invite teammates, first-time-use UX.
- **RBAC / org roles**: at minimum owner / admin / member.
- **Audit log per tenant** (compliance-friendly).
- **Per-tenant rate limits** (loud neighbor protection).
- **Data export / deletion** (GDPR-style requests).

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Language runtime | execution environment | `"current LTS for <lang>"` |
| Web framework / API | HTTP, validation | `"<lang> web framework current"` |
| Frontend framework | UI, auth flows | `"<frontend> current LTS"` |
| Relational DB | tenants, users, plans | `"PostgreSQL current LTS"` |
| ORM | safe queries, migrations | `"<lang> ORM current"` |
| Auth (managed) | signup/login + MFA + invites + org model | `"managed auth provider <lang> current"` |
| Billing provider SDK | subscriptions, plans, invoices, dunning | `"<billing> <lang> SDK current"` |
| Email transactional | verification, invites, billing notices | `"transactional email <lang> SDK current"` |
| Queue / scheduler | usage rollups, billing sync, dunning | `"<lang> task queue current"` |
| Cache (optional) | session, hot data | `"Redis current"` |
| Observability | error tracking, perf, logs | `"error tracking <lang> current"` |
| Deploy target | uptime, regions | `"<provider> deploy <lang> 2026"` |

## Critical principles (non-negotiable)

1. **`tenant_id` on every business table**, indexed, enforced in repo layer.
2. **No "system admin can read any tenant" without an audited bypass log**.
3. **Authentication ≠ authorization**: enforce role checks on every endpoint, not just login.
4. **Plan changes are events, not just column updates** (so you can audit downgrade impact).
5. **Email sender domain authenticated** (SPF/DKIM/DMARC) before launch.

## Anti-patterns to flag

- Hard-coded "tenant 0" for the SaaS owner.
- Frontend reads `is_admin` flag from local storage without server confirmation.
- Subscription state derived from "last webhook seen" without a periodic reconcile job.
- Free trial without a watchdog job that flips state at expiration (relying on user action).
- Password auth with custom hashing instead of using a provider or audited library.
- Single-DB schema with `tenant_id` filter applied "in the application layer most of the time".

## Context7 verification checklist (B5)

For each piece, confirm: current version + status active/maintenance + that it integrates with the chosen language ecosystem (no Celery for Node, no BullMQ for Python).

If a piece returns G9, fire G9-DISCOVER (search MCP for that vendor) and ask the user.

## What MUST NOT live in this file

Product names, version numbers, vendor URLs. Dynamic.
