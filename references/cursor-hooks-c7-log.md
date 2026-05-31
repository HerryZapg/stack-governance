# Cursor hook — automatic Context7 log (P4B)

Append each Context7 MCP call to `docs/stack-c7-log.jsonl` without relying on the agent to run `stack_c7_log.py append` manually.

## Install (per repo)

```powershell
# From skill bundle (after install_toolchain / scaffold_repo):
Copy-Item "$env:USERPROFILE\.cursor\skills\stack-governance\templates\hooks\after-mcp-context7-log.py" `
  -Destination ".cursor\hooks\after-mcp-context7-log.py"
Copy-Item "$env:USERPROFILE\.cursor\skills\stack-governance\templates\hooks\hooks.stack-governance.example.json" `
  -Destination ".cursor\hooks.json"
```

Or enable via scaffold:

```powershell
py -3 scripts/scaffold_repo.py --target . --install-cursor-hooks
```

Restart Cursor (or reload window) after adding `hooks.json`.

## Behavior

| MCP tool | Logged fields |
|----------|----------------|
| `resolve-library-id` | `libraryName` → package; `library_id` parsed from result |
| `query-docs` | `libraryId` from input |

- **Fails open** — hook always exit 0; never blocks MCP.
- Uses `scripts/lib/stack_c7_log.py` when present; else writes JSONL directly.
- Repo root from `workspace_roots` in hook payload (first path with `scripts/lib/stack_c7_log.py` or `docs/`).

## Validate

```powershell
py -3 scripts/lib/stack_c7_log.py validate --repo . --strict
# or
STACK_C7_LOG_STRICT=1 npm run stack:c7-log
```

## Limitations

- Only fires when Cursor runs MCP through the Agent (hook event `afterMCPExecution`).
- Does not capture Context7 if the model never calls MCP (honor system for S1 table still applies).
- `result_json` shape may change; hook uses regex fallback for `/org/project` ids.
