param(
  [switch]$Yes,
  [switch]$Strict,
  [switch]$RequireApproved
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if ($env:CI -eq "true" -or $env:CHECK_ENV_CI -eq "1") {
  $Yes = $true
}
if ($env:STACK_REQUIRE_APPROVED -eq "1") {
  $RequireApproved = $true
}

function Write-Ctx7Highlight([string]$TechName, [string]$Message) {
  Write-Host ""
  Write-Host " CONTEXT7 " -NoNewline -ForegroundColor Black -BackgroundColor Yellow
  Write-Host " $TechName " -NoNewline -ForegroundColor Black -BackgroundColor Yellow
  Write-Host ""
  Write-Host $Message -ForegroundColor Yellow
  Write-Host " Investigate official docs before confirming deployment. " -ForegroundColor Yellow
  Write-Host ""
}

function Invoke-StackCheck {
  param([string[]]$PyArgs)

  $pyCode = 'import sys; print(sys.version_info.major, sys.version_info.minor)'
  $runner = $null
  foreach ($tag in @("3.13", "3.12", "3.11", "3.10", "3.9")) {
    try {
      $null = & py "-$tag" -c $pyCode 2>$null
      if ($LASTEXITCODE -eq 0) {
        $runner = @("py", "-$tag")
        break
      }
    } catch { }
  }
  if (-not $runner) {
    foreach ($bin in @("python3", "python")) {
      if (Get-Command $bin -ErrorAction SilentlyContinue) {
        $runner = @($bin)
        break
      }
    }
  }
  if (-not $runner) {
    Write-Host "ERROR: Python required to run stack preflight (scripts/lib/stack_check.py)" -ForegroundColor Red
    exit 1
  }

  $script = Join-Path $Root "scripts\lib\stack_check.py"
  $allArgs = @($script) + $PyArgs
  $proc = & $runner[0] $runner[1..($runner.Length - 1)] @allArgs 2>&1
  $exitCode = $LASTEXITCODE

  foreach ($line in $proc) {
    if ($line -match '^@CTX7\|([^|]+)\|([^|]+)\|(.+)$') {
      Write-Ctx7Highlight $Matches[2] $Matches[3]
      continue
    }
    if ($line -match '^@OK\|(.+)$') {
      Write-Host "OK: $($Matches[1])" -ForegroundColor Green
      continue
    }
    if ($line -match '^@WARN\|(.+)$') {
      Write-Host "WARNING: $($Matches[1])" -ForegroundColor Yellow
      continue
    }
    if ($line -match '^@ERR\|(.+)$') {
      Write-Host "ERROR: $($Matches[1])" -ForegroundColor Red
      continue
    }
    if ($line -match '^@INFO\|(.+)$') {
      Write-Host "INFO: $($Matches[1])" -ForegroundColor DarkGray
      continue
    }
    Write-Host $line
  }

  return $exitCode
}

$argsList = @()
if ($Yes) { $argsList += "-y" }
if ($Strict) { $argsList += "--strict" }
if ($env:CHECK_ENV_CI -eq "1" -or $env:CI -eq "true") { $argsList += "--ci" }

function Invoke-StackContract {
  $approved = Join-Path $Root "docs\approved-pins.json"
  if (-not (Test-Path $approved)) {
    if ($RequireApproved) {
      Write-Host "ERROR: STACK_REQUIRE_APPROVED=1 but docs/approved-pins.json is missing" -ForegroundColor Red
      return 1
    }
    Write-Host "INFO: no docs/approved-pins.json - stack contract check skipped (pre stack approved)" -ForegroundColor DarkGray
    return 0
  }

  $contract = Join-Path $Root "scripts\lib\stack_contract.py"
  if (-not (Test-Path $contract)) {
    Write-Host "WARNING: stack_contract.py missing - run install_toolchain" -ForegroundColor Yellow
    return 0
  }

  Write-Host ""
  Write-Host "=== Stack contract (approved-pins vs manifests) ===" -ForegroundColor Cyan

  $pyCode = 'import sys; print(sys.version_info.major, sys.version_info.minor)'
  $runner = $null
  foreach ($tag in @("3.13", "3.12", "3.11", "3.10", "3.9")) {
    try {
      $null = & py "-$tag" -c $pyCode 2>$null
      if ($LASTEXITCODE -eq 0) {
        $runner = @("py", "-$tag")
        break
      }
    } catch { }
  }
  if (-not $runner) {
    foreach ($bin in @("python3", "python")) {
      if (Get-Command $bin -ErrorAction SilentlyContinue) {
        $runner = @($bin)
        break
      }
    }
  }
  if (-not $runner) {
    Write-Host "ERROR: Python required for stack_contract.py" -ForegroundColor Red
    return 1
  }

  $contractArgs = @($contract, $Root, $approved, "--strict")
  if ($env:STACK_CONTRACT_LOCKFILES -eq "1") { $contractArgs += "--with-lockfiles" }
  if ($env:STACK_BLOCK_UNAPPROVED -ne "0") { $contractArgs += "--block-unapproved" }
  & $runner[0] $runner[1..($runner.Length - 1)] @contractArgs
  $c = $LASTEXITCODE
  if ($c -ne 0) {
    Write-Host "ERROR: stack contract failed (DRIFT or MISSING pin) - fix manifests or re-approve stack" -ForegroundColor Red
  } else {
    Write-Host "OK: stack contract passed" -ForegroundColor Green
  }
  return $c
}

function Invoke-StackAudit {
  $audit = Join-Path $Root "scripts\lib\stack_audit_validate.py"
  if (-not (Test-Path $audit)) { return 0 }

  $approved = Join-Path $Root "docs\approved-pins.json"
  $advisory = Join-Path $Root "docs\stack-advisory.json"
  $c7 = Join-Path $Root "docs\stack-c7-state.json"
  if (-not (Test-Path $approved) -and -not (Test-Path $advisory) -and -not (Test-Path $c7)) {
    return 0
  }

  $phase = if (Test-Path $approved) { "post-close" } else { "pre-approve" }
  $strictAudit = $Strict -or $RequireApproved -or `
    ($env:STACK_AUDIT_STRICT -eq "1") -or ($env:CHECK_ENV_CI -eq "1") -or ($env:CI -eq "true")

  Write-Host ""
  Write-Host "=== Stack audit (G4-MECH / Context7 evidence) ===" -ForegroundColor Cyan

  $pyCode = 'import sys; print(sys.version_info.major, sys.version_info.minor)'
  $runner = $null
  foreach ($tag in @("3.13", "3.12", "3.11", "3.10", "3.9")) {
    try {
      $null = & py "-$tag" -c $pyCode 2>$null
      if ($LASTEXITCODE -eq 0) { $runner = @("py", "-$tag"); break }
    } catch { }
  }
  if (-not $runner) {
    foreach ($bin in @("python3", "python")) {
      if (Get-Command $bin -ErrorAction SilentlyContinue) { $runner = @($bin); break }
    }
  }
  if (-not $runner) {
    Write-Host "WARNING: Python required for stack_audit_validate.py" -ForegroundColor Yellow
    return 0
  }

  $auditArgs = @($audit, "--repo", $Root, "--phase", $phase)
  if ($strictAudit) { $auditArgs += "--strict" }
  & $runner[0] $runner[1..($runner.Length - 1)] @auditArgs
  $a = $LASTEXITCODE
  if ($a -ne 0) {
    Write-Host "ERROR: stack audit failed (resolved without library_id?) - see gap-remediation-p4a.md" -ForegroundColor Red
  } else {
    Write-Host "OK: stack audit passed (phase=$phase)" -ForegroundColor Green
  }
  return $a
}

function Invoke-ManifestGuard {
  if ($env:STACK_MANIFEST_GUARD -ne "1") { return 0 }
  $guard = Join-Path $Root "scripts\lib\manifest_guard.py"
  if (-not (Test-Path $guard)) { return 0 }
  $pyCode = 'import sys; print(sys.version_info.major, sys.version_info.minor)'
  $runner = $null
  foreach ($tag in @("3.13", "3.12", "3.11", "3.10", "3.9")) {
    try {
      $null = & py "-$tag" -c $pyCode 2>$null
      if ($LASTEXITCODE -eq 0) { $runner = @("py", "-$tag"); break }
    } catch { }
  }
  if (-not $runner) { return 0 }
  & $runner[0] $runner[1..($runner.Length - 1)] $guard --repo $Root
  return $LASTEXITCODE
}

function Invoke-StackGate {
  $gate = Join-Path $Root "scripts\stack_gate.py"
  if (-not (Test-Path $gate)) { return 0 }
  $approved = Join-Path $Root "docs\approved-pins.json"
  if (-not (Test-Path $approved)) { return 0 }
  if ($env:STACK_POST_CLOSE_VERIFY -eq "0") { return 0 }

  Write-Host ""
  Write-Host "=== Stack gate (close report + snapshot) ===" -ForegroundColor Cyan
  $pyCode = 'import sys; print(sys.version_info.major, sys.version_info.minor)'
  $runner = $null
  foreach ($tag in @("3.13", "3.12", "3.11", "3.10", "3.9")) {
    try {
      $null = & py "-$tag" -c $pyCode 2>$null
      if ($LASTEXITCODE -eq 0) { $runner = @("py", "-$tag"); break }
    } catch { }
  }
  if (-not $runner) { return 0 }
  & $runner[0] $runner[1..($runner.Length - 1)] $gate --repo $Root
  $g = $LASTEXITCODE
  if ($g -ne 0) {
    Write-Host "ERROR: stack_gate failed - run stack_close.py after stack approved" -ForegroundColor Red
  }
  return $g
}

$guardCode = Invoke-ManifestGuard
if ($guardCode -ne 0) { exit $guardCode }

$gateCode = Invoke-StackGate
if ($gateCode -ne 0) { exit $gateCode }

$code = Invoke-StackCheck -PyArgs $argsList
if ($code -ne 0) { exit $code }

$auditCode = Invoke-StackAudit
if ($auditCode -ne 0) { exit $auditCode }

$contractCode = Invoke-StackContract
exit $contractCode
