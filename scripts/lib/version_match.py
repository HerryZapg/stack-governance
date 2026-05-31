"""Version comparison for stack contract (approved pin vs manifest spec)."""

from __future__ import annotations

import re

_SEMVER_CORE = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def _core_triple(s: str) -> tuple[int, int, int] | None:
    m = _SEMVER_CORE.match(s.strip().lstrip("v"))
    if not m:
        return None
    parts = [int(x) if x is not None else 0 for x in m.groups()]
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def _has_range_prefix(s: str) -> bool:
    t = s.strip()
    return t.startswith(("^", "~", ">=", ">", "<=", "<", "||", "!"))


def _fallback_range_satisfies(spec: str, version: str) -> bool:
    """Minimal semver logic when packaging is unavailable."""
    spec = spec.strip()
    ver = version.strip().lstrip("v")
    vt = _core_triple(ver)
    if vt is None:
        return spec == version

    if spec.startswith("^"):
        base = _core_triple(spec[1:])
        if base is None:
            return False
        if base[0] > 0:
            return vt[0] == base[0]
        if base[1] > 0:
            return vt[0] == base[0] and vt[1] == base[1]
        return vt >= base

    if spec.startswith("~"):
        base = _core_triple(spec[1:])
        if base is None:
            return False
        return vt[0] == base[0] and vt[1] == base[1]

    if spec.startswith(">="):
        base = _core_triple(spec[2:].strip())
        return base is not None and vt >= base

    return False


def versions_match(approved: str, found: str) -> bool:
    """True if approved pin and manifest spec are compatible."""
    a, f = approved.strip(), found.strip()
    if a == f:
        return True

    at, ft = _core_triple(a), _core_triple(f)
    if at and ft and not _has_range_prefix(a) and not _has_range_prefix(f):
        if at == ft:
            return True

    try:
        from packaging.specifiers import SpecifierSet
        from packaging.version import Version

        if _has_range_prefix(f) and at:
            return Version(f"{at[0]}.{at[1]}.{at[2]}") in SpecifierSet(f)
        if _has_range_prefix(a) and ft:
            return Version(f"{ft[0]}.{ft[1]}.{ft[2]}") in SpecifierSet(a)
        if at and ft:
            return Version(f"{at[0]}.{at[1]}.{at[2]}") == Version(f"{ft[0]}.{ft[1]}.{ft[2]}")
    except Exception:
        pass

    if _has_range_prefix(f):
        return _fallback_range_satisfies(f, a)
    if _has_range_prefix(a):
        return _fallback_range_satisfies(a, f)

    if at and ft:
        return at == ft
    return False
