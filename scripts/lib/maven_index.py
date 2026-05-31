"""Maven POM indexing: properties, dependencyManagement, BOM-resolved deps.

Does not download artifacts from Maven Central. Import-scope BOMs are only
merged when a matching pom.xml exists under the repository tree.
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree as ET

_PROP_REF = re.compile(r"\$\{([^}]+)\}")


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _text(el: ET.Element | None) -> str | None:
    if el is not None and el.text:
        return el.text.strip()
    return None


def collect_properties(proj: ET.Element) -> dict[str, str]:
    props: dict[str, str] = {}
    block = proj.find("{*}properties")
    if block is None:
        return props
    for child in block:
        val = _text(child)
        if val:
            props[_local_tag(child.tag)] = val
    return props


def resolve_property_refs(value: str, props: dict[str, str], depth: int = 0) -> str:
    if depth > 12 or "${" not in value:
        return value

    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in props:
            return resolve_property_refs(props[key], props, depth + 1)
        return match.group(0)

    return _PROP_REF.sub(repl, value)


def _dependency_entries(container: ET.Element | None) -> list[ET.Element]:
    if container is None:
        return []
    deps = container.find("{*}dependencies")
    if deps is not None:
        return list(deps.findall("{*}dependency"))
    return list(container.findall("{*}dependency"))


def _parse_dependency(
    dep: ET.Element, props: dict[str, str], src: str, source_suffix: str
) -> tuple[str, str, str] | None:
    """Return (artifactId, resolvedVersion, source) or None."""
    gid = _text(dep.find("{*}groupId"))
    aid = _text(dep.find("{*}artifactId"))
    if not aid:
        return None
    ver_el = dep.find("{*}version")
    raw_ver = _text(ver_el) if ver_el is not None else None
    resolved = resolve_property_refs(raw_ver, props) if raw_ver else None
    if not resolved:
        return None
    where = f"{src}:{source_suffix}"
    return aid, resolved, where


def _dependency_management_map(
    proj: ET.Element, props: dict[str, str], src: str
) -> dict[str, tuple[str, str]]:
    out: dict[str, tuple[str, str]] = {}
    dm = proj.find("{*}dependencyManagement")
    if dm is None:
        return out
    for dep in _dependency_entries(dm):
        scope = _text(dep.find("{*}scope"))
        typ = _text(dep.find("{*}type"))
        if scope == "import" and typ == "pom":
            continue
        parsed = _parse_dependency(dep, props, src, "dependencyManagement")
        if not parsed:
            continue
        aid, ver, where = parsed
        out[aid] = (ver, where)
        gid = _text(dep.find("{*}groupId"))
        if gid:
            out[f"{gid}:{aid}"] = (ver, where)
    return out


def _try_merge_local_bom(
    proj: ET.Element,
    props: dict[str, str],
    src: str,
    pom_path: Path,
    root: Path,
    out: dict[str, tuple[str, str]],
) -> None:
    """If dependencyManagement imports a pom and a local file exists, merge its DM."""
    dm = proj.find("{*}dependencyManagement")
    if dm is None:
        return
    for dep in _dependency_entries(dm):
        scope = _text(dep.find("{*}scope"))
        typ = _text(dep.find("{*}type"))
        if scope != "import" or typ != "pom":
            continue
        bom_aid = _text(dep.find("{*}artifactId"))
        bom_gid = _text(dep.find("{*}groupId"))
        if not bom_aid:
            continue
        candidates = list(root.rglob(f"{bom_aid}/pom.xml")) + list(root.rglob(f"*{bom_aid}*/pom.xml"))
        for candidate in candidates[:3]:
            try:
                bom_root = ET.parse(str(candidate)).getroot()
            except ET.ParseError:
                continue
            bom_props = collect_properties(bom_root)
            merged_props = {**props, **bom_props}
            for k, v in _dependency_management_map(bom_root, merged_props, str(candidate)).items():
                if k not in out:
                    out[k] = v
            break


def index_one_pom(pom: Path, root: Path, rel_fn) -> dict[str, tuple[str, str]]:
    try:
        proj = ET.parse(str(pom)).getroot()
    except ET.ParseError:
        return {}

    src = rel_fn(root, pom)
    out: dict[str, tuple[str, str]] = {}
    props = collect_properties(proj)

    parent = proj.find("{*}parent")
    if parent is not None:
        aid = _text(parent.find("{*}artifactId"))
        ver = _text(parent.find("{*}version"))
        if aid and ver:
            out[aid] = (resolve_property_refs(ver, props), f"{src}:parent")

    for key, val in props.items():
        out[key] = (val, f"{src}:properties.{key}")

    dm = _dependency_management_map(proj, props, src)
    _try_merge_local_bom(proj, props, src, pom, root, dm)

    for key, val in dm.items():
        if key not in out:
            out[key] = val

    deps_block = proj.find("{*}dependencies")
    for dep in _dependency_entries(deps_block):
        parsed = _parse_dependency(dep, props, src, "dependency")
        if parsed:
            aid, ver, where = parsed
            out[aid] = (ver, where)
            continue
        aid = _text(dep.find("{*}artifactId"))
        if not aid:
            continue
        hit = dm.get(aid)
        if hit:
            out[aid] = (hit[0], f"{src}:dependency(bom-resolved)")
            continue
        gid = _text(dep.find("{*}groupId"))
        if gid and f"{gid}:{aid}" in dm:
            ver, _ = dm[f"{gid}:{aid}"]
            out[aid] = (ver, f"{src}:dependency(bom-resolved)")

    return out
