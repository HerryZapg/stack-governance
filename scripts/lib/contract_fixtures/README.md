# Contract check fixtures (evals 10–12)

Run from skill root:

```powershell
py -3 scripts/lib/contract_fixtures/run_smoke.py
```

| Case | Expected exit |
|------|----------------|
| semver pass (`^14.2.15` vs approved `14.2.15`) | 0 |
| strict MISSING | 1 |
| semver-equivalent specs (`^18.3.1` vs `18.3.1`) no CONFLICT | 0 |
| npm CONFLICT (two react versions, unscoped pin) | 1 |

Skill maintainer harness:

```bash
python scripts/run_mechanical_evals.py
```

Used by `evals/evals.json` cases 10–12 (agent must run script and cite exit code).

