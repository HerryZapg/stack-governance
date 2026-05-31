# Plan de remediación — gaps prioritarios (stack-governance)

Documento de ejecución alineado con el ritual: `install_toolchain` → `@stack-governance` → `continuar stack` → `stack approved` → `stack_close` → implementación → `check-env` / `stack_contract --strict`.

## Estado objetivo por gap

| ID | Gap | Prioridad | Solución mecánica | Criterio de aceptación |
|----|-----|-----------|-------------------|------------------------|
| G1 | Sin `approved-pins.json` el contract no corre | P0 | Gate + `stack_close` exigen escribir el archivo; `check-env` skip explícito pre-approval | Tras `stack approved`, existe `docs/approved-pins.json`; `check-env` ejecuta contract |
| G2 | `stack_close` llamaba contract sin `--strict` | P0 | `run_contract(..., strict=manifests_present)` | Exit 1 en close si DRIFT/MISSING con manifests |
| G3 | Claves pins ≠ nombres manifest (`java` vs `java.version`) | P0 | Doc `contract-check.md` + ejemplo; agente copia keys del indexer | `stack_contract` sin MISSING por clave mal nombrada en ritual estándar |
| G4 | Comparación literal `^` vs pin fijo | P1 | `version_match.py` + `packaging` si disponible | `14.2.15` approved + `^14.2.15` en manifest → OK |
| G5 | Monorepo: first package.json wins oculta conflictos | P1 | `index_npm_all` + líneas `[contract] CONFLICT` | Dos versiones distintas de `react` → exit 1 o WARN en check |
| G6 | `pyproject.toml` fuera del contract | P1 | `index_pyproject` en `manifest_index` | Pin `fastapi` en approved matchea `pyproject.toml` |
| G7 | Maven BOM sin `<version>` | P2 | Documentar límite; opcional leer `dependencyManagement` | Defer — propiedades y deps con version sí indexan |
| G8 | Evals solo miden prosa | P1 | Casos 10–12 en `evals.json` + fixtures `scripts/lib/contract_fixtures/` | Scripts documentados con exit codes esperados |
| G9 | S0–S3 sin enforcement mecánico | P4A | `stack_audit_validate.py` + gate/close/c7-state | `resolved` sin `library_id` → exit 1 strict; ver `gap-remediation-p4a.md` |
| G10 | C7 cupo / turnos impredecibles | P4C | `stack_c7_planner.py` | Plan JSON + registry batch; ver `gap-remediation-p4c.md` |
| G11 | Close/S6 teatro | P4C | close report + S6 file + gate verify | `stack-close-report.json` ok required |
| G12 | Deps mid-MVP | P4C | `stack_unapproved` + `--block-unapproved` | check-env exit 1 UNAPPROVED |

## Fase P4C — Implementado (ver `references/gap-remediation-p4c.md`)

| ID | Estado |
|----|--------|
| P4C-1 stack_c7_planner | Done |
| P4C-2 stack_unapproved + contract flag | Done |
| P4C-3 stack_close report + S6 bootstrap | Done |
| P4C-4 stack_gate close verify | Done |
| P4C-5 check-env block unapproved + gate | Done |
| P4C-6 evals 18–20 + run_p4c_smoke | Done |

---

## Fase P0 — Cierre y contrato estricto

### P0.1 `stack_close.py` → contract estricto con manifests

**Archivo:** `scripts/stack_close.py`  
**Función:** `run_contract(repo, approved_path, dry_run, *, strict: bool)`  

**Lógica:**

1. Tras `build_manifest_index(repo)`, si `flat_index` no vacío → `strict=True`.
2. Si no hay manifests → `strict=False` (bootstrap previo a `package.json`).
3. Pasar `strict` a `check_contract(..., strict=strict)`.
4. Checklist S4d: texto "strict when manifests present".

**Exit:** `contract_code == 1` → `main` return 1 (ya existe).

### P0.2 Documentación pin keys

**Archivos:** `references/contract-check.md`, `templates/docs/approved-pins.example.json` (campo `_pin_key_rules` comentario en doc), gate sin cambio.

**Reglas:**

- npm: nombre exacto del paquete (`next`, `@ai-sdk/anthropic`).
- pom: `artifactId`, clave en `<properties>`, o parent `artifactId`.
- python: nombre en `[project.dependencies]` / `dev` (sin extras PEP 508 en la key).
- monorepo scoped: `apps/web:next` (prefijo ruta sin `package.json`).

### P0.3 Repo `pm`

- Copiar libs actualizadas vía `scaffold_repo` o sync manual de `manifest_index`, `stack_contract`, `version_match`, `stack_close` reference en docs.

### P0.4–P0.6 (post-evaluación) — ver `references/gap-remediation-p0.md`

| ID | Estado |
|----|--------|
| P0-A `minimal-ritual.md` sync | Done |
| P0-B `stack_close` + `scaffold_repo` en LAYOUT | Done |
| P0-B2 `resolve_bundle_root()` en `stack_close.py` | Done |
| P0-C CI frontend contract (`pm`) | Done |
| P0-D `--with-ci` contract en todos los jobs con checkout | Done |
| P0-E docs repo-local close path | Done |

