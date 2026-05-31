# Context7 status meanings

Each entry in `docs/stack-advisory.json::context7_overrides` carries a `status`. The wrapper scripts (`check-env.*`) translate the status into a terminal banner.

| status | Terminal output | When to set it | Required fields |
|--------|-----------------|----------------|-----------------|
| `resolved` | green/OK | Context7 `query-docs` ran this audit (or prior turn cited in chat) | `context7.library_id` (path `/org/lib`), `recommended`, `resolved_at` |
| `pending` | INFO (no banner) | Discovered but not yet reviewed this turn, greenfield piece not yet queried (G4-ext), or deferred due to C7 budget (`continuar stack`) | none — placeholder only |
| `registry` | INFO (chat table only) | Pin exists per `npm view` / `pip index` this turn; no `query-docs` — not API-safe for migrations | `evidence_command`, `observed_version` |
| `unresolved` | yellow `CONTEXT7` | Context7 looked up but could not confirm a recommendation (e.g. private SDK, brand-new tool) | `last_reviewed`, `note` (why it failed) |
| `unverified` | yellow `MCP-COVERAGE` | G9 fired: Context7 insufficient for this piece; piece excluded from ground truth until user decides | `note`, optional `g9_discover_queries` |
| `manual` | INFO | Provider/CLI/service that Context7 cannot govern (e.g. Docker engine, OS package, OpenRouter API) | `note`, optional `docs_url` |
| `skipped` | INFO | Intentionally out of scope for this repo (e.g. internal-only tool) | `reason` |

## Hard rule (G4-MECH)

Never set `context7.status: resolved` without a valid `context7.library_id` (starts with `/`, not `latest`/`current`). Enforced by:

```powershell
py -3 scripts/lib/stack_audit_validate.py --repo . --phase pre-approve --strict
```

After **`stack approved`**, `stack_close.py` fails if `approved-pins.json` has `evidence.resolved` without matching `library_ids` (unless `--allow-theater`).

## Sample `stack-advisory.json` (nested `context7`)

```json
{
  "schema_version": 3,
  "last_reviewed": "2026-05-24",
  "context7_overrides": {
    "fastapi": {
      "package": "fastapi",
      "recommended": ">=0.115,<0.120",
      "context7": {
        "status": "resolved",
        "library_id": "/fastapi/fastapi",
        "resolved_at": "2026-05-24",
        "failure_reason": null
      }
    },
    "openrouter": {
      "context7": {
        "status": "manual",
        "library_id": null,
        "failure_reason": "Provider API; verify https://openrouter.ai/docs"
      }
    },
    "internal-cli": {
      "context7": {
        "status": "unresolved",
        "library_id": null,
        "failure_reason": "Context7 returned no candidates."
      }
    }
  }
}
```

## When the agent must use Context7 vs not

- Use Context7 for libraries, frameworks, SDKs, CLI tools, and cloud services published in package registries.
- Skip Context7 for: private packages, infra (Docker engine itself), language standards (HTML/CSS — link the WHATWG/MDN baseline manually).

## Yellow banners (skill v3.1)

| Banner | Meaning | Skill rule |
|--------|---------|------------|
| `REQUIREMENTS GAP` | Required capability missing from manifests | MODE A, phase A4 |
| `CONTEXT7` | At least one advisory entry is `unresolved` | Layer 3 / A5 |
| `MCP-COVERAGE` | Context7 cannot give a confident answer for a piece; G9-DISCOVER may have run | G9 — see `references/mcp-coverage.md` |
| `WARNING` | Machine below floor, missing tooling, or stale advisory | MODE A, phase A6 |
| `LEGACY` | Context7 reports EOL/deprecated/maintenance-only for detected tech | G6 — phases A3 / B3 |

`MCP-COVERAGE` is different from `CONTEXT7`: the former means "we could not establish ground truth for this specific technology"; the latter means "we looked it up but could not pin a version." When G9 fires, set status `unverified` and follow the protocol in `mcp-coverage.md` — do not downgrade to `resolved` or invent a substitute without a new Context7 call the user approves.

## Refresh cadence

- Per skill instruction: refresh advisory after any dependency change in manifests, or when an entry is older than ~30 days (`last_reviewed` field).
- The wrapper scripts emit a yellow `WARNING` if the advisory is stale, separate from `CONTEXT7` and `MCP-COVERAGE`.
