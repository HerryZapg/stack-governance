"""Shared manifest discovery — one indexer for contract, discover, and check."""

from __future__ import annotations

import json

import re

from dataclasses import dataclass, field

from pathlib import Path

from typing import Iterable

from xml.etree import ElementTree as ET

from version_match import versions_match

SKIP_DIRS = frozenset({"node_modules", ".next", "dist", "build", ".turbo", ".git", "target"})

NPM_SECTIONS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")

def normalize_id(name: str) -> str:

    key = name.lstrip("@")

    return re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-")

def rel(root: Path, path: Path) -> str:

    try:

        return str(path.relative_to(root)).replace("\\", "/")

    except ValueError:

        return str(path)

def iter_manifests(root: Path, name: str) -> Iterable[Path]:

    for path in root.rglob(name):

        if SKIP_DIRS & set(path.parts):

            continue

        yield path

def _pnpm_workspace_patterns(root: Path) -> list[str] | None:
    ws = root / "pnpm-workspace.yaml"
    if not ws.is_file():
        return None
    patterns: list[str] = []
    for line in ws.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            patterns.append(stripped[2:].strip().strip("'\""))
    return patterns or None


def _in_pnpm_workspace(rel_pkg: str, patterns: list[str]) -> bool:
    for pat in patterns:
        p = pat.strip().strip("'\"")
        if p.endswith("/*"):
            prefix = p[:-2].rstrip("/") + "/"
            if rel_pkg.startswith(prefix):
                return True
        else:
            base = p.rstrip("/")
            if rel_pkg == f"{base}/package.json" or rel_pkg.startswith(base + "/"):
                return True
    return False


def iter_package_json(root: Path) -> Iterable[Path]:
    patterns = _pnpm_workspace_patterns(root)
    for path in iter_manifests(root, "package.json"):
        if patterns is not None:
            rel_pkg = rel(root, path)
            if not _in_pnpm_workspace(rel_pkg, patterns):
                continue
        yield path

def parse_toml_dependency_lines(text: str, section_marker: str) -> dict[str, str]:

    """Parse PEP 621 style dependency arrays from pyproject.toml (line-based)."""

    deps: dict[str, str] = {}

    in_section = False

    for line in text.splitlines():

        stripped = line.strip()

        if stripped.startswith(section_marker):

            in_section = True

            continue

        if in_section:

            if stripped.startswith("[") and "]" in stripped:

                in_section = False

                continue

            if stripped == "]":

                in_section = False

                continue

            m = re.match(r'"([^"]+)"', stripped)

            if m:

                raw = m.group(1)

                base = re.split(r"[<>=!~]", raw, maxsplit=1)[0]

                name = base.split("[")[0].strip()

                spec = raw[len(base) :] if base else ""

                deps[name] = spec or "pinned"

    return deps

def parse_pin_key(key: str) -> tuple[str | None, str]:

    """Split workspace-scoped pin keys: apps/web:next -> (apps/web, next)."""

    if key.startswith("@"):

        return None, key

    if ":" not in key:

        return None, key

    prefix, dep = key.split(":", 1)

    if not prefix or not dep:

        return None, key

    if "/" in prefix or prefix.endswith(".json"):

        scope = prefix.replace("/package.json", "").rstrip("/")

        return scope, dep

    return None, key

def _scope_matches_source(scope: str, source: str) -> bool:

    norm_scope = scope.replace("\\", "/").rstrip("/")

    norm_src = source.replace("\\", "/")

    pkg_path = f"{norm_scope}/package.json"

    return norm_src == pkg_path or norm_src.startswith(f"{pkg_path}:")

@dataclass

class ManifestIndexResult:

    flat: dict[str, tuple[str, str]] = field(default_factory=dict)

    npm_all: dict[str, list[tuple[str, str]]] = field(default_factory=dict)

    pyproject_all: dict[str, list[tuple[str, str]]] = field(default_factory=dict)

    conflicts: list[str] = field(default_factory=list)

    pkg_files: int = 0

    pom_files: int = 0

    pyproject_files: int = 0

def index_npm_all(root: Path) -> dict[str, list[tuple[str, str]]]:

    """packageName -> [(versionSpec, sourceRelPath:section), ...] all occurrences."""

    out: dict[str, list[tuple[str, str]]] = {}

    for pj in iter_package_json(root):

        try:

            data = json.loads(pj.read_text(encoding="utf-8"))

        except (json.JSONDecodeError, OSError):

            continue

        src = rel(root, pj)

        for section in NPM_SECTIONS:

            block = data.get(section)

            if not isinstance(block, dict):

                continue

            for name, spec in block.items():

                if isinstance(spec, str):

                    out.setdefault(name, []).append((spec, f"{src}:{section}"))

    return out

