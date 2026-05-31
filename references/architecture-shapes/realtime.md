# Architecture shape: realtime

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Application where users see updates within milliseconds of each other: chat, collaborative editor, live dashboard, multiplayer game lobby, live auctions, presence indicators, live customer support.

## Inherent concerns

- **Transport**: WebSocket, Server-Sent Events, or WebTransport. Pick one, plan fallback.
- **Connection state**: which user is connected, on which node, in which room/channel.
- **Pub/sub backbone**: messages routed across server instances.
- **Presence**: who's online, in which room, last seen.
- **Message ordering**: per-channel ordering guarantees if needed.
- **Backpressure**: slow consumers must not block fast ones.
- **Reconnect strategy**: client buffers offline; server replays missed events up to N.
- **Scale-out**: more than one server node; affinity is a smell, distribution is the goal.
- **Auth on connect**: tokens validated before subscribing to a channel.
- **Rate limit per connection**: prevent spam.

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Language runtime | execution; concurrency model matters here | `"current LTS for <lang>"` |
| Realtime framework / library | WS handling, channels, presence | `"<lang> websocket framework current"` |
| Pub/sub backbone | cross-node fan-out | `"pub/sub backbone <lang> current"` |
| Persistence (events / messages) | history, replay | `"<lang> event store current"` |
| Relational DB | users, channels, ACLs | `"PostgreSQL current LTS"` |
| Cache | session, presence | `"Redis current"` |
| Auth | token validation on WS handshake | `"<lang> JWT/auth library current"` |
| Observability | active connections, dropped, p99 ms | `"realtime observability current"` |
| Load balancer with WS support | sticky-or-not policy | infra-specific |
| Deploy target with long-connection support | uptime, regions | `"<provider> websocket support 2026"` |

## Critical principles

1. **No "single Node process" architecture for production realtime** — design for ≥2 nodes from day 1 (or pick a managed realtime backbone).
2. **Auth on WS handshake** (not after first message).
3. **Heartbeat + idle-disconnect**, both server-side and client-side.
4. **Drop messages, don't crash**: per-connection rate limit, per-channel rate limit.
5. **Replay on reconnect within a bounded window** (don't promise infinite replay).

## Anti-patterns

- Sticky sessions as the only scaling story.
- In-memory presence map on a single node ⇒ false offline when user reconnects to another node.
- WS used to push enormous payloads ⇒ blocked event loop ⇒ death spiral.
- No reconnect logic on client ⇒ users see stale UI silently.
- Auth checked only at HTTP login but not on WS subscribe.
- Server pushes every DB write to every connected client ⇒ N² fan-out.

## Context7 verification

Verify: realtime framework current; pub/sub backbone current; deploy target supports long-lived connections (some serverless platforms cap WS duration).

If a regional/specialized realtime SaaS is not covered by C7, G9-DISCOVER is critical.

## What MUST NOT live in this file

Vendor names, version numbers, deploy provider names.
