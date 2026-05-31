# P4A — Mejor casa (mitad A mecánica)

Objetivo: convertir **G4 / G4-ext / G-C7-BUDGET** de reglas honoríficas del agente en **artefactos comprobables** en disco, sin sustituir Context7 ni elegir el stack por el usuario.

**Fuera de alcance P4A:** playbook de modelo/chat, hooks IDE, `uv.lock` (P4B), evals skill-creator en subagentes.

---

## Diagnóstico (estado pre-P4A)

| Regla SKILL | Comportamiento previo | Brecha |
|-------------|----------------------|--------|
| **G4** | `pending` sin `library_id` inventado | Agente podía escribir `resolved` en tabla/chat sin persistir prueba |
| **G4-ext** | Greenfield: evidencia C7 por pieza | Sin validador de `docs/stack-c7-state.json` ni de `evidence` en pins |
| **G-C7-BUDGET** | `stack_c7_state.py record` aceptaba `pkg:resolved` sin `library_id` | Mano extendida al “teatro C7” |
| **stack_close** | `evidence_honesty_warnings` solo `[warn]` | `stack approved` cerraba con `python: resolved` sin `/python/cpython` |
| **stack_gate** | Solo `approved-pins` + snapshot | No leía honestidad advisory / c7-state |
| **context7-status.md** | `resolved` exige `library_id` | Esquema ejemplo legacy (`status` plano) desalineado con `context7` anidado real |

La mitad B (S4–S6) ya tenía `stack_contract`, snapshot, `stack_gate`. La mitad A necesitaba el **mismo tipo de enforcement** sobre JSON de auditoría.

---

## Diseño: una sola fuente de verdad

**Módulo:** `scripts/lib/stack_audit_validate.py`

Responsabilidades:

1. **Normalizar** entradas advisory (soporta `context7` anidado y legacy `status`/`library_id` en raíz del override).
2. **Validar `library_id`** — debe existir, empezar por `/`, no ser placeholder (`latest`, `current`, `TBD`, …).
3. **`validate_advisory`** — cada override con `context7.status == resolved` → `library_id` válido + `recommended` no vacío.
4. **`validate_c7_state`** — cada ítem en `verified` con `status == resolved` → `library_id` válido.
5. **`validate_approved_pins`** — cada clave en `evidence` con valor `resolved` → `library_ids[pkg]` o `context7.library_id` en advisory (tras merge).
6. **`check_audit_artifacts(repo, phase, strict)`** — orquesta por fase:
   - `pre-approve`: advisory + c7-state (antes de recomendar “stack approved”).
   - `post-close`: approved-pins + advisory.
   - `all`: ambos.

CLI: `py -3 scripts/lib/stack_audit_validate.py --repo . [--phase pre-approve|post-close|all] [--strict]`

Exit **1** si hay violaciones y `--strict` (o `STACK_AUDIT_STRICT=1`).

---

## Integraciones (quién llama al validador)

| Punto | Cuándo | Efecto |
|-------|--------|--------|
| **stack_close.py** | Tras merge advisory, antes de escribir | `--strict-evidence` (default): exit 1 si `evidence.resolved` sin prueba; aplica `library_ids` del pin file |
| **stack_gate.py** | Si existe `approved-pins.json` o `stack-c7-state.json` | Falla gate si teatro C7 con `STACK_ENFORCE_APPROVAL=1` o `STACK_AUDIT_STRICT=1` |
| **stack_c7_state.py** | `record` / subcomando `validate` | `pkg:resolved:/org/lib` obligatorio; `pkg:resolved` sin id → error salvo `--force` |
| **run_mechanical_evals.py** | CI del skill | Ejecuta `contract_fixtures/run_audit_smoke.py` (evals 13–15) |
| **continuar-stack.md / full-pipeline.md** | Documentación S2/S3 | Comandos `validate` antes de “stack approved” |

---

## Esquema de artefactos (post-P4A)

### `docs/stack-c7-state.json` — `verified[]`

```json
{ "package": "ai", "status": "resolved", "library_id": "/vercel/ai" }
```

Shell record:

```text
ai:resolved:/vercel/ai
```

### `docs/approved-pins.json`

```json
{
  "pins": { "ai": "4.3.19" },
  "evidence": { "ai": "resolved", "next": "registry" },
  "library_ids": { "ai": "/vercel/ai" }
}
```

`stack_close` copia `library_ids` → `stack-advisory.json` → `context7_overrides.*.context7.library_id`.

### `docs/stack-advisory.json`

Siempre `context7.status` + `context7.library_id` (no `status` plano en producción).

---

## Criterios de aceptación

| ID | Criterio | Verificación |
|----|----------|--------------|
| P4A-1 | `resolved` sin `library_id` → exit 1 en `--strict` | `run_audit_smoke.py` |
| P4A-2 | `stack_close` con evidence teatral → exit 1 (default strict-evidence) | smoke + manual |
| P4A-3 | `record --verified ai:resolved:/vercel/ai` persiste id | `stack_c7_state validate` |
| P4A-4 | `stack_gate` + `STACK_AUDIT_STRICT=1` bloquea pins dishonest | smoke fixture |
| P4A-5 | Templates y `context7-status.md` alineados con esquema anidado | revisión doc |
| P4A-6 | SKILL.md referencia P4A + comando validate en S3 | grep SKILL |

---

## Ritual actualizado (S1 → S3)

1. **S1** — Tras C7, agente escribe `stack-c7-state.json` con `library_id` en cada `verified` resolved.
2. **S2** — `stack_c7_state.py briefing` → C7 solo en pending; `record` con formato `pkg:resolved:/id`.
3. **Antes de pedir “stack approved”** — `stack_audit_validate.py --phase pre-approve --strict` (agente cita exit 0).
4. **S3** — `approved-pins.json` incluye `evidence` + `library_ids` para todo `resolved`.
5. **stack_close** — valida de nuevo; escribe advisory; falla si queda teatro.

---

## Fuera de P4A (P4B+)

- Log append-only de llamadas MCP Context7 (requiere hook o agente).
- Bloqueo IDE de manifests.
- `uv.lock` / poetry en contract.
- Evals 1–9 automatizados con subagentes.

---

## Estado

| Item | Estado |
|------|--------|
| P4A plan (este doc) | Done |
| `stack_audit_validate.py` | Done |
| Integraciones + smoke 13–15 | Done |
| SKILL + templates + pm sync | Done |