---

## Fase P1 — Indexer unificado y contract inteligente

### P1.1 `manifest_index.py`

**Nuevas funciones:**

| Función | Responsabilidad |
|---------|-----------------|
| `parse_toml_dependency_lines` | Mover desde discover (única fuente) |
| `index_npm_all(root)` | `dict[name, list[(spec, src)]]` |
| `npm_conflicts(all)` | Lista human-readable |
| `index_pyproject(root)` | Todas las `pyproject.toml` |
| `parse_pin_key(key)` | `(scope\|None, dep_name)` |
| `lookup_dep(key, index_result)` | Resuelve scoped o flat |
| `build_manifest_index(root)` | Retorna `ManifestIndexResult` dataclass |

**`ManifestIndexResult`:**

- `flat: dict[str, tuple[str, str]]` — primera ocurrencia (compat)
- `npm_all`, `pyproject_all`, `pom` merged en `flat`
- `conflicts: list[str]`
- `pkg_files`, `pom_files`, `pyproject_files`

### P1.2 `version_match.py`

- `versions_match(approved, found) -> bool`
- Exact match → True
- Rango en manifest (`^`, `~`, `>=`) → `packaging.specifiers` si import OK
- Fallback regex semver mínimo sin dependencia externa

### P1.3 `stack_contract.py`

- Usar `ManifestIndexResult` + `versions_match`
- Emitir `[contract] CONFLICT` antes de DRIFT para keys sin scope
- Scoped pins: solo el `package.json` bajo `scope/`
- Contador incluye `N pyproject.toml`
- `--strict`: MISSING → exit 1 (sin cambio semántico)

### P1.4 `stack_check.py`

- Tras indexar npm, si `conflicts`: `@WARN` por cada conflicto (no fail salvo `--ci` opcional futuro)

### P1.5 `stack_discover.py`

- Importar `parse_toml_dependency_lines` desde `manifest_index` (eliminar duplicado local)

### P1.6 Evals 10–12

| ID | Nombre | Qué valida el agente |
|----|--------|---------------------|
| 10 | contract-strict-missing | Ejecutar fixture con pin MISSING + `--strict` → mencionar exit 1 |
| 11 | contract-semver-drift-ok | `^14.2.15` vs approved `14.2.15` → pass |
| 12 | contract-monorepo-conflict | Dos `react` distintos → CONFLICT en salida |

### P1.7 Fixtures

`scripts/lib/contract_fixtures/README.md` + mini repos o instrucción inline en eval prompt.

### P1.8–P1.12 (sesión P1) — ver `references/gap-remediation-p1.md`

| ID | Estado |
|----|--------|
| P1-1 CONFLICT semver-aware | Done |
| P1-2 stack_check CI → ERR on CONFLICT | Done |
| P1-3 `run_mechanical_evals.py` | Done |
| P1-4 `STACK_REQUIRE_APPROVED` en check-env | Done |
| P1-5 hook pre-commit template | Done |
| P1-6–P1.7 pm `stack:verify` + sync | Done |

---

## Fase P2 — Implementado (ver `references/gap-remediation-p2.md`)

| ID | Estado |
|----|--------|
| P2-1 Maven BOM / dependencyManagement | Done (`maven_index.py`) |
| P2-2 Doc limites BOM remoto | Done (`contract-check.md`) |
| P2-3 manifest_guard (G9 ligero) | Done |
| P2-4 CI workflow plantilla | Done (`stack-governance-contract.yml`) |
| P2-5 pnpm-workspace filter | Done |
| P2-6 evidence honesty warning en stack_close | Done |
| P2-7 smoke test Maven | Done |
| P2-8 require-approved (P1) | Done |

---

## Fase P3 — Implementado (ver `references/gap-remediation-p3.md`)

| ID | Estado |
|----|--------|
| P3-1 lockfile contract | Done |
| P3-2 maven effective (opt-in) | Done |
| P3-3 manifest snapshot hash guard | Done |
| P3-4 stack_gate.py | Done |
| P3-5 snapshot on stack_close | Done |
| P3-6 smoke + CI | Done |

## Orden de implementación (esta sesión)

1. `version_match.py`
2. `manifest_index.py` (pyproject, conflicts, scoped)
3. `stack_contract.py`
4. `stack_close.py` (strict)
5. `stack_discover.py` (import toml parser)
6. `stack_check.py` (conflict warnings)
7. Docs + evals + fixtures README
8. Sync `pm/pm/scripts/lib/*`

## Verificación manual

```powershell
cd "<repo-con-package.json>"
py -3 "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\lib\stack_contract.py" . docs/approved-pins.json --strict

py -3 "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\stack_close.py" `
  --repo (Get-Location) --pins docs/approved-pins.json --dry-run
```

Esperado post-P0/P1: close dry-run muestra strict; semver no false-positive DRIFT; monorepo muestra CONFLICT.
