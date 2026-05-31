#!/usr/bin/env python3
"""Run mechanical stack-governance checks (evals 10-15 harness).

Usage:
  python scripts/run_mechanical_evals.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
CONTRACT_SMOKE = SKILL_ROOT / "scripts" / "lib" / "contract_fixtures" / "run_smoke.py"
AUDIT_SMOKE = SKILL_ROOT / "scripts" / "lib" / "contract_fixtures" / "run_audit_smoke.py"
P4C_SMOKE = SKILL_ROOT / "scripts" / "lib" / "contract_fixtures" / "run_p4c_smoke.py"


def run_script(path: Path) -> int:
    if not path.is_file():
        print(f"error: missing {path}", file=sys.stderr)
        return 2
    print(f"[mechanical] running {path.relative_to(SKILL_ROOT)}")
    r = subprocess.run([sys.executable, str(path)], cwd=str(SKILL_ROOT))
    if r.returncode != 0:
        print(f"[mechanical] FAILED {path.name}", file=sys.stderr)
    return r.returncode


def main() -> int:
    for smoke in (CONTRACT_SMOKE, AUDIT_SMOKE, P4C_SMOKE):
        code = run_script(smoke)
        if code != 0:
            return code
    print("[mechanical] all checks passed (contract + audit + p4c)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
