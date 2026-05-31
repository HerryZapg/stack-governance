# Architecture shape: ai-app

> Shape-only. No product names. Specific tech is resolved via Context7 in B5.

## When this shape applies

Application that calls an LLM, embedding model, or multimodal model as a core feature: chatbots, RAG over documents, agents with tools, classification pipelines, summarization services, code assistants.

## Inherent concerns

- **Prompt versioning**: prompts are code; track versions, A/B them, log which version produced which output.
- **Cost tracking**: tokens in/out per call, per user, per feature; budgets.
- **Latency budget**: streaming for user-facing, batched for offline.
- **Rate limits + retries with backoff**: provider 429s are common.
- **Eval suite**: regression tests with golden outputs, not "vibe checks".
- **Prompt injection / jailbreak defense**: separate untrusted user content from system instructions.
- **Vector store consistency**: re-embed when the model changes; track embedding model version per row.
- **Output validation**: structured outputs (JSON schema) checked before downstream use.
- **PII redaction** before storing prompts/outputs.
- **Fallback chain**: secondary provider when primary is down or rate-limited.

## Required pieces (abstract)

| Piece | Concern it solves | Sample Context7 query |
|-------|-------------------|------------------------|
| Language runtime | execution | `"current LTS for <lang>"` |
| LLM provider SDK | model calls + streaming | `"<provider> <lang> SDK current"` |
| Embedding model + SDK | vector representations | `"<provider> embedding model current"` |
| Vector DB | similarity search at scale | `"<vector-db> current"` |
| Prompt management | versioning, A/B | `"prompt management <lang> current"` |
| Eval framework | regression tests | `"LLM evals framework <lang> current"` |
| Observability for LLMs | trace spans, token counts, cost | `"LLM observability current"` |
| Queue | async batch jobs (embeddings, evals) | `"<lang> task queue current"` |
| Cache | dedupe identical calls, semantic cache | `"semantic cache <lang> current"` |
| Web framework | API surface, streaming responses | `"<lang> web framework streaming current"` |
| Relational DB | conversations, users, audit | `"PostgreSQL current LTS"` |

## Critical principles

1. **No raw user content concatenated into the system prompt** (separator markers + role discipline).
2. **Token budget enforced server-side**, not by the model.
3. **Every model call instrumented**: provider, model id, prompt version, tokens in/out, latency, cost.
4. **Output schema validation** for any agentic action (function call) before executing it.
5. **Embeddings tagged with model version** so you can detect mismatch on retrieval.

## Anti-patterns to flag

- "Just use the latest model": no model id pinning ⇒ silent regressions.
- No eval suite ⇒ "we'll know if quality drops" (you won't).
- Streaming SSE without a heartbeat ⇒ idle connections drop.
- Conversation history stored without truncation strategy ⇒ context window blow-up + cost explosion.
- Function-calling without input validation on the function args ⇒ tool injection.
- Vector DB queried without re-embedding when model changes.

## Context7 verification (B5)

Specially relevant here: **provider model IDs evolve fast**. The agent must consult Context7 for the *current* recommended model variants, not memory. Same for SDK versions (LLM SDKs often have breaking changes between minors).

If a provider is not covered by Context7, G9 + G9-DISCOVER is mandatory; this is a domain where staleness is most damaging.

## What MUST NOT live in this file

Specific provider names, model IDs, vector DB names, SDK versions.
