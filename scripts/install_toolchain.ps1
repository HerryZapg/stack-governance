# Install bundled stack-governance toolchain into the current repo (parent of scripts/ = repo root).
param(
    [string]$Target = (Get-Location).Path,
    [switch]$DryRun,
    [switch]$Force,
    [switch]$WithCi,
    [switch]$InstallCiWorkflow,
    [switch]$InstallGate,
    [switch]$InstallCursorHooks
)

$SkillRoot = Split-Path -Parent $PSScriptRoot
$Py = if (Get-Command py -ErrorAction SilentlyContinue) { "py", "-3" } else { "python" }

$args = @(
    "$SkillRoot\scripts\scaffold_repo.py",
    "--target", $Target
)
if ($DryRun) { $args += "--dry-run" }
if ($Force) { $args += "--force" }
if ($WithCi) { $args += "--with-ci" }
if ($InstallCiWorkflow) { $args += "--install-ci-workflow" }
if ($InstallCursorHooks) { $args += "--install-cursor-hooks" }

& $Py[0] $Py[1] @args
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if ($InstallGate) {
    $rulesDir = Join-Path $Target ".cursor\rules"
    New-Item -ItemType Directory -Force -Path $rulesDir | Out-Null
    Copy-Item "$SkillRoot\templates\stack-governance-gate.mdc" (Join-Path $rulesDir "stack-governance-gate.mdc") -Force
    Write-Host "[ok] installed .cursor/rules/stack-governance-gate.mdc"
}

Write-Host "Done. Skill root: $SkillRoot"
Write-Host "Tip: re-run with -Force after upgrading stack-governance to refresh scripts (stack_close, planner, unapproved guard, roi verify)."
Write-Host "ROI-9: use -InstallGate -InstallCiWorkflow together for full mechanical pipeline."
