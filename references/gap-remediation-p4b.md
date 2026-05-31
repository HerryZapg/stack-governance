# P4B — Lockfiles Python + log Context7

Objetivo: cerrar la brecha entre **pins aprobados** y **lo que instala el resolver** (uv/poetry), y añadir **trazabilidad append-only** de llamadas Context7 sin depender del honor del agente.

**Prerequisito:** P4A (G4-MECH) Done.

---

## Alcance P4B

| ID | Entrega | Criterio |
|----|---------|----------|
| P4B-1 | `lockfile_index.py` — `uv.lock` | `[[package]]` / `[[distribution]]` vía `tomllib` |
| P4B-2 | `lockfile_index.py` — `poetry.lock` | TOML moderno + regex fallback `[[package]]` |
| P4B-3 | `stack_contract --with-lockfiles` | LOCKFILE DRIFT para Python + npm |
| P4B-4 | `manifest_snapshot` | Hash `uv.lock`, `poetry.lock` |
| P4B-5 | `stack_c7_log.py` | JSONL append + `validate` vs `library_ids` |
| P4B-6 | `stack_audit_validate` | `--with-c7-log` / `STACK_C7_LOG_STRICT=1` |
| P4B-7 | Smoke + docs + scaffold | `run_smoke` uv fixture; `contract-check.md` |

**Fuera de P4B:** hooks Cursor que capturen MCP automáticamente; Turbo catalog; evals 1–9 subagentes.

---

## Diseño lockfiles

`index_lockfiles(repo)` devuelve `dict[package_name, (version, source)]` unificando:

- `package-lock.json` (existente)
- `uv.lock` (TOML, tablas `package` o `distribution`)
- `poetry.lock` (TOML o regex)

`check_lockfile_drift` sin cambios de firma — compara pin npm/python por nombre de paquete.

Resumen contract:

```text
[contract] checked N pins — …, 1 uv.lock, 0 poetry.lock
```

---

## Diseño log Context7

Archivo: `docs/stack-c7-log.jsonl` (una línea JSON por llamada MCP).

Campos mínimos:

```json
{"schema_version":1,"ts":"2026-05-25T12:00:00Z","tool":"query-docs","package":"fastapi","library_id":"/fastapi/fastapi","note":"optional"}
```

Comandos:

```powershell
py -3 scripts/lib/stack_c7_log.py append --package fastapi --tool query-docs --library-id /fastapi/fastapi
py -3 scripts/lib/stack_c7_log.py validate --repo .
```

`validate`: cada `library_ids` en `approved-pins` debe tener ≥1 línea con mismo `library_id` y `tool` ∈ {`query-docs`, `resolve-library-id`}.

Integración: `stack_audit_validate --with-c7-log` o env `STACK_C7_LOG_STRICT=1`.

---

## Ritual agente (S1–S3)

Tras cada `query-docs` / `resolve-library-id` exitoso:

```powershell
py -3 scripts/lib/stack_c7_log.py append --package <pkg> --tool query-docs --library-id /org/lib
```

Antes de `stack approved`:

```powershell
py -3 scripts/lib/stack_c7_log.py validate --strict
```

Tras `uv sync` / `uv lock`:

```powershell
py -3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict --with-lockfiles
```

---

## Estado

| Item | Estado |
|------|--------|
| P4B plan | Done |
| P4B-8 Cursor `afterMCPExecution` hook | Done — `templates/hooks/after-mcp-context7-log.py` |
| P4B-9 `uv.lock` en repo pm | Done — `uv lock` generado |
| Implementación | Done |
