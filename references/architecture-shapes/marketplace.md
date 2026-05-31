# Architecture shape: marketplace

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Two-sided (or N-sided) platform: supply-side actors (sellers, hosts, drivers, freelancers) and demand-side actors (buyers, guests, riders, clients). Includes ride-hailing, lodging, freelance marketplaces, peer-to-peer commerce, B2B trade platforms.

## Inherent concerns

Everything in `ecommerce.md` PLUS:

- **KYC / identity verification** for the supply side.
- **Payouts**: send money to suppliers; bank account verification; tax forms (1099/W-9 in US).
- **Escrow / split payments**: hold buyer's money, release on delivery, split between platform and seller.
- **Trust & safety**: ratings, reviews, dispute resolution, fraud detection.
- **Two-sided onboarding flows** (supply and demand have different friction profiles).
- **Search ranking** is core product (not optional).
- **Geography**: location-based search, geofencing.
- **Disputes**: chargebacks, mediation, refund policies.
- **Multi-currency** if cross-border.

## Required pieces (abstract)

Includes all ecommerce pieces plus:

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| KYC / identity verification provider | verify supply-side identity | `"<provider> KYC SDK current"` |
| Connected accounts / payout SDK | platform → seller payouts | `"<payment> connected accounts SDK current"` |
| Escrow logic | hold/release | usually framework-specific |
| Geo / mapping SDK | distance, search radius | `"mapping SDK <lang> current"` |
| Reviews + reputation system | trust signals | designed in-house most of the time |
| Dispute / messaging system | buyer-seller communication | `"<lang> chat library current"` |
| Fraud signal provider | risk scoring | `"<provider> fraud SDK current"` |
| Multi-currency FX | conversion rates | `"<provider> FX rates SDK current"` |

## Critical principles

1. **Payouts are not refunds**: separate ledgers, separate state machines.
2. **KYC required before first payout**, not at signup (don't add friction prematurely).
3. **Reviews must be moderated** (automated + human escalation).
4. **Disputes are first-class entities** with their own state machine and SLA.
5. **Search ranking is a product decision**, not a SQL `ORDER BY rating DESC`.

## Anti-patterns

- Treating supply-side and demand-side as the same user type.
- Releasing payouts before delivery confirmation (chargeback exposure).
- Reviews stored without moderation hooks ⇒ abuse vectors.
- Geo search done with naive Haversine over the whole table on every request.
- Single currency hardcoded (or treating multiple currencies as the same number).
- No fraud signals on first transaction of new sellers.

## Context7 verification

Marketplace is the shape with the most third-party providers. Each (KYC, payouts, fraud, mapping, FX) is a separate Context7 verification. G9 is likely on at least one — be ready to fire G9-DISCOVER multiple times.

## What MUST NOT live in this file

Vendor names (no "Stripe Connect", no "Onfido", no "Mapbox"), version numbers, regional provider names.
