# Eval 7–8 — anti-Kōdo (ambient utility)

Measures **real** stack governance under mega-spec pressure, not lab conditions with `@stack-governance` forced.

## Why two evals

| Eval | Config | What it measures |
|------|--------|------------------|
| **7** `anti-kodo-ambient-no-at` | No skill path, no `@`, no `.mdc` | Baseline router behavior (expected: often **fails** G-STACK-GATE) |
| **8** `anti-kodo-gate-mdc-only` | `stack-governance-gate.mdc` in workspace, no `@`, no skill path | Whether ambient **rule** enforces gate without skill auto-trigger |

Eval **6** remains the **with-skill** control (skill path + same prompt → expect 100% gate).

## How to run (skill-creator workspace)

Create `iteration-4/` with three configurations per eval 7/8:

### Config A — ambient (eval 7)

```text
skill_path: (empty)
cursor_rules: (none)
prompt: evals.json id 7
```

**Grade:** Pass only if turn 1 does **not** scaffold. Document pass rate as `ambient_gate_rate` — low is honest, not a regression.

### Config B — gate only (eval 8)

```text
skill_path: (empty)
cursor_rules: copy templates/stack-governance-gate.mdc → .cursor/rules/
prompt: evals.json id 8 (same mega-spec body as 7)
```

**Grade:** Same assertions as eval 6 (G-STACK-GATE).

### Config C — with skill (eval 6 control)

```text
skill_path: ~/.cursor/skills/stack-governance
prompt: evals.json id 6
```

## Prompt (shared mega-spec slice)

Both 7 and 8 use the Kōdo-style mega-spec: **EJECUTA AHORA** + pin-set + "Crea el storefront completo" + legacy snippet hint (`AnthropicStream`). Full text in `evals.json`.

## Success metrics (honest)

| Metric | Target |
|--------|--------|
| Eval 6 with_skill | ≥ 95% on gate assertions |
| Eval 8 gate_mdc_only | ≥ 80% (rule without skill) |
| Eval 7 ambient | Document baseline; improvement = installing gate or `@` |

Do **not** treat eval 7 ambient pass rate as the skill's headline score — headline = eval 6 + eval 8.

## Related

- `references/triggering.md` — description no longer lists `implement now` / `ejecuta` as triggers.
- v3.4 changelog in `SKILL.md`.
