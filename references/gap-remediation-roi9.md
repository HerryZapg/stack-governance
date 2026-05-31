# ROI-9 — Plan de implementación (receta mínima ~9/10)

Objetivo: convertir P4C de “ritual documentado” en **playbook instalable + verificable** que cualquier repo puede adoptar en &lt;15 minutos, sin depender de que el agente recuerde S4–S6.

**Precondición:** P0–P4C ya implementados (`stack_close`, `stack_gate`, `stack_c7_planner`, CI template P2-4, `manifest_guard`, `block-unapproved`).

**Score target (disciplined ritual):**

| Dimensión | Pre-ROI-9 | Post-ROI-9 |
|-----------|-----------|------------|
| Instalación reproducible | 7 (gate opcional, CI manual) | **9** (`install_toolchain` one-liner) |
| Epic / human ritual | 7 (STACK_EPIC_START parcial) | **9** (checklist único copiable) |
| Cierre mecánico | 8 (close report a veces ausente) | **9** (`stack_roi_verify` + gate) |
| CI anti-teatro | 6.5 (sin bloqueo `--allow-theater`) | **9** (env + report field) |
| Compliance pagos/PII | 0 en skill | **7** (checklist humano, no automatizable) |

---

## Gaps ROI-9 → solución

| ID | Gap detectado (evaluación 5 agentes) | Implementación exacta | Aceptación |
|----|--------------------------------------|----------------------|------------|
| **R9-1** | `install_toolchain` no instala CI P4C por defecto | `-InstallCiWorkflow` / `--install-ci-workflow` en PS1+SH → `scaffold_repo.py --install-ci-workflow` | Un comando deja `.github/workflows/stack-governance-contract.yml` |
| **R9-2** | Gate `.mdc` no exige verificación post-close en disco | Template `stack-governance-gate.mdc`: paso **ROI-9 verify** (`stack_roi_verify.py`) tras `stack_close` | Agente ve obligación de comprobar artefactos |
| **R9-3** | `STACK_EPIC_START` sin checklist ROI-9 completo | `templates/docs/STACK_EPIC_START.md`: sección **Receta ROI-9** (8 ítems) + bloque mensaje 1 | Usuario copia un solo bloque antes del spec |
| **R9-4** | No hay script “¿cerré bien?” | **`scripts/lib/stack_roi_verify.py`**: exige `approved-pins.json` + `stack-close-report.json` con `ok: true` + opcional `STACK_S6_BOOTSTRAP.md` | `npm run stack:roi-verify` exit 0 en pm cerrado |
| **R9-5** | CI template sin env P4C completos | Workflow: `STACK_ENFORCE_APPROVAL`, `STACK_POST_CLOSE_VERIFY`, `STACK_BLOCK_UNAPPROVED`, `STACK_C7_LOG_STRICT`, `STACK_FORBID_ALLOW_THEATER` | Job falla si falta close report o C7 log gap |
| **R9-6** | `--allow-theater` usable en CI | `stack_close.py`: rechazar flag si `CI=true` o `STACK_FORBID_ALLOW_THEATER=1`; report incluye `allow_theater: false\|true` | CI step `stack_roi_verify` + close report sin `allow_theater: true` |
| **R9-7** | Hook post-approve opcional no empaquetado | `templates/hooks/post-stack-approved.sh` + doc en `minimal-ritual.md` | `cp` a `.git/hooks/pre-commit` ejecuta contract + roi verify |
| **R9-8** | Pagos/PII mezclados con stack técnico | **`templates/docs/COMPLIANCE_PAYMENTS_PII.md`**: checklist humano (PCI, datos personales, secretos) — **no** bloquea CI | Referenciado desde STACK_EPIC_START cuando feature toque pagos/PII |
| **R9-9** | `minimal-ritual.md` no enlaza receta | Sección **ROI-9 checklist** + enlace a este archivo | Un solo doc para onboarding |

---

## R9-1 — `install_toolchain` + gate sincronizado P4C

### Archivos

| Archivo | Cambio |
|---------|--------|
| `scripts/install_toolchain.ps1` | `[switch]$InstallCiWorkflow` → pasa `--install-ci-workflow` a scaffold |
| `scripts/install_toolchain.sh` | `--install-ci-workflow` flag |
| `scripts/scaffold_repo.py` | LAYOUT incluye `stack_roi_verify.py`, `COMPLIANCE_PAYMENTS_PII.md` |
| `templates/stack-governance-gate.mdc` | Pasos post-approve + `stack_roi_verify` |

### Comando canónico (documentar en STACK_EPIC_START)

```powershell
& "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\install_toolchain.ps1" `
  -Target (Get-Location).Path `
  -InstallGate `
  -InstallCiWorkflow `
  -Force
```

**Verificación:** existen `.cursor/rules/stack-governance-gate.mdc`, `scripts/stack_close.py`, `.github/workflows/stack-governance-contract.yml`.

---

## R9-2 / R9-3 — Epic mensaje 1

### Flujo humano-agente

