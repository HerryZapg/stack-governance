# P2 — Plan de implementación (valor real al skill global)

Objetivo: cerrar brechas en **proyectos productivos complejos** (Java BOM, monorepo, CI, guard pre-aprobación) sin sustituir Context7 (S0–S3 siguen siendo agente + C7).

## Filosofía (alineación)

| Fase | P2 aporta |
|------|-----------|
| Dinámico (S0–S3) | `manifest_guard` alerta si manifests cambian sin re-`stack approved` |
| Contrato (S4–S6) | Maven `dependencyManagement` + deps sin `<version>` indexables |
| Producción | Job CI reutilizable + `stack:verify` ampliado |

## Gaps P2 → solución

| ID | Gap | Implementación | Aceptación |
|----|-----|----------------|------------|
| **P2-1 G7** | Maven BOM / deps sin version | `maven_index.py`: properties, `${…}` resolve, `dependencyManagement`, deps resueltas | Fixture POM: `spring-boot-starter-web` sin version + DM → indexado |
| **P2-2** | Límite BOM remoto | Doc: import scope no descarga Maven Central; BOM en repo sí | `contract-check.md` sección Maven |
| **P2-3 G9 ligero** | S0–S3 honor system | `manifest_guard.py` + env `STACK_MANIFEST_GUARD=1` en check-env | Manifest más nuevo que `approved-pins` → exit 1 |
| **P2-4** | CI fragmentado | `templates/github/workflows/stack-governance-contract.yml` + scaffold copy | Un workflow path-filtered reutilizable |
| **P2-5** | pnpm monorepo ruido | `pnpm-workspace.yaml` → limitar `package.json` indexados | Repo con workspace no indexa `examples/` fuera del workspace |
| **P2-6** | Evidencia C7 teatral | `stack_close.py`: warning si `evidence.resolved` sin `library_id` | Checklist línea advisory warning |
| **P2-7** | Harness Java | `run_smoke.py::test_maven_dependency_management` | smoke exit 0 |
| **P2-8** | pm sync | scaffold `--force` + `STACK_MANIFEST_GUARD` opcional en CI | `npm run stack:verify` OK |

## Archivos

| Archivo | Acción |
|---------|--------|
| `scripts/lib/maven_index.py` | **nuevo** |
| `scripts/lib/manifest_index.py` | delegar `index_one_pom` → maven_index |
| `scripts/lib/manifest_guard.py` | **nuevo** |
| `scripts/check-env.ps1` / `.sh` | llamar guard si env |
| `scripts/stack_close.py` | warning evidence |
| `templates/github/workflows/stack-governance-contract.yml` | **nuevo** |
| `scripts/scaffold_repo.py` | LAYOUT + `--install-ci-workflow` |
| `references/contract-check.md` | Maven BOM |
| `contract_fixtures/run_smoke.py` | test maven |

## Fuera de alcance P2 (P3)

- Descargar BOM desde Maven Central (`mvn help:effective-pom`)
- Lockfiles en contract
- Bloqueo de herramientas del agente (solo guard + CI)

## Verificación

```powershell
py -3 scripts/run_mechanical_evals.py
py -3 scripts/lib/manifest_guard.py --repo .   # tras tocar package.json
py -3 scripts/scaffold_repo.py --target <repo> --force --install-ci-workflow
```

## Estado implementación

| ID | Done |
|----|------|
| P2-1 | yes |
| P2-2 | yes |
| P2-3 | yes |
| P2-4 | yes |
| P2-5 | yes |
| P2-6 | yes |
| P2-7 | yes |
| P2-8 | yes (via P1 + pm sync) |
