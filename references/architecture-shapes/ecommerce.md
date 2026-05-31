# Architecture shape: ecommerce

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Storefront where customers browse a catalog, add items to a cart, check out with a payment method, receive shipping. Includes B2C stores, B2B portals, subscription boxes.

## Inherent concerns

- **Catalog**: products, variants (size/color), pricing, availability, search.
- **Inventory**: stock counts, reservation during checkout, oversell protection.
- **Cart**: persistent across devices for logged-in users; ephemeral for guests.
- **Checkout**: address validation, tax computation, shipping options, discount codes, payment.
- **Tax computation**: jurisdiction-specific; usually a third-party service.
- **Shipping**: rates, labels, tracking, pickup vs delivery.
- **Order lifecycle**: pending → paid → fulfilling → shipped → delivered → returned/refunded.
- **Returns + refunds**: state machine and accounting impact.
- **Email transactional flow**: order confirmation, shipping, delivery, abandoned cart.
- **Search + filtering**: full-text + faceted (price, size, brand).

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Frontend framework | storefront UI, SEO | `"<frontend> SSR current"` |
| Backend / API | catalog, cart, checkout, orders | `"<lang> web framework current"` |
| Relational DB | orders, customers, inventory | `"PostgreSQL current LTS"` |
| Search engine | product search, facets | `"search engine <lang> current"` |
| Cache + CDN | product pages, images | runtime-specific |
| Payment provider SDK | tokenized checkout, 3DS, refunds | `"<payment> <lang> SDK current"` |
| Tax computation provider | jurisdiction logic | `"<tax-provider> SDK current"` |
| Shipping provider | rates + labels + tracking | `"<shipping> SDK current"` |
| Email transactional | order flow notifications | `"transactional email SDK current"` |
| Queue | async tax/shipping/inventory rollups | `"<lang> task queue current"` |
| Observability | error tracking, perf | `"<lang> error tracking current"` |
| Image storage + transform | product images, responsive sizes | `"image CDN current"` |

## Critical principles

1. **Inventory reservation during checkout** (not just on order placement).
2. **Idempotent order creation** keyed by checkout session id.
3. **Tax computed by a service**, not hand-rolled (jurisdiction logic changes).
4. **Refunds reverse both payment and inventory** (state machine, not ad-hoc).
5. **Prices stored as integer cents**; same money-discipline as fintech-backend.

## Anti-patterns

- Inventory updated only after order confirmation ⇒ oversell during high traffic.
- Tax hard-coded by region in your codebase ⇒ outdated within months.
- Cart stored only in cookies ⇒ user loses cart on device switch.
- Search by SQL `LIKE` on product name ⇒ no facets, no relevance.
- Image originals served directly without responsive transform ⇒ slow mobile.
- Discount codes applied on the frontend before submitting to backend.

## Context7 verification

Verify: payment SDK current major; tax provider SDK current; shipping carrier SDK current; search engine current LTS.

If tax or shipping providers used regionally are not covered by C7, G9-DISCOVER is critical (regional vendors are often missing from popular indexes).

## What MUST NOT live in this file

Vendor names, version numbers, regional provider names.