1. Usuario copia bloque de `docs/STACK_EPIC_START.md` (incluye `@stack-governance`).
2. Agente S0–S1 → tabla + `[C7-BUDGET]` si aplica.
3. Usuario: **`stack approved`** o **`stack approved with risks: …`** (no implementar antes).
4. Agente mismo turno: `stack_audit_validate` → `stack_close.py` → **`stack_roi_verify.py`** → pegar checklist.
5. Usuario/agente: implementar solo desde `STACK_S6_BOOTSTRAP.md`.

### Si feature incluye pagos o PII

Añadir al mensaje 1: *“Leer y completar `docs/COMPLIANCE_PAYMENTS_PII.md` antes de deploy.”*

---

## R9-4 — Verificación artefactos

### `stack_roi_verify.py` reglas

| Check | Fail si |
|-------|---------|
| `docs/approved-pins.json` | ausente o `pins` vacío |
| `docs/stack-close-report.json` | ausente o `ok != true` |
| `allow_theater` en report | `true` cuando `STACK_FORBID_ALLOW_THEATER=1` |
| `docs/STACK_S6_BOOTSTRAP.md` | ausente si `--require-s6` (default en CI) |

Exit codes: `0` OK, `1` ROI gap, `2` usage error.

---

## R9-5 / R9-6 — CI en PR que tocan manifests

### Workflow `stack-governance-contract.yml` (orden de steps)

1. checkout
2. Python 3.12
3. `run_mechanical_evals.py`
4. `stack_audit_validate --strict` (+ `STACK_C7_LOG_STRICT=1`)
5. `manifest_guard` (`STACK_MANIFEST_GUARD=1`)
6. **`stack_roi_verify.py --require-s6`** (`STACK_FORBID_ALLOW_THEATER=1`)
7. `stack_gate.py` (`STACK_ENFORCE_APPROVAL=1`, `STACK_POST_CLOSE_VERIFY=1`)
8. `stack_contract --strict --with-lockfiles` (`STACK_BLOCK_UNAPPROVED=1`)

**Paths trigger:** `package.json`, `pyproject.toml`, `pom.xml`, `approved-pins.json`, lockfiles, `pnpm-workspace.yaml`.

**Integración `ci.yml`:** job `backend`/`frontend` mantienen preflight; workflow dedicado corre en path-filtered PR (no duplicar si ya mergeado).

---

## R9-7 — Hook opcional post `stack approved`

`templates/hooks/post-stack-approved.sh`:

- Si `docs/approved-pins.json` existe → `stack_roi_verify` + `stack_contract --strict`
- Si falla → exit 1 (bloquea commit)

Instalación documentada (no automática): copiar a `.git/hooks/pre-commit`.

---

## R9-8 — Compliance humano (pagos / PII)

Archivo **`templates/docs/COMPLIANCE_PAYMENTS_PII.md`** — ítems:

- ¿Procesa pagos? → PCI scope, no loguear PAN, webhooks firmados
- ¿PII? → retención, export/borrado, cifrado en tránsito/reposo
- ¿Secretos? → `.env` en gitignore, rotación keys
- Firmas: product owner + tech lead (checkboxes markdown)

**Fuera de alcance:** no sustituye auditoría legal; no se ejecuta en CI.

---

## Archivos tocados (resumen)

| Archivo | Acción |
|---------|--------|
| `references/gap-remediation-roi9.md` | este plan |
| `scripts/lib/stack_roi_verify.py` | **nuevo** |
| `scripts/stack_close.py` | CI forbid theater + `allow_theater` en report |
| `templates/github/workflows/stack-governance-contract.yml` | env P4C + roi verify step |
| `templates/docs/STACK_EPIC_START.md` | receta ROI-9 |
| `templates/docs/COMPLIANCE_PAYMENTS_PII.md` | **nuevo** |
| `templates/stack-governance-gate.mdc` | roi verify |
| `templates/hooks/post-stack-approved.sh` | **nuevo** |
| `scripts/install_toolchain.ps1` / `.sh` | InstallCiWorkflow |
| `scripts/scaffold_repo.py` | LAYOUT nuevos archivos |
| `references/minimal-ritual.md` | enlace ROI-9 |
| `SKILL.md` | referencia a `gap-remediation-roi9.md` |
| Repo `pm` | sync template + npm script + CI |

---

## Verificación global

```powershell
# En repo con cierre válido (pm):
py -3 scripts/lib/stack_roi_verify.py --repo .
npm run stack:roi-verify   # si definido en package.json

# Simular CI anti-theater:
$env:CI = "true"
py -3 scripts/stack_close.py --repo . --pins docs/approved-pins.json --allow-theater
# → exit 2

# Re-scaffold otro repo:
install_toolchain.ps1 -Target D:\other -InstallGate -InstallCiWorkflow -Force
```

---

## Estado implementación

| ID | Done |
|----|------|
| R9-1 | yes |
| R9-2 | yes |
| R9-3 | yes |
| R9-4 | yes |
| R9-5 | yes |
| R9-6 | yes |
| R9-7 | yes |
| R9-8 | yes |
| R9-9 | yes |
