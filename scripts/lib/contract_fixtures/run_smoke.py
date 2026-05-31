#!/usr/bin/env python3
"""Smoke tests for stack_contract (exit codes for evals 10–12)."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from stack_contract import check_contract  # noqa: E402


def _write_pkg(root: Path, rel: str, deps: dict[str, str]) -> None:
    d = root / rel
    d.mkdir(parents=True, exist_ok=True)
    (d / "package.json").write_text(
        json.dumps({"name": rel.replace("/", "-"), "dependencies": deps}, indent=2),
        encoding="utf-8",
    )


def _approved(pins: dict[str, str]) -> Path:
    p = Path(tempfile.mkdtemp()) / "approved-pins.json"
    p.write_text(json.dumps({"pins": pins}, indent=2), encoding="utf-8")
    return p


def test_semver_pass() -> None:
    root = Path(tempfile.mkdtemp())
    _write_pkg(root, "apps/web", {"next": "^14.2.15"})
    pins = _approved({"next": "14.2.15"})
    code, lines = check_contract(root, pins, strict=True)
    assert code == 0, lines
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def test_strict_missing() -> None:
    root = Path(tempfile.mkdtemp())
    _write_pkg(root, ".", {"react": "18.3.1"})
    pins = _approved({"missing-pkg": "1.0.0"})
    code, _ = check_contract(root, pins, strict=True)
    assert code == 1
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def test_no_false_conflict_semver_equivalent() -> None:
    root = Path(tempfile.mkdtemp())
    _write_pkg(root, "apps/a", {"react": "^18.3.1"})
    _write_pkg(root, "apps/b", {"react": "18.3.1"})
    pins = _approved({"react": "18.3.1"})
    code, lines = check_contract(root, pins, strict=False)
    assert code == 0, lines
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def test_maven_bom_resolved() -> None:
    root = Path(tempfile.mkdtemp())
    pom = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.test</groupId>
  <artifactId>demo</artifactId>
  <version>1.0.0</version>
  <properties>
    <spring-boot.version>3.2.0</spring-boot.version>
  </properties>
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-web</artifactId>
        <version>${spring-boot.version}</version>
      </dependency>
    </dependencies>
  </dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
  </dependencies>
</project>
"""
    (root / "pom.xml").write_text(pom, encoding="utf-8")
    from manifest_index import build_manifest_index

    hit = build_manifest_index(root).flat.get("spring-boot-starter-web")
    assert hit is not None and hit[0] == "3.2.0", hit
    assert "bom-resolved" in hit[1]
    pins = _approved({"spring-boot-starter-web": "3.2.0"})
    code, lines = check_contract(root, pins, strict=True)
    assert code == 0, lines
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def test_conflict() -> None:
    root = Path(tempfile.mkdtemp())
    _write_pkg(root, "apps/a", {"react": "^18.0.0"})
    _write_pkg(root, "apps/b", {"react": "19.0.0"})
    pins = _approved({"react": "18.3.1"})
    code, lines = check_contract(root, pins, strict=False)
    assert code == 1, lines
    assert any("CONFLICT" in ln for ln in lines)
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def test_snapshot_diff() -> None:
    root = Path(tempfile.mkdtemp())
    pkg = root / "package.json"
    pkg.write_text('{"name":"x","dependencies":{"a":"1.0.0"}}', encoding="utf-8")
    from manifest_snapshot import diff_snapshot, write_snapshot

    snap = write_snapshot(root)
    pkg.write_text('{"name":"x","dependencies":{"a":"2.0.0"}}', encoding="utf-8")
    changed, removed = diff_snapshot(root, snap)
    assert changed, (changed, removed)
    shutil.rmtree(root, ignore_errors=True)


def test_uv_lock_drift_detection() -> None:
    root = Path(tempfile.mkdtemp())
    (root / "pyproject.toml").write_text(
        '[project]\nname = "x"\nversion = "0.1.0"\nrequires-python = ">=3.12"\n'
        "dependencies = [\n"
        '    "fastapi>=0.115.0",\n'
        "]\n",
        encoding="utf-8",
    )
    uv_lock = """version = 1
requires-python = ">=3.12"

[[package]]
name = "fastapi"
version = "0.115.6"
source = { registry = "https://pypi.org/simple" }
"""
    (root / "uv.lock").write_text(uv_lock, encoding="utf-8")
    pins = _approved({"fastapi": "0.99.0"})
    code, lines = check_contract(root, pins, strict=False, with_lockfiles=True)
    assert code == 1, lines
    assert any("LOCKFILE DRIFT" in ln and "fastapi" in ln for ln in lines)
    pins_ok = _approved({"fastapi": "0.115.6"})
    code2, lines2 = check_contract(root, pins_ok, strict=False, with_lockfiles=True)
    assert code2 == 0, lines2
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)
    pins_ok.unlink(missing_ok=True)


def test_lockfile_drift_detection() -> None:
    root = Path(tempfile.mkdtemp())
    (root / "package.json").write_text(
        '{"name":"x","dependencies":{"next":"16.0.0"}}', encoding="utf-8"
    )
    lock = {
        "name": "x",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "x", "dependencies": {"next": "16.0.0"}},
            "node_modules/next": {"version": "16.1.6"},
        },
    }
    (root / "package-lock.json").write_text(json.dumps(lock), encoding="utf-8")
    pins = _approved({"next": "16.0.0"})
    code, lines = check_contract(root, pins, strict=False, with_lockfiles=True)
    assert code == 1, lines
    assert any("LOCKFILE DRIFT" in ln for ln in lines)
    shutil.rmtree(root, ignore_errors=True)
    pins.unlink(missing_ok=True)


def main() -> int:
    test_semver_pass()
    test_strict_missing()
    test_no_false_conflict_semver_equivalent()
    test_maven_bom_resolved()
    test_snapshot_diff()
    test_uv_lock_drift_detection()
    test_lockfile_drift_detection()
    test_conflict()
    print("contract_fixtures: all smoke tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