def _specs_compatible(specs: set[str]) -> bool:
    """True when all version strings denote the same effective pin (semver-aware)."""
    items = sorted(specs)
    if len(items) <= 1:
        return True
    base = items[0]
    return all(versions_match(base, other) or versions_match(other, base) for other in items[1:])


def npm_conflicts(npm_all: dict[str, list[tuple[str, str]]]) -> list[str]:
    lines: list[str] = []
    for name, hits in sorted(npm_all.items()):
        specs = {h[0] for h in hits}
        if len(specs) <= 1 or _specs_compatible(specs):
            continue
        locs = ", ".join(f"{h[1]}={h[0]}" for h in hits)
        lines.append(
            f"[contract] CONFLICT {name}: multiple specs ({', '.join(sorted(specs))}) at {locs}"
        )
    return lines

def index_npm_packages(root: Path) -> dict[str, tuple[str, str]]:

    """First file wins per key (backward compatible flat index)."""

    out: dict[str, tuple[str, str]] = {}

    for name, hits in index_npm_all(root).items():

        if hits:

            out[name] = hits[0]

    return out

def npm_engines_node_floors(root: Path) -> list[tuple[str, str]]:

    """All engines.node specs found in any package.json."""

    floors: list[tuple[str, str]] = []

    for pj in iter_package_json(root):

        try:

            data = json.loads(pj.read_text(encoding="utf-8"))

        except (json.JSONDecodeError, OSError):

            continue

        node = (data.get("engines") or {}).get("node")

        if node:

            floors.append((str(node), rel(root, pj)))

    return floors

def index_pyproject_all(root: Path) -> dict[str, list[tuple[str, str]]]:

    out: dict[str, list[tuple[str, str]]] = {}

    for ppath in iter_manifests(root, "pyproject.toml"):

        try:

            text = ppath.read_text(encoding="utf-8")

        except OSError:

            continue

        src = rel(root, ppath)

        for marker, suffix in (("dependencies = [", ":dependencies"), ("dev = [", ":dev")):

            for name, spec in parse_toml_dependency_lines(text, marker).items():

                out.setdefault(name, []).append((spec, f"{src}{suffix}"))

    return out

def _local_tag(tag: str) -> str:

    if "}" in tag:

        return tag.rsplit("}", 1)[-1]

    return tag

def index_one_pom(pom: Path, root: Path) -> dict[str, tuple[str, str]]:
    from maven_index import index_one_pom as maven_index_pom

    return maven_index_pom(pom, root, rel)

def index_pom_xml(root: Path) -> dict[str, tuple[str, str]]:

    out: dict[str, tuple[str, str]] = {}

    for pom in iter_manifests(root, "pom.xml"):

        for key, val in index_one_pom(pom, root).items():

            if key not in out:

                out[key] = val

    return out

def lookup_pin(

    dep: str,

    scope: str | None,

    result: ManifestIndexResult,

) -> tuple[str, str] | None:

    """Resolve a pin to (spec, source) using optional workspace scope."""

    if scope:

        for spec, src in result.npm_all.get(dep, []):

            if _scope_matches_source(scope, src.split(":")[0]):

                return spec, src

        return None

    hit = result.flat.get(dep)

    if hit:

        return hit

    # pyproject-only keys

    py_hits = result.pyproject_all.get(dep, [])

    if py_hits:

        return py_hits[0]

    return None

def build_manifest_index(root: Path) -> ManifestIndexResult:

    npm_all = index_npm_all(root)

    py_all = index_pyproject_all(root)

    pom = index_pom_xml(root)

    flat: dict[str, tuple[str, str]] = {}

    for name, hits in npm_all.items():

        if hits:

            flat[name] = hits[0]

    for name, hits in py_all.items():

        if name not in flat and hits:

            flat[name] = hits[0]

    for key, val in pom.items():

        if key not in flat:

            flat[key] = val

    conflicts = npm_conflicts(npm_all)

    try:
        from maven_effective import index_maven_effective

        for key, val in index_maven_effective(root).items():
            if key not in flat:
                flat[key] = val
    except ImportError:
        pass

    return ManifestIndexResult(

        flat=flat,

        npm_all=npm_all,

        pyproject_all=py_all,

        conflicts=conflicts,

        pkg_files=sum(1 for _ in iter_package_json(root)),

        pom_files=sum(1 for _ in iter_manifests(root, "pom.xml")),

        pyproject_files=sum(1 for _ in iter_manifests(root, "pyproject.toml")),

    )

# Backward-compatible tuple API for older callers

def build_manifest_index_legacy(root: Path) -> tuple[dict[str, tuple[str, str]], int, int]:

    r = build_manifest_index(root)

    return r.flat, r.pkg_files, r.pom_files

