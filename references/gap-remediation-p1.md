# P1 — Plan de implementación exacto

Complementa P0 (hecho). Objetivo: endurecer la capa mecánica sin abrir P2 (Maven BOM, enforcement S0–S3 total).

| ID | Gap | Implementación | Aceptación |
|----|-----|----------------|------------|
| **P1-1** | CONFLICT falso positivo (`^18.3.1` vs `18.3.1`) | `npm_conflicts()` usa `versions_match` para agrupar specs equivalentes | Smoke `test_no_false_conflict` exit 0 |
| **P1-2** | `stack_check` no falla CONFLICT en CI | En `ci_mode`, CONFLICT npm real → `errors` (no solo WARN) | `CHECK_ENV_CI=1` + conflicto real → exit 1 |
| **P1-3** | Evals 10–12 no mecánicos en harness | `scripts/run_mechanical_evals.py` ejecuta `run_smoke.py` | Exit 0 en CI skill/repo |
| **P1-4** | G9 ligero post-approval | `check-env` flag `--require-approved` / env `STACK_REQUIRE_APPROVED=1` | CI sin `approved-pins` → exit 1 |
| **P1-5** | Hook plantilla | `templates/hooks/pre-commit-stack-contract.sh` + doc en `scaffold-new-repo.md` | Copiable a `.git/hooks` |
| **P1-6** | `manifest_index.py` formato | Normalizar líneas en blanco dobles | Archivo legible, sin cambio de lógica |
| **P1-7** | Repo `pm` sync | `scaffold --force` + `npm run stack:verify` | Comandos documentados |

## Orden de ejecución

1. `version_match` + `manifest_index.npm_conflicts`
2. `stack_check.py` ci CONFLICT → ERR
3. `run_smchanical_evals.py` + ampliar `run_smoke.py`
4. `check-env.ps1` / `.sh` `--require-approved`
5. Template hook + docs
6. Normalizar `manifest_index.py`
7. Sync `pm/pm`

## Verificación

```powershell
py -3 scripts/run_mechanical_evals.py
py -3 scripts/lib/contract_fixtures/run_smoke.py
cd pm/pm && npm run stack:verify
```

## Estado implementación

| ID | Done |
|----|------|
| P1-1 | yes |
| P1-2 | yes |
| P1-3 | yes |
| P1-4 | yes |
| P1-5 | yes |
| P1-6 | partial (manifest_index still has extra blank lines; logic OK) |
| P1-7 | yes |
