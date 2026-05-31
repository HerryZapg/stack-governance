#!/usr/bin/env bash
# Full-stack preflight via scripts/lib/stack_check.py
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

YES=0
STRICT=0
CI_FLAG=0
if [[ "${CI:-}" == "true" ]] || [[ "${CHECK_ENV_CI:-}" == "1" ]]; then
  CI_FLAG=1
  YES=1
fi
for arg in "$@"; do
  case "$arg" in
    -y|--yes) YES=1 ;;
    --strict) STRICT=1 ;;
  esac
done

ctx7_warn() {
  local tech_name=$1
  local msg=$2
  echo ""
  printf '\033[43;30m CONTEXT7 \033[0m \033[43;30m %s \033[0m\n' "$tech_name"
  printf '\033[33m%s\033[0m\n' "$msg"
  printf '\033[33m%s\033[0m\n' "Investigate official docs before confirming deployment."
  echo ""
}

pick_python() {
  local tag bin
  if command -v py >/dev/null 2>&1; then
    for tag in 3.13 3.12 3.11 3.10 3.9; do
      if py -"$tag" -c "import sys" 2>/dev/null; then
        echo "py -$tag"
        return 0
      fi
    done
  fi
  for bin in python3.12 python3 python; do
    if command -v "$bin" >/dev/null 2>&1; then
      echo "$bin"
      return 0
    fi
  done
  return 1
}

PY_CMD=$(pick_python) || {
  echo "ERROR: Python required to run scripts/lib/stack_check.py"
  exit 1
}

ARGS=()
(( YES )) && ARGS+=(-y)
(( STRICT )) && ARGS+=(--strict)
(( CI_FLAG )) && ARGS+=(--ci)

# shellcheck disable=SC2207
PARTS=($PY_CMD)
set +e
OUTPUT=$("${PARTS[@]}" "$ROOT/scripts/lib/stack_check.py" "${ARGS[@]}" 2>&1)
CODE=$?
set -e

while IFS= read -r line; do
  if [[ "$line" =~ ^@CTX7\|([^|]+)\|([^|]+)\|(.+)$ ]]; then
    ctx7_warn "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}"
  elif [[ "$line" =~ ^@OK\|(.+)$ ]]; then
    echo "OK: ${BASH_REMATCH[1]}"
  elif [[ "$line" =~ ^@WARN\|(.+)$ ]]; then
    echo "WARNING: ${BASH_REMATCH[1]}"
  elif [[ "$line" =~ ^@ERR\|(.+)$ ]]; then
    echo "ERROR: ${BASH_REMATCH[1]}"
  elif [[ "$line" =~ ^@INFO\|(.+)$ ]]; then
    echo "INFO: ${BASH_REMATCH[1]}"
  else
    echo "$line"
  fi
done <<< "$OUTPUT"

if [[ "$CODE" -ne 0 ]]; then
  exit "$CODE"
fi

if [[ "${STACK_MANIFEST_GUARD:-}" == "1" ]] && [[ -f "$ROOT/scripts/lib/manifest_guard.py" ]]; then
  set +e
  "${PARTS[@]}" "$ROOT/scripts/lib/manifest_guard.py" --repo "$ROOT"
  GUARD_CODE=$?
  set -e
  if [[ "$GUARD_CODE" -ne 0 ]]; then
    exit "$GUARD_CODE"
  fi
fi

GATE="$ROOT/scripts/stack_gate.py"
if [[ -f "$GATE" ]] && [[ -f "$ROOT/docs/approved-pins.json" ]] && [[ "${STACK_POST_CLOSE_VERIFY:-1}" != "0" ]]; then
  echo ""
  echo "=== Stack gate (close report + snapshot) ==="
  set +e
  GATE_OUT=$("${PARTS[@]}" "$GATE" --repo "$ROOT" 2>&1)
  GATE_CODE=$?
  set -e
  echo "$GATE_OUT"
  if [[ "$GATE_CODE" -ne 0 ]]; then
    echo "ERROR: stack_gate failed — run stack_close.py after stack approved"
    exit 1
  fi
fi

AUDIT="$ROOT/scripts/lib/stack_audit_validate.py"
APPROVED="$ROOT/docs/approved-pins.json"
ADVISORY="$ROOT/docs/stack-advisory.json"
C7STATE="$ROOT/docs/stack-c7-state.json"
if [[ -f "$AUDIT" ]] && { [[ -f "$APPROVED" ]] || [[ -f "$ADVISORY" ]] || [[ -f "$C7STATE" ]]; }; then
  AUDIT_PHASE=pre-approve
  [[ -f "$APPROVED" ]] && AUDIT_PHASE=post-close
  AUDIT_STRICT=0
  if (( STRICT )) || [[ "${STACK_AUDIT_STRICT:-}" == "1" ]] || [[ "${STACK_REQUIRE_APPROVED:-}" == "1" ]] || (( CI_FLAG )); then
    AUDIT_STRICT=1
  fi
  echo ""
  echo "=== Stack audit (G4-MECH / Context7 evidence) ==="
  set +e
  AUDIT_ARGS=(--repo "$ROOT" --phase "$AUDIT_PHASE")
  (( AUDIT_STRICT )) && AUDIT_ARGS+=(--strict)
  AUDIT_OUT=$("${PARTS[@]}" "$AUDIT" "${AUDIT_ARGS[@]}" 2>&1)
  AUDIT_CODE=$?
  set -e
  echo "$AUDIT_OUT"
  if [[ "$AUDIT_CODE" -ne 0 ]]; then
    echo "ERROR: stack audit failed (resolved without library_id?) - see gap-remediation-p4a.md"
    exit 1
  fi
  echo "OK: stack audit passed (phase=$AUDIT_PHASE)"
fi

CONTRACT="$ROOT/scripts/lib/stack_contract.py"
if [[ ! -f "$APPROVED" ]]; then
  if [[ "${STACK_REQUIRE_APPROVED:-}" == "1" ]]; then
    echo "ERROR: STACK_REQUIRE_APPROVED=1 but docs/approved-pins.json is missing"
    exit 1
  fi
  echo "INFO: no docs/approved-pins.json - stack contract check skipped (pre stack approved)"
  exit 0
fi
if [[ ! -f "$CONTRACT" ]]; then
  echo "WARNING: stack_contract.py missing - run install_toolchain"
  exit 0
fi

echo ""
echo "=== Stack contract (approved-pins vs manifests) ==="
set +e
LOCK_ARG=()
if [[ "${STACK_CONTRACT_LOCKFILES:-}" == "1" ]]; then
  LOCK_ARG=(--with-lockfiles)
fi
BLOCK_ARG=()
if [[ "${STACK_BLOCK_UNAPPROVED:-1}" != "0" ]]; then
  BLOCK_ARG=(--block-unapproved)
fi
CONTRACT_OUT=$("${PARTS[@]}" "$CONTRACT" "$ROOT" "$APPROVED" --strict "${LOCK_ARG[@]}" "${BLOCK_ARG[@]}" 2>&1)
CONTRACT_CODE=$?
set -e
echo "$CONTRACT_OUT"
if [[ "$CONTRACT_CODE" -ne 0 ]]; then
  echo "ERROR: stack contract failed (DRIFT or MISSING pin) - fix manifests or re-approve stack"
  exit 1
fi
echo "OK: stack contract passed"
exit 0
