# P3 — Plan de implementación (producción real, skill global)

Objetivo: cerrar la brecha entre **“contrato en manifests”** y **“lo que realmente se instala”**, y entre **“guard por mtime”** y **“guard por contenido”**, sin reemplazar Context7.

## Filosofía

| Capa | P3 aporta |
|------|-----------|
| S3→S4 | `stack-manifest-snapshot.json` con SHA256 de manifests + lockfiles al cerrar |
| S4–S6 | Contract opcional vs `package-lock.json` (`--with-lockfiles`) |
| Java prod | `mvn help:effective-pom` opcional (`STACK_MAVEN_EFFECTIVE=1`) |
| Equipo/CI | `stack_gate.py` + `STACK_ENFORCE_APPROVAL=1` bloquea sin `approved-pins` |

## Gaps → solución

| ID | Gap | Implementación | Aceptación |
|----|-----|----------------|------------|
| **P3-1** | Lockfiles fuera del contract | `lockfile_index.py` + `stack_contract --with-lockfiles` | Pin `next` + lock `16.1.6` → OK; drift lock vs pin → DRIFT |
| **P3-2** | Maven BOM remoto | `maven_effective.py`: `mvn help:effective-pom` si `mvn` en PATH | Env on → indexa deps efectivas; off → skip sin fallo |
| **P3-3** | Guard solo mtime | `manifest_snapshot.py` + guard por hash | Cambiar 1 byte en package.json → FAIL sin re-approve |
| **P3-4** | Sin gate pre-scaffold mecánico | `stack_gate.py` + `STACK_ENFORCE_APPROVAL=1` | Sin approved-pins → exit 1 |
| **P3-5** | Snapshot en close | `stack_close` escribe `docs/stack-manifest-snapshot.json` | Tras close, snapshot existe |
| **P3-6** | CI / verify | `run_mechanical_evals` + smoke snapshot/lockfile | exit 0 |
| **P3-7** | Docs + scaffold | `contract-check.md`, LAYOUT, workflow env | Copia a repos |

## Archivos

| Archivo | Acción |
|---------|--------|
| `scripts/lib/lockfile_index.py` | nuevo |
| `scripts/lib/manifest_snapshot.py` | nuevo |
| `scripts/lib/maven_effective.py` | nuevo |
| `scripts/lib/manifest_guard.py` | snapshot-first |
| `scripts/lib/stack_contract.py` | `--with-lockfiles` |
| `scripts/lib/manifest_index.py` | merge effective pom opcional |
| `scripts/stack_gate.py` | nuevo |
| `scripts/stack_close.py` | write snapshot |
| `templates/github/workflows/stack-governance-contract.yml` | lockfile step opcional |
| `contract_fixtures/run_smoke.py` | tests |

## Fuera de P3 (P4)

- Bloqueo IDE del agente (hooks Cursor)
- `uv.lock` / `poetry.lock` parse completo
- Descarga automática BOM sin `mvn` instalado

## Verificación

```powershell
py -3 scripts/run_mechanical_evals.py
py -3 scripts/stack_gate.py --repo .
$env:STACK_ENFORCE_APPROVAL="1"; py -3 scripts/stack_gate.py --repo .
py -3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict --with-lockfiles
$env:STACK_MAVEN_EFFECTIVE="1"   # optional, requires mvn on PATH
```

## Estado implementación

| ID | Done |
|----|------|
| P3-1 | yes |
| P3-2 | yes |
| P3-3 | yes |
| P3-4 | yes |
| P3-5 | yes |
| P3-6 | yes |
| P3-7 | yes |
