# Manifest scan checklist

Layer 1 (Discover) reads these files in order. Anything not listed is out of scope for stack governance.

| File | Yields | Notes |
|------|--------|-------|
| `pyproject.toml` | Python floor (`requires-python`), Python deps, optional extras | Read `[project]` and `[tool.uv]` blocks. Floor is the minimum of `requires-python`. |
| `requirements.txt`, `requirements*.txt` | Python deps (legacy / Django) | If both pyproject and requirements coexist, use pyproject as canonical; treat requirements.txt as a hint about pinning style. |
| `setup.cfg`, `setup.py` | Legacy Python deps | Only if no pyproject. |
| `package.json` (root, `frontend/`, `apps/*`, `packages/*`) | `engines.node`, runtime deps, dev deps, scripts | Each workspace counts; dedupe by package name+manifest path. |
| `pnpm-workspace.yaml`, `lerna.json`, `turbo.json` | Multi-package layout cue | Walk every workspace declared. |
| `Dockerfile`, `docker-compose.yml` | Base image (`FROM`), apt/uv hints, runtime versions | Treat `python:3.12-slim` as a Python floor signal at the image layer. |
| `.env.example`, `.env.template` | External services and providers (e.g. OpenRouter, Postgres, Redis, S3) | Service IDs go to advisory as `manual` until verified with the provider. |
| `.github/workflows/*.yml`, `.gitlab-ci.yml`, `azure-pipelines.yml` | CI runtime pins (Python, Node, OS) | A pinned `python-version: 3.12` in CI is a hard floor; flag drift if higher than `pyproject.toml`. |
| `Cargo.toml`, `go.mod`, `Gemfile`, `composer.json`, `pom.xml`, `build.gradle` | Other ecosystems | Same shape: floor + deps. |
| `.tool-versions`, `.nvmrc`, `.python-version` | Local runtime pin via asdf/nvm/pyenv | Treat as a developer-machine hint; advisory layer cross-checks against manifest floor. |

## What discovery produces

A list of technology IDs (kebab-case). Examples:

- `python`, `node`, `fastapi`, `next`, `react`, `tailwindcss`, `pydantic`, `sqlalchemy`, `redis`, `postgres`, `docker`, `uv`, `npm`, `pnpm`.

Each ID is later cross-referenced in:

- `docs/stack-requirements.json` — does the feature need it? (Layer 2)
- `docs/stack-advisory.json::context7_overrides` — what is the recommended version per Context7? (Layer 3)

## Sample `stack-discovered.json` snippet

```json
{
  "schema_version": 1,
  "generated_at": "2026-05-24T15:00:00Z",
  "technologies": [
    {
      "id": "python",
      "kind": "runtime",
      "floor": ">=3.12",
      "sources": ["pyproject.toml", "Dockerfile"]
    },
    {
      "id": "fastapi",
      "kind": "library",
      "floor": ">=0.115",
      "sources": ["pyproject.toml"]
    },
    {
      "id": "next",
      "kind": "framework",
      "floor": ">=15.0.0",
      "sources": ["frontend/package.json"]
    }
  ]
}
```

## Manual fallback

If the agent has no Python execution available, it can produce the same structure by hand from the listed manifests. The downstream layers only need the `technologies[].id` list and their declared floor.
