# Architecture shape: crud-internal

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Internal tool, admin panel, back-office app, ops dashboard. Used by employees, not external customers. Often: form-heavy, table-heavy, role-based, low-traffic but high-trust.

Includes: support consoles, analytics dashboards, content moderation tools, internal CRUD over a database, on-call dashboards, financial reconciliation tools.

## Inherent concerns

- **SSO**: integrate with the company identity provider (no custom signup).
- **RBAC**: role-driven menu, role-driven actions, role-driven row-level visibility.
- **Audit log**: who did what, before/after values; non-negotiable for compliance.
- **Bulk operations**: import/export CSV, bulk edit, bulk approve.
- **Form ergonomics**: data validation, dependent fields, autosave.
- **Tables**: filtering, sorting, server-side pagination, saved views.
- **Read-mostly performance**: queries can hit production data; use replicas.
- **Safe deletes**: soft delete + recovery window for accidents.
- **Speed of development**: less novelty in the stack, more reuse of an admin/CRUD framework.

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Language runtime | execution | `"current LTS for <lang>"` |
| Web framework with admin | quick CRUD scaffolding | `"<lang> admin framework current"` |
| Frontend (or admin UI shipped with framework) | forms, tables | `"<frontend> admin UI library current"` |
| Relational DB / data source | the data being managed | `"PostgreSQL current LTS"` |
| ORM | safe queries, migrations | `"<lang> ORM current"` |
| SSO integration | login via company IdP | `"SAML/OIDC <lang> library current"` |
| Audit log mechanism | compliance | `"audit log <lang> current"` |
| Background jobs (optional) | reports, exports | `"<lang> task queue current"` |
| Observability | errors, slow queries | `"<lang> error tracking current"` |
| Deploy target | internal access (VPN/Zero Trust) | `"<provider> private deploy 2026"` |

## Critical principles

1. **No new auth system** — SSO via the company IdP. Always.
2. **Audit log is append-only** and surfaced in the UI for ops use.
3. **Soft delete by default** for any entity an employee can act on.
4. **Read-only role exists** even if no current user has it (you'll need it for compliance).
5. **Production data accessed via replica** when read-only is sufficient.

## Anti-patterns

- Internal tool publicly accessible without SSO.
- Direct DB writes from the UI bypassing model validation.
- "Delete" button that hard-deletes rows.
- One mega-role "admin" that gates everything.
- Custom tables that fetch entire datasets to the browser instead of server-side pagination.
- Audit log written best-effort (no transaction guarantee).

## Context7 verification

Internal tools tolerate "stable, boring" stacks better than other shapes. The agent should still verify current LTS / current major for each piece, but G9 is less likely here (boring tech is well-indexed).

## What MUST NOT live in this file

Specific framework names, IdP product names, version numbers.
