# Stack governance — ritual mínimo (ROI ~9)

## 1. Instalación (una vez por repo)

```powershell
cd "REPO_PATH"
& "$env:USERPROFILE\.cursor\skills\stack-governance\scripts\install_toolchain.ps1" `
  -Target (Get-Location).Path `
  -InstallGate `
  -InstallCiWorkflow `
  -Force
```

**Comprueba:**

- `.cursor/rules/stack-governance-gate.mdc` (sincronizado P4C)
- `scripts/stack_close.py`, `scripts/lib/stack_roi_verify.py`
- `.github/workflows/stack-governance-contract.yml`

Bash:

```bash
~/.cursor/skills/stack-governance/scripts/install_toolchain.sh "$(pwd)" \
  --install-gate --install-ci-workflow --force
```

---

## 2. Receta ROI-9 (checklist)

| # | Paso | Quién |
|---|------|-------|
| 1 | `install_toolchain` + gate + CI workflow | Humano (una vez) |
| 2 | Mensaje 1 del epic: bloque abajo + `@stack-governance` | Humano |
| 3 | Agente: S0–S1 tabla (+ `continuar stack` si `[C7-BUDGET]`) | Agente |
| 4 | **Tú:** `stack approved` o `stack approved with risks: …` | Humano |
| 5 | Agente mismo turno: `stack_audit_validate` → `stack_close.py` → `stack_roi_verify.py` | Agente |
| 6 | Verificar en disco: `docs/approved-pins.json` + `docs/stack-close-report.json` (`ok: true`) | Humano o CI |
| 7 | CI en cada PR que toque manifests (workflow path-filtered) | Automático |
| 8 | Pagos/PII: completar `docs/COMPLIANCE_PAYMENTS_PII.md` (humano, no CI) | Humano si aplica |

**Opcional:** hook post-approve → `cp templates/hooks/post-stack-approved.sh .git/hooks/pre-commit`

---

## 3. Mensaje 1 — pegar antes del spec

```
@stack-governance

Repo: REPO_PATH
Feature: <nombre del epic>

Audita el pin-set (MODE A|B|HYBRID, standard). Gate: no app code hasta stack approved.
S1: py -3 scripts/lib/stack_c7_planner.py plan --repo REPO_PATH --from-requirements
Si [C7-BUDGET] → continuar stack (briefing stack_c7_state + planner)
Cuando listo → yo envío: stack approved (o with risks: …)

Tras mi stack approved (mismo turno tuyo):
  stack_audit_validate --phase post-close --strict
  stack_close.py --repo REPO_PATH --pins docs/approved-pins.json
  stack_roi_verify.py --repo REPO_PATH
Pegar checklist Stack cerrado. MVP solo desde docs/STACK_S6_BOOTSTRAP.md.

Si pagos o datos personales: leer docs/COMPLIANCE_PAYMENTS_PII.md antes de deploy.
```

---

## 4. Checkpoint post-install

```powershell
py -3 scripts/lib/stack_roi_verify.py --repo .
py -3 scripts/lib/stack_contract.py --strict --block-unapproved
# o: scripts/check-env.ps1 -Yes
```

---

## 5. Frases

| Frase | Fase |
|-------|------|
| spec + `@stack-governance` | S0–S1 |
| `continuar stack` | S2 |
| `stack approved` | S3 → S4–S6 |
| `npm run stack:close` | Re-cerrar tras cambiar pins |

Detalle: `references/gap-remediation-roi9.md` en el skill global.
