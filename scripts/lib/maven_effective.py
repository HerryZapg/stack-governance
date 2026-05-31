"""Optional Maven effective POM indexing when mvn is on PATH."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from manifest_index import iter_manifests, rel


def _pick_root_pom(repo: Path) -> Path | None:
    poms = list(iter_manifests(repo, "pom.xml"))
    if not poms:
        return None
    return min(poms, key=lambda p: len(p.relative_to(repo).parts))


def index_maven_effective(repo: Path, *, timeout_sec: int = 120) -> dict[str, tuple[str, str]]:
    if os.environ.get("STACK_MAVEN_EFFECTIVE", "").strip() not in ("1", "true", "yes"):
        return {}
    mvn = shutil.which("mvn") or shutil.which("mvn.cmd")
    if not mvn:
        return {}
    pom = _pick_root_pom(repo)
    if not pom:
        return {}

    from maven_index import index_one_pom as maven_index_pom

    with tempfile.TemporaryDirectory() as tmp:
        out_xml = Path(tmp) / "effective-pom.xml"
        cmd = [
            mvn,
            "-f",
            str(pom),
            "-q",
            "org.apache.maven.plugins:maven-help-plugin:3.5.1:effective-pom",
            f"-Doutput={out_xml}",
        ]
        try:
            r = subprocess.run(
                cmd,
                cwd=str(repo),
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
        except (subprocess.TimeoutExpired, OSError):
            return {}
        if r.returncode != 0 or not out_xml.is_file():
            return {}
        indexed = maven_index_pom(out_xml, repo, rel)
        prefixed: dict[str, tuple[str, str]] = {}
        for key, (ver, where) in indexed.items():
            prefixed[key] = (ver, f"{rel(repo, pom)}:effective-pom")
        return prefixed
