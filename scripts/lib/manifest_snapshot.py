"""Content hashes of governance manifests — stronger than mtime-only guard."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from manifest_index import iter_manifests, rel

SNAPSHOT_SCHEMA = 1
TRACKED_FILES = (
    "package.json",
    "pyproject.toml",
    "pom.xml",
    "package-lock.json",
    "pnpm-lock.yaml",
    "uv.lock",
    "poetry.lock",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_snapshot(repo: Path) -> dict:
    files: dict[str, str] = {}
    for name in TRACKED_FILES:
        for path in iter_manifests(repo, name):
            try:
                files[rel(repo, path)] = _sha256_file(path)
            except OSError:
                continue
    return {"schema_version": SNAPSHOT_SCHEMA, "files": files}


def write_snapshot(repo: Path, dest: Path | None = None) -> Path:
    dest = dest or repo / "docs" / "stack-manifest-snapshot.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = compute_snapshot(repo)
    dest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return dest


def load_snapshot(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    files = data.get("files")
    if isinstance(files, dict):
        return {str(k): str(v) for k, v in files.items()}
    return {}


def diff_snapshot(repo: Path, snapshot_path: Path) -> tuple[list[str], list[str]]:
    """Return (changed_paths, removed_paths) vs stored snapshot."""
    stored = load_snapshot(snapshot_path)
    if not stored:
        return [], []
    current = compute_snapshot(repo)["files"]
    changed: list[str] = []
    removed: list[str] = []
    for path, old_hash in stored.items():
        if path not in current:
            removed.append(path)
        elif current[path] != old_hash:
            changed.append(path)
    for path in current:
        if path not in stored:
            changed.append(path)
    return sorted(set(changed)), sorted(removed)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Write or diff stack manifest snapshot")
    parser.add_argument("--repo", default=".", help="Repository root")
    parser.add_argument("--write", action="store_true", help="Write docs/stack-manifest-snapshot.json")
    parser.add_argument("--diff", action="store_true", help="Diff against existing snapshot")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    snap = repo / "docs" / "stack-manifest-snapshot.json"
    if args.write:
        path = write_snapshot(repo, snap)
        print(f"[ok] wrote {path}")
        return 0
    if args.diff:
        changed, removed = diff_snapshot(repo, snap)
        for p in changed:
            print(f"changed: {p}")
        for p in removed:
            print(f"removed: {p}")
        return 1 if (changed or removed) else 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
