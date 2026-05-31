#!/usr/bin/env python3
"""Smoke tests for stack_audit_validate (evals 13-15)."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from stack_audit_validate import (  # noqa: E402
    check_audit_artifacts,
    is_valid_library_id,
    validate_advisory,
    validate_approved_pins,
    validate_c7_state,
    validate_verified_records,
)


def test_library_id_rules() -> None:
    assert is_valid_library_id("/vercel/ai")
    assert not is_valid_library_id("latest")
    assert not is_valid_library_id("current")
    assert not is_valid_library_id("")


def test_advisory_resolved_requires_lid() -> None:
    advisory = {
        "context7_overrides": {
            "fastapi": {
                "recommended": ">=0.115",
                "context7": {"status": "resolved", "library_id": "/fastapi/fastapi"},
            },
            "bad": {
                "recommended": "1.0",
                "context7": {"status": "resolved"},
            },
        }
    }
    errs = validate_advisory(advisory)
    assert any("bad" in e for e in errs), errs
    assert len(errs) == 1


def test_c7_state_verified() -> None:
    state = {
        "verified": [
            {"package": "ai", "status": "resolved", "library_id": "/vercel/ai"},
            {"package": "x", "status": "resolved"},
        ]
    }
    errs = validate_c7_state(state)
    assert len(errs) == 1
    assert "x" in errs[0]


def test_approved_pins_evidence() -> None:
    pins = {
        "pins": {"ai": "4.0"},
        "evidence": {"ai": "resolved", "next": "registry"},
        "library_ids": {"ai": "/vercel/ai"},
    }
    assert validate_approved_pins(pins) == []
    bad = {
        "pins": {"python": "3.12"},
        "evidence": {"python": "resolved"},
        "library_ids": {},
    }
    errs = validate_approved_pins(bad)
    assert len(errs) == 1


def test_check_artifacts_strict_repo() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    (docs / "approved-pins.json").write_text(
        json.dumps(
            {
                "pins": {"ai": "4.0"},
                "evidence": {"ai": "resolved"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code, lines = check_audit_artifacts(root, phase="post-close", strict=True)
    assert code == 1, lines
    shutil.rmtree(root, ignore_errors=True)


def test_check_artifacts_ok_repo() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    (docs / "approved-pins.json").write_text(
        json.dumps(
            {
                "pins": {"ai": "4.0"},
                "evidence": {"ai": "resolved", "next": "registry"},
                "library_ids": {"ai": "/vercel/ai"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (docs / "stack-c7-state.json").write_text(
        json.dumps(
            {
                "verified": [
                    {"package": "ai", "status": "resolved", "library_id": "/vercel/ai"}
                ],
                "pending_tier1": [],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    code, lines = check_audit_artifacts(root, phase="all", strict=True)
    assert code == 0, lines
    shutil.rmtree(root, ignore_errors=True)


def test_verified_record_format() -> None:
    errs = validate_verified_records(
        [{"package": "ai", "status": "resolved", "library_id": "/vercel/ai"}],
        force=False,
    )
    assert errs == []
    errs = validate_verified_records(
        [{"package": "ai", "status": "resolved"}],
        force=False,
    )
    assert len(errs) == 1


def test_c7_log_validate() -> None:
    root = Path(tempfile.mkdtemp())
    docs = root / "docs"
    docs.mkdir()
    (docs / "approved-pins.json").write_text(
        json.dumps(
            {
                "pins": {"ai": "4.0"},
                "evidence": {"ai": "resolved"},
                "library_ids": {"ai": "/vercel/ai"},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    from stack_c7_log import validate_log

    code, _ = validate_log(root, strict=True)
    assert code == 1
    log = docs / "stack-c7-log.jsonl"
    log.write_text(
        '{"schema_version":1,"tool":"query-docs","package":"ai","library_id":"/vercel/ai"}\n',
        encoding="utf-8",
    )
    code2, _ = validate_log(root, strict=True)
    assert code2 == 0
    shutil.rmtree(root, ignore_errors=True)


def main() -> int:
    test_library_id_rules()
    test_advisory_resolved_requires_lid()
    test_c7_state_verified()
    test_approved_pins_evidence()
    test_check_artifacts_strict_repo()
    test_check_artifacts_ok_repo()
    test_verified_record_format()
    test_c7_log_validate()
    print("audit_fixtures: all smoke tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
