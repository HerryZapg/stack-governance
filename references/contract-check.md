# Contract check (post-bootstrap)



```bash

python scripts/lib/stack_contract.py

python scripts/lib/stack_contract.py --strict

```



## What it does



- Reads flat `pins` from `docs/approved-pins.json`.

- Scans **all** `package.json`, **all** `pom.xml`, and **all** `pyproject.toml` under the repo.

- Each pin key must appear in some manifest; version must be compatible (exact or semver range).



## Output (neutral)



```

[contract] checked 12 pins — 45 keys from 3 package.json, 1 pom.xml, 2 pyproject.toml

[contract] CONFLICT react: multiple specs (^18.0.0, 19.0.0) at apps/web/package.json:dependencies=..., packages/ui/...

[contract] DRIFT next: approved 14.2.15, found ^14.0.0 (apps/web/package.json:dependencies)

[contract] MISSING foo=1.0.0

```



- **CONFLICT** → same npm package, different specs across workspaces (exit 1 unless every pin for that dep is scoped).

- **DRIFT** → exit 1 (incompatible version).

- **MISSING** → pin not in manifests yet; exit 1 only with `--strict`.

- **pending** → no manifests found.



## Pin keys (must match manifest names)



| Ecosystem | Key in `approved-pins.json` |

|-----------|----------------------------|

| npm | Exact package name: `next`, `@ai-sdk/anthropic` |

| npm monorepo | Scoped: `apps/web:next` (folder path, no `package.json` suffix) |

| Maven | `artifactId`, `<properties>` key, or parent `artifactId` — **not** aliases like `java` for `java.version` |

| Maven BOM (P2) | Deps without `<version>` resolve via `dependencyManagement` and `${property}` |

| pnpm | With `pnpm-workspace.yaml`, only workspace `package.json` files are indexed |

| Python | Name in `pyproject.toml` dependencies / dev lists |

### Maven limits

- Resolves `dependencyManagement` and `${property}` in the same `pom.xml`.
- Optional: `STACK_MAVEN_EFFECTIVE=1` runs `mvn help:effective-pom` when `mvn` is on PATH (P3).
- Does not download import-scope BOMs without `mvn` or a local BOM `pom.xml`.
- Use property keys (`java.version`) when the version is only in `<properties>`.

### Lockfiles (P3 + P4B)

```bash
py -3 scripts/lib/stack_contract.py . docs/approved-pins.json --strict --with-lockfiles
```

Compares pins to resolved versions in:

- `package-lock.json` (npm v2/v3)
- `uv.lock` (TOML `[[package]]` / `[[distribution]]`)
- `poetry.lock` (TOML or `[[package]]` regex fallback)

Emit `[contract] LOCKFILE DRIFT` when approved pin disagrees with locked version.

### Context7 log (P4B)

```bash
py -3 scripts/lib/stack_c7_log.py append --package fastapi --tool query-docs --library-id /fastapi/fastapi
py -3 scripts/lib/stack_c7_log.py validate --repo . --strict
```

Append after each Context7 call in S1/S2; `STACK_C7_LOG_STRICT=1` in CI or `stack_audit_validate --with-c7-log`.

### Manifest snapshot (P3)

After `stack_close.py`, `docs/stack-manifest-snapshot.json` stores SHA256 of manifests and lockfiles.
`manifest_guard` / `stack_gate.py` fail on content drift (not only file mtime).

## Semver



- Approved `14.2.15` + manifest `^14.2.15` → **OK** (no DRIFT).

- Approved `15.0.0` + manifest `^14.0.0` → **DRIFT**.



Uses `packaging` when installed; falls back to minimal `^` / `~` / `>=` logic.



## Wiring



- `check-env.ps1` / `check-env.sh` run `stack_contract.py --strict` when `docs/approved-pins.json` exists.

- `stack_close.py` runs contract with **strict** when any manifest exists under the repo.



See `references/gap-remediation-plan.md` for the full remediation roadmap.

