#!/usr/bin/env sh
# Optional pre-commit: fail if approved-pins drift from manifests.
# Install: cp templates/hooks/pre-commit-stack-contract.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Requires: docs/approved-pins.json (post stack approved)

set -eu
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

APPROVED="$ROOT/docs/approved-pins.json"
CONTRACT="$ROOT/scripts/lib/stack_contract.py"
if [ ! -f "$APPROVED" ] || [ ! -f "$CONTRACT" ]; then
  exit 0
fi

PY=""
for c in "py -3" python3 python; do
  if $c -c "import sys" 2>/dev/null; then
    PY=$c
    break
  fi
done
if [ -z "$PY" ]; then
  echo "pre-commit: Python required for stack contract"
  exit 1
fi

$PY "$CONTRACT" "$ROOT" "$APPROVED" --strict
echo "pre-commit: stack contract OK"
