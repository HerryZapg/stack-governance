#!/usr/bin/env sh
# Optional post-stack-approved hook (ROI-9): verify close artifacts + contract on commit.
# Install: cp templates/hooks/post-stack-approved.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
# Or merge into existing pre-commit after stack approved.

set -eu
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"

APPROVED="$ROOT/docs/approved-pins.json"
if [ ! -f "$APPROVED" ]; then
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
  echo "pre-commit: Python required for stack governance"
  exit 1
fi

export STACK_FORBID_ALLOW_THEATER=1

ROI="$ROOT/scripts/lib/stack_roi_verify.py"
CONTRACT="$ROOT/scripts/lib/stack_contract.py"
if [ -f "$ROI" ]; then
  $PY "$ROI" --repo "$ROOT" --require-s6 || exit 1
fi
if [ -f "$CONTRACT" ]; then
  $PY "$CONTRACT" "$ROOT" "$APPROVED" --strict --block-unapproved || exit 1
fi
echo "pre-commit: stack ROI-9 + contract OK"
