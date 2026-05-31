# P0 — Plan de implementación exacto (post-evaluación)

Objetivo: cerrar los tres gaps P0 que rompen confianza operativa sin reabrir P1/P2.

| ID | Gap | Criterio de aceptación |
|----|-----|------------------------|
| **P0-A** | `minimal-ritual.md` desactualizado | Sección "Not included" eliminada; documenta semver, pyproject, CONFLICT, scoped pins; tabla exit incluye CONFLICT |
| **P0-B** | `stack_close.py` no en scaffold | `scaffold_repo` copia `scripts/stack_close.py` + `scripts/scaffold_repo.py`; `validate_bundle` incluye ambos; docs actualizados |
| **P0-B2** | `stack_close` en repo sin resolver bundle | `resolve_bundle_root()` usa repo `scripts/scaffold_repo.py` o `~/.cursor/skills/stack-governance` |
| **P0-C** | CI frontend sin contract | Job `frontend` en `pm` ejecuta `stack_contract.py --strict` desde raíz si existe `docs/approved-pins.json` |
| **P0-D** | `--with-ci` solo append genérico | `append_ci_step` inserta paso **Stack contract** con marker `stack-governance contract` además del preflight existente |
| **P0-E** | Referencias ritual | `stack-close.md`, `scaffold-new-repo.md`, `STACK_EPIC_START.md` usan ruta **repo-local** `scripts/stack_close.py` primero |

## P0-A — `minimal-ritual.md`

**Archivo:** `references/minimal-ritual.md`

**Cambios línea a línea:**

1. L30–33: añadir fila `CONFLICT` → exit 1.
2. L41: añadir monorepo scoped `apps/web:next`.
3. Reemplazar L53–56 ("Not included yet") por sección **Included (contract)** listando: semver (`version_match.py`), `pyproject.toml`, npm CONFLICT, link `contract-check.md`.
4. Añadir comando repo-local close:

```powershell
py -3 scripts/stack_close.py --repo (Get-Location) --pins docs/approved-pins.json --scaffold-if-missing
```

## P0-B — `scaffold_repo.py`

**LAYOUT** (orden después de lib):

```python
("scripts/stack_close.py", "scripts/stack_close.py", "copy"),
("scripts/scaffold_repo.py", "scripts/scaffold_repo.py", "copy"),
```

**REQUIRED_BUNDLE:** incluir ambas rutas en skill root.

**Next steps** (L204+): paso 6 `stack_close.py` tras `stack approved`.

## P0-B2 — `stack_close.py`

**Nueva función** `resolve_bundle_root() -> Path`:

1. Si `Path(__file__).parent / "scaffold_repo.py"` existe → `Path(__file__).parent.parent` (repo root).
2. Elif `Path.home() / ".cursor/skills/stack-governance/SKILL.md"` → skill global.
3. Elif `Path(__file__).parent.parent / "SKILL.md"` → skill root (ejecución desde skill).
4. Else → `Path(__file__).parent.parent`.

**`ensure_toolchain`:** `scaffold = resolve_bundle_root() / "scripts" / "scaffold_repo.py"`.

**`run_contract` fallback bundled:** usar `resolve_bundle_root() / "scripts/lib/stack_contract.py"`.

## P0-C — `pm/.github/workflows/ci.yml`

Insertar **antes** de `Install and unit tests` en job `frontend`:

```yaml
      - name: Python 3.12 (stack contract)
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Stack contract (approved-pins vs manifests)
        run: python3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict
```

**Nota:** no requiere `uv` ni `npm`; solo stdlib + scripts/lib.

## P0-D — `append_ci_step`

Si `ci.yml` tiene job `frontend` sin contract, insertar bloque con marker `stack-governance contract` antes del primer `npm ci` o al inicio del job frontend.

Si no hay frontend, append al final del primer job (comportamiento legacy preflight).

## Verificación

```powershell
cd pm/pm
py -3 scripts/lib/contract_fixtures/run_smoke.py
py -3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict
py -3 scripts/stack_close.py --repo (Get-Location) --pins docs/approved-pins.json --dry-run
py -3 "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\scaffold_repo.py" --target . --dry-run
```

Esperado: dry-run lista `stack_close.py` y `scaffold_repo.py`; close dry-run exit 0; contract exit 0.
