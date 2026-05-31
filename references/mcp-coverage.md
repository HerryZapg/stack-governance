# MCP coverage protocol (G9 + G9-DISCOVER)

> What to do when Context7 cannot give a confident answer about a technology.

## Why this file exists

Context7 is the skill's primary source of truth for current versions, recommended libraries, and deprecation status. It is good but not exhaustive. Some vendors are not indexed; some packages have stale docs in C7 even though the upstream project moved on; some queries return an ambiguous match for a different product.

If the agent silently accepts whatever C7 returns, the user gets a recommendation built on stale data. That is the failure mode this file prevents.

## When to fire G9

The agent fires G9 for a specific technology — not for the whole flow — when any of the following is true after a Context7 call:

| Trigger | What it looks like |
|---------|--------------------|
| `resolve-library-id` returns no match | Empty result or "no library found" for a query that should resolve |
| `query-docs` returns empty / no support information | Library resolved, but docs are absent or generic |
| Match resolved but to a different product | E.g. asked for "Stripe SDK Python" and got a community wrapper |
| Docs returned, but no recent versions listed | Suggests C7 has not refreshed for that library |
| Versions array is missing or trivial (1 item) | Probable partial indexing |
| Status field is absent or ambiguous | Cannot tell active/maintenance/EOL |

The agent should be conservative: if uncertain whether to fire G9, fire it. A false positive costs a question to the user; a false negative ships a stale recommendation.

## What G9 does (in order)

```
1. Mark the piece as `unverified` in the recommendation set.
2. Emit a yellow [MCP-COVERAGE] banner with: tech name, why C7 was insufficient.
3. Run G9-DISCOVER (next section).
4. Present the user with options (a/b/c/d) and STOP advancing on this piece
   until they decide.
```

The rest of the flow (other pieces, other layers) keeps moving. Only this piece is blocked.

## G9-DISCOVER (auto meta-search for an MCP)

The premise: if Context7 doesn't cover technology X, maybe a more specialized MCP does. Rather than tell the user "I don't know, sorry", the agent uses Context7 itself to look for documentation about MCPs that cover X. Context7 indexes general documentation, including MCP marketplaces and vendor docs.

Queries the agent runs (in order, stopping at first useful result):

1. `"MCP server for <X>"` — general MCP marketplace docs
2. `"<vendor name> MCP integration"` — direct vendor MCP if it exists
3. `"Model Context Protocol <X>"` — alternative phrasing
4. `"<X> documentation MCP"` — fallback

For each, the agent reports back to the user one of:

- **A specific MCP found**, with name, repository or marketplace URL, and a one-line description.
- **No MCP found via Context7**, with a recommendation to search manually (mcpmarket.com, github.com/modelcontextprotocol/servers, awesome-mcp curated lists).

## What the agent shows the user

```
[MCP-COVERAGE] Tecnología: <X>
  Motivo: <one of: resolve-failure, empty-docs, stale-docs, ambiguous-id, no-versions, no-status>
  Estado: unverified — esta pieza queda excluida del ground truth.

  G9-DISCOVER (Context7 meta-search):
    "MCP server for <X>"            → <result>
    "<vendor> MCP integration"       → <result>
    [stop at first useful match]

  Candidatos detectados:
    - <name> — <url> — <one-line description>
    [or: ninguno encontrado vía Context7; sugerencia: buscar en
     mcpmarket.com o awesome-mcp manualmente]

  ¿Cómo procedemos para <X>?
    (a) Espero y verifico manualmente: <official_docs_url si lo tienes en mente>
    (b) Sustituyo por una alternativa del mismo shape verificada en C7
        (te puedo proponer una si esto es greenfield)
    (c) Instalo el MCP <name> y reintenta la consulta
    (d) Acepto el riesgo: marca esta pieza como 'unverified' en el plan final
        y registra una nota técnica en el repo

  No avanzo con esta pieza hasta tu decisión.
```

If the user chose (b) "sustituye", the agent does **not** propose a substitute unilaterally — it surfaces 1-2 alternatives that Context7 confirms are current and asks the user to confirm before adopting one. This preserves the principle that the agent doesn't decide product choices alone.

If the user chose (c) "instalo el MCP", the agent waits and on next turn reruns the original Context7 query to verify the new MCP fills the gap.

If the user chose (d) "acepto el riesgo", the piece stays in the plan tagged `unverified`, and the agent recommends opening an issue / decision record in the repo so the choice is auditable.

## What G9 is NOT

- It is **not a circuit breaker** for the whole skill. Other pieces continue.
- It is **not a license to invent** a substitute. The agent can suggest alternatives only after they too pass Context7 verification.
- It is **not** triggered by user disagreement ("I don't like this recommendation"). That's a conversation, not coverage failure.

## Examples of how this looks in practice

**Example A — fintech-backend, payment SDK**:
- Agent asks C7 for `"Stripe Python SDK current"`.
- C7 returns library_id, version, recent updates ⇒ no G9. Continues.

**Example B — fintech-backend, KYC provider**:
- Agent asks C7 for `"<regional KYC vendor> Python SDK current"`.
- C7 returns no match.
- G9 fires. G9-DISCOVER asks `"MCP server for <regional KYC vendor>"` — finds none. Asks `"<vendor> MCP integration"` — finds a community MCP.
- Agent shows banner, tells the user the community MCP exists (with URL), asks (a/b/c/d).

**Example C — ai-app, LLM provider**:
- Agent asks C7 for `"<provider> Python SDK current"`.
- C7 returns library_id but the docs are 24 months old and only one version listed.
- G9 fires (stale-docs + no-versions). G9-DISCOVER finds the vendor's own MCP listed in their docs.
- Agent shows banner, recommends installing the vendor MCP for fresher data.
