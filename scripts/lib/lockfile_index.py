"""Index resolved versions from npm, uv, and poetry lockfiles."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from manifest_index import iter_manifests, rel

_PACKAGE_TABLE_KEYS = ("package", "distribution")


def index_one_package_lock(lock_path: Path, root: Path) -> dict[str, tuple[str, str]]:
    try:
        data = json.loads(lock_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}

    src = rel(root, lock_path)
    out: dict[str, tuple[str, str]] = {}

    packages = data.get("packages")
    if isinstance(packages, dict):
        for key, meta in packages.items():
            if not isinstance(meta, dict):
                continue
            ver = meta.get("version")
            if not ver or not isinstance(ver, str):
                continue
            if key == "":
                continue
            if key.startswith("node_modules/"):
                name = key[len("node_modules/") :]
            else:
                name = key
            out[name] = (ver.strip(), f"{src}:lockfile")

    deps = data.get("dependencies")
    if isinstance(deps, dict):
        for name, meta in deps.items():
            if isinstance(meta, dict) and meta.get("version"):
                out.setdefault(name, (str(meta["version"]), f"{src}:lockfile"))

    return out


def _merge_toml_packages(
    data: dict,
    src: str,
    out: dict[str, tuple[str, str]],
    *,
    lock_label: str,
) -> None:
    for table_key in _PACKAGE_TABLE_KEYS:
        entries = data.get(table_key)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            ver = entry.get("version")
            if not name or not ver:
                continue
            key = str(name).strip()
            out[key] = (str(ver).strip(), f"{src}:{lock_label}")


def index_one_uv_lock(lock_path: Path, root: Path) -> dict[str, tuple[str, str]]:
    src = rel(root, lock_path)
    try:
        data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return _index_uv_lock_regex(lock_path, root)
    out: dict[str, tuple[str, str]] = {}
    _merge_toml_packages(data, src, out, lock_label="uv.lock")
    return out


def _index_uv_lock_regex(lock_path: Path, root: Path) -> dict[str, tuple[str, str]]:
    """Fallback when tomllib cannot parse (corrupt or partial file)."""
    src = rel(root, lock_path)
    text = lock_path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, tuple[str, str]] = {}
    for block in re.split(r"\[\[(?:package|distribution)\]\]", text):
        m_name = re.search(r'^name\s*=\s*"([^"]+)"', block, re.MULTILINE)
        m_ver = re.search(r'^version\s*=\s*"([^"]+)"', block, re.MULTILINE)
        if m_name and m_ver:
            out[m_name.group(1)] = (m_ver.group(1), f"{src}:uv.lock")
    return out


def index_one_poetry_lock(lock_path: Path, root: Path) -> dict[str, tuple[str, str]]:
    src = rel(root, lock_path)
    try:
        data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
        out: dict[str, tuple[str, str]] = {}
        _merge_toml_packages(data, src, out, lock_label="poetry.lock")
        if out:
            return out
    except (OSError, tomllib.TOMLDecodeError):
        pass
    return _index_poetry_lock_regex(lock_path, root)


def _index_poetry_lock_regex(lock_path: Path, root: Path) -> dict[str, tuple[str, str]]:
    src = rel(root, lock_path)
    text = lock_path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, tuple[str, str]] = {}
    for block in re.split(r"\[\[package\]\]", text):
        m_name = re.search(r'name\s*=\s*"([^"]+)"', block)
        m_ver = re.search(r'version\s*=\s*"([^"]+)"', block)
        if m_name and m_ver:
            out[m_name.group(1)] = (m_ver.group(1), f"{src}:poetry.lock")
    return out


def index_lockfiles(root: Path) -> dict[str, tuple[str, str]]:
    merged: dict[str, tuple[str, str]] = {}
    for lock in iter_manifests(root, "package-lock.json"):
        for key, val in index_one_package_lock(lock, root).items():
            if key not in merged:
                merged[key] = val
    for lock in iter_manifests(root, "uv.lock"):
        for key, val in index_one_uv_lock(lock, root).items():
            if key not in merged:
                merged[key] = val
    for lock in iter_manifests(root, "poetry.lock"):
        for key, val in index_one_poetry_lock(lock, root).items():
            if key not in merged:
                merged[key] = val
    return merged


def lockfile_counts(root: Path) -> dict[str, int]:
    return {
        "package-lock.json": sum(1 for _ in iter_manifests(root, "package-lock.json")),
        "uv.lock": sum(1 for _ in iter_manifests(root, "uv.lock")),
        "poetry.lock": sum(1 for _ in iter_manifests(root, "poetry.lock")),
    }


def format_lockfile_suffix(counts: dict[str, int]) -> str:
    parts: list[str] = []
    for name, n in counts.items():
        if n:
            parts.append(f"{n} {name}")
    return ", ".join(parts) if parts else ""
