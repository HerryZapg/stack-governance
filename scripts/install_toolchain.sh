#!/usr/bin/env bash
# Install bundled stack-governance toolchain into TARGET repo (default: cwd).
set -euo pipefail

SKILL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-$(pwd)}"
DRY_RUN=0
FORCE=0
WITH_CI=0
INSTALL_CI_WORKFLOW=0
INSTALL_GATE=0
INSTALL_CURSOR_HOOKS=0

shift || true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --force) FORCE=1 ;;
    --with-ci) WITH_CI=1 ;;
    --install-ci-workflow) INSTALL_CI_WORKFLOW=1 ;;
    --install-gate) INSTALL_GATE=1 ;;
    --install-cursor-hooks) INSTALL_CURSOR_HOOKS=1 ;;
    *) TARGET="$1" ;;
  esac
  shift
done

PY=python3
command -v python3 >/dev/null 2>&1 || PY=python

ARGS=("$SKILL_ROOT/scripts/scaffold_repo.py" "--target" "$TARGET")
[[ $DRY_RUN -eq 1 ]] && ARGS+=("--dry-run")
[[ $FORCE -eq 1 ]] && ARGS+=("--force")
[[ $WITH_CI -eq 1 ]] && ARGS+=("--with-ci")
[[ $INSTALL_CI_WORKFLOW -eq 1 ]] && ARGS+=("--install-ci-workflow")
[[ $INSTALL_CURSOR_HOOKS -eq 1 ]] && ARGS+=("--install-cursor-hooks")

"$PY" "${ARGS[@]}"

if [[ $INSTALL_GATE -eq 1 ]]; then
  mkdir -p "$TARGET/.cursor/rules"
  cp "$SKILL_ROOT/templates/stack-governance-gate.mdc" "$TARGET/.cursor/rules/stack-governance-gate.mdc"
  echo "[ok] installed .cursor/rules/stack-governance-gate.mdc"
fi

echo "Done. Skill root: $SKILL_ROOT"
