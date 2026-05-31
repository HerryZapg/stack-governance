# Product types and their default expectations

Use this in Phase B2 (greenfield) to classify the project before recommending architecture. Each type has known shape and known requirements; matching the user's intent to a type narrows the recommendation space honestly.

## How to classify

Read the user prompt for verbs and objects:

- "API de pagos" → fintech-backend.
- "Tienda online" / "marketplace" → ecommerce or marketplace.
- "Chat / mensajes en tiempo real" → realtime.
- "Dashboard / reportes / facturación interna" → crud-internal.
- "Plataforma multi-tenant / planes / billing" → saas.
- "Asistente / RAG / agente" → ai-app.
- "Video / livestream / streaming" → realtime + media-storage variant.

If the prompt names features rather than the type ("quiero subscriptions con webhook idempotente"), classify by the feature combination → fintech-backend.

If two types apply, pick the dominant one and note the secondary needs.

## Type table

| Type | Core capabilities | Always needs | Often needs | Architecture template |
|------|--------------------|---------------|--------------|------------------------|
| crud-internal | CRUD, auth, RBAC, audit | DB, web framework, auth | RBAC, audit log, basic search | crud-internal.md |
| saas | tenants, billing, plans, RBAC, email | DB, auth, billing provider, email | webhooks, cron, queue, observability | saas.md |
| marketplace | sellers + buyers, listings, transactions, payouts | DB, auth, payment with payouts (Connect/Marketplace), search | reviews, escrow, KYC, image storage | marketplace.md |
| ecommerce | catalog, cart, checkout, inventory, orders, payments | DB, auth, payment, image storage, search | tax/shipping providers, email, CDN | ecommerce.md |
| ai-app | LLM calls, prompt mgmt, vector search, history | LLM provider, vector DB, queue (long ops), token accounting | RAG ingestion pipeline, cache, evals | ai-app.md |
| realtime | low-latency push, presence, pub/sub | WebSocket layer, presence store, fanout | rooms, history, moderation, recording | realtime.md |
| fintech-backend | money, ledgers, idempotency, webhooks, retries | strict DB constraints, queue, idempotency keys, audit log | reconciliation, fraud, KYC, treasury | fintech-backend.md |
| internal-tools | one-off utilities, admin panels | DB, auth | API integrations, scheduled jobs | crud-internal.md (variant) |

## Implicit needs map (intent → tech families)

This catches the cases where the user does not name the requirement explicitly.

| User says (or implies) | System should consider |
|--------------------------|-------------------------|
| "pagos" | webhooks, idempotency, retries, queue, audit log |
| "chat" | websocket layer, presence store, message store, fanout |
| "asistente / agente / RAG" | LLM provider, vector DB, prompt versioning, eval set |
| "multi tenant" | tenant scoping in DB, tenant-aware auth, plan/feature flags |
| "video" / "stream" | object storage, CDN, transcoding, signed URLs |
| "marketplace" | payouts (Stripe Connect or equivalent), seller onboarding, KYC |
| "internacional" | i18n, multi-currency, timezone, tax provider |
| "B2B" | SSO/SAML, audit log, role hierarchy |
| "B2C" | social login, profile, GDPR/CCPA basics |
| "alta concurrencia" | queue, cache, read replicas, CDN |
| "regulado" (HIPAA, PCI, SOC2) | audit log, encryption-at-rest contract, access logs, retention policy |
| "MVP rápido" | managed services, PaaS deploy, less DIY infra |

## Hard rule for classification

If the type is genuinely unclear (the prompt is too vague), ask **one** clarifying question and stop. Do not classify by guess and do not stack questions.
