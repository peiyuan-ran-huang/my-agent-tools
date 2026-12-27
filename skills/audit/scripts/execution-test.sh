#!/usr/bin/env bash
# Audit skill — execution-level tests for script-layer dynamic behaviour
# All tests use temporary directories; never modifies real configuration.
#
# Rule ID registry:
#   E050-E055  validate-report.sh
#   E060-E071  parse-audit-args.py
#
# Exit codes:
#   0 = all tests pass
#   1 = one or more tests fail
#   2 = test harness execution error

set -euo pipefail

on_error() {
  local line="$1"
  echo "ERROR: execution-test.sh failed at line $line" >&2
  exit 2
}
trap 'on_error $LINENO' ERR

die() {
  echo "ERROR: $*" >&2
  exit 2
}

# Restrict temp file permissions
umask 077

# ── Dependency checks ─────────────────────────────────────────────
for cmd in bash grep mktemp mkdir rm cat; do
  command -v "$cmd" >/dev/null 2>&1 || die "required command not found: $cmd"
done

# Resolve jq (optional: part of T5 needs it)
JQ_BIN=""
if command -v jq >/dev/null 2>&1; then
  JQ_BIN="$(command -v jq)"
elif command -v jq.exe >/dev/null 2>&1; then
  JQ_BIN="$(command -v jq.exe)"
fi

# Resolve python (optional — T5 requires it)
PYTHON_BIN=""
# A candidate must run: on Windows python3 can be the Microsoft Store stub, which is on PATH and exits 49.
if python3 -c "" >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python3)"
elif python -c "" >/dev/null 2>&1; then
  PYTHON_BIN="$(command -v python)"
fi

# ── Script paths ──────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
VALIDATE_REPORT="$SCRIPT_DIR/validate-report.sh"
PARSE_ARGS="$SCRIPT_DIR/parse-audit-args.py"
PACKAGE_ROOT="$(cd "$SCRIPT_DIR/.." && pwd -P)"
GOLDEN_DIR="$PACKAGE_ROOT/goldens"

for script in "$VALIDATE_REPORT" "$PARSE_ARGS"; do
  [[ -f "$script" ]] || die "script not found: $script"
done

# ── Temp directory with cleanup ───────────────────────────────────
TEST_TMP="$(mktemp -d "${TMPDIR:-/tmp}/audit-exec-test.XXXXXX")"
trap 'rm -rf "$TEST_TMP" 2>/dev/null || true' EXIT

# ── Counters and framework ────────────────────────────────────────
TOTAL_CHECKS=0
PASS_COUNT=0
FAIL_COUNT=0
WARN_COUNT=0
declare -a FINDINGS=()

record_pass() {
  TOTAL_CHECKS=$((TOTAL_CHECKS + 1))
  PASS_COUNT=$((PASS_COUNT + 1))
}

record_finding() {
  local severity="$1"
  local rule="$2"
  local file="$3"
  local message="$4"
  TOTAL_CHECKS=$((TOTAL_CHECKS + 1))
  case "$severity" in
    FAIL) FAIL_COUNT=$((FAIL_COUNT + 1)) ;;
    WARN) WARN_COUNT=$((WARN_COUNT + 1)) ;;
    *) die "unsupported severity: $severity" ;;
  esac
  FINDINGS+=("$severity $rule $file $message")
}

# ── Helpers ───────────────────────────────────────────────────────

# Run any command, capturing stdout/stderr/exit-code without triggering ERR trap.
# (Functions don't inherit ERR trap unless -E is set, so this is safe.)
# Results in: RUN_STDOUT, RUN_STDERR, RUN_RC
run_capturing() {
  local _out _err
  _out="$(mktemp "$TEST_TMP/stdout.XXXXXX")"
  _err="$(mktemp "$TEST_TMP/stderr.XXXXXX")"

  set +e
  "$@" >"$_out" 2>"$_err"
  RUN_RC=$?
  set -e

  RUN_STDOUT="$(cat "$_out" 2>/dev/null || true)"
  RUN_STDERR="$(cat "$_err" 2>/dev/null || true)"
  rm -f "$_out" "$_err"
}

# ═══════════════════════════════════════════════════════════════════
# T4: validate-report.sh execution paths
# ═══════════════════════════════════════════════════════════════════

echo "── T4: validate-report.sh ──"

# E050: All golden .md files must pass validation
if [[ -d "$GOLDEN_DIR" ]]; then
  for golden in "$GOLDEN_DIR"/*.md; do
    [[ -f "$golden" ]] || continue
    run_capturing bash "$VALIDATE_REPORT" "$golden"
    bn="$(basename "$golden")"
    if [[ $RUN_RC -eq 0 ]]; then record_pass
    else record_finding FAIL E050 validate-report.sh "golden $bn should pass but exited $RUN_RC"; fi
  done
else
  record_finding FAIL E050 validate-report.sh "goldens directory not found"
fi

# E051: Broken report (no recognised header) → exit 1
cat > "$TEST_TMP/broken.md" <<'EOF'
Some random text without a proper report header.

**Audit Target**: test.md
EOF
run_capturing bash "$VALIDATE_REPORT" "$TEST_TMP/broken.md"
if [[ $RUN_RC -eq 1 ]]; then record_pass
else record_finding FAIL E051 validate-report.sh "broken report: expected exit 1, got $RUN_RC"; fi

# E052: No argument → exit 2
run_capturing bash "$VALIDATE_REPORT"
if [[ $RUN_RC -eq 2 ]]; then record_pass
else record_finding FAIL E052 validate-report.sh "no-argument: expected exit 2, got $RUN_RC"; fi

# E053: Non-existent file → exit 2
run_capturing bash "$VALIDATE_REPORT" "$TEST_TMP/does-not-exist.md"
if [[ $RUN_RC -eq 2 ]]; then record_pass
else record_finding FAIL E053 validate-report.sh "missing-file: expected exit 2, got $RUN_RC"; fi

# E054: Partial report with forbidden normal sections → exit 1
cat > "$TEST_TMP/mixed-partial.md" <<'EOF'
# AUDIT Partial Report

**Audit Target**: manuscript.md
**Target Type**: Paper
**Completion Status**: Partial report due to degradation
**Completed Big Rounds**: R1
**Incomplete Big Rounds**: R2
**Retained Temp Files**: audit_R2_temp.md
**Interruption Note**: Test.

## Issue List

This section is forbidden in partial reports.
EOF
run_capturing bash "$VALIDATE_REPORT" "$TEST_TMP/mixed-partial.md"
if [[ $RUN_RC -eq 1 ]]; then record_pass
else record_finding FAIL E054 validate-report.sh "mixed-partial: expected exit 1, got $RUN_RC"; fi

# E055: All-zero report missing required fixed line → exit 1
cat > "$TEST_TMP/allzero-bad.md" <<'EOF'
# AUDIT Report

**Audit Target**: clean.md
**Target Type**: Paper
**Domain**: Epidemiology
**Audit Date**: 2026-03-21
**Audit Architecture**: Parallel
**Big Rounds Executed**: R1
**Total Issues**: 0 (Critical 0 / Major 0 / Minor 0)
**Cross-Round Independent Discoveries**: 0
**Tool Degradation**: None

## Summary Statistics

| Big Round | Theme | Critical | Major | Minor | D/V Rounds | Tool Calls |
|-----------|-------|----------|-------|-------|------------|------------|
| R1 | Test | 0 | 0 | 0 | 1D | 1 |

## Overall Assessment

Clean.
EOF
run_capturing bash "$VALIDATE_REPORT" "$TEST_TMP/allzero-bad.md"
if [[ $RUN_RC -eq 1 ]]; then record_pass
else record_finding FAIL E055 validate-report.sh "all-zero missing fixed line: expected exit 1, got $RUN_RC"; fi

# ═══════════════════════════════════════════════════════════════════
# T5: parse-audit-args.py execution paths
# ═══════════════════════════════════════════════════════════════════

echo "── T5: parse-audit-args.py ──"

if [[ -z "$PYTHON_BIN" ]]; then
  echo "SKIP: T5 (python not available)"
else
  # E060-E061: Simple single argument
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" "manuscript.md"

  if echo "$RUN_STDOUT" | grep -Fq '"ok": true'; then record_pass
  else record_finding FAIL E060 parse-audit-args.py "simple arg: expected ok=true"; fi

  if echo "$RUN_STDOUT" | grep -Fq '"manuscript.md"'; then record_pass
  else record_finding FAIL E061 parse-audit-args.py "simple arg: expected 'manuscript.md' in args"; fi

  # E062-E063: Quoted argument with spaces + second arg
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" '"my file.md" --verbose'

  if [[ -n "$JQ_BIN" ]]; then
    if echo "$RUN_STDOUT" | "$JQ_BIN" -e '.args[0] == "my file.md"' >/dev/null 2>&1; then record_pass
    else record_finding FAIL E062 parse-audit-args.py "quoted arg: 'my file.md' not parsed as first arg"; fi

    if echo "$RUN_STDOUT" | "$JQ_BIN" -e '.args[1] == "--verbose"' >/dev/null 2>&1; then record_pass
    else record_finding FAIL E063 parse-audit-args.py "quoted arg: '--verbose' not parsed as second arg"; fi
  else
    echo "SKIP: E062-E063 (jq needed for JSON arg inspection)"
  fi

  # E064: Empty stdin → exit 2 (use a subshell to pipe empty input)
  run_capturing bash -c "printf '' | '$PYTHON_BIN' '$PARSE_ARGS'"
  if [[ "$RUN_RC" -eq 2 ]]; then record_pass
  else record_finding FAIL E064 parse-audit-args.py "empty stdin: expected exit 2, got $RUN_RC"; fi

  # E065: Too many positional arguments → exit 2
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" "arg1" "arg2"
  if [[ "$RUN_RC" -eq 2 ]]; then record_pass
  else record_finding FAIL E065 parse-audit-args.py "too-many-args: expected exit 2, got $RUN_RC"; fi

  # E066-E067: Unclosed quote → exit 1 + ok=false
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" '"unclosed'
  if [[ "$RUN_RC" -eq 1 ]]; then record_pass
  else record_finding FAIL E066 parse-audit-args.py "unclosed-quote: expected exit 1, got $RUN_RC"; fi

  if echo "$RUN_STDOUT" | grep -Fq '"ok": false'; then record_pass
  else record_finding FAIL E067 parse-audit-args.py "unclosed-quote: expected ok=false in output"; fi

  # E068-E069: BOM prefix handling
  bom_input=$'\xEF\xBB\xBFmanuscript.md'
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" "$bom_input"

  if echo "$RUN_STDOUT" | grep -Fq '"ok": true'; then record_pass
  else record_finding FAIL E068 parse-audit-args.py "BOM prefix: expected ok=true after stripping"; fi

  if echo "$RUN_STDOUT" | grep -Fq '"manuscript.md"'; then record_pass
  else record_finding FAIL E069 parse-audit-args.py "BOM prefix: 'manuscript.md' should appear without BOM"; fi

  # E070: Stdin pipe mode with multiple tokens
  run_capturing bash -c "printf 'file.md --loop\n' | '$PYTHON_BIN' '$PARSE_ARGS'"

  if [[ -n "$JQ_BIN" ]]; then
    if echo "$RUN_STDOUT" | "$JQ_BIN" -e '.args | length == 2' >/dev/null 2>&1; then record_pass
    else record_finding FAIL E070 parse-audit-args.py "stdin-pipe: expected 2 args from piped input"; fi
  else
    if echo "$RUN_STDOUT" | grep -Fq '"ok": true'; then record_pass
    else record_finding FAIL E070 parse-audit-args.py "stdin-pipe: expected ok=true"; fi
  fi

  # E071: an unquoted Windows path keeps its backslashes; quoted and escaped parts stay as they were
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" 'code C:\Users\x\new.R "C:\a b\c.md" my\ file.md'
  if echo "$RUN_STDOUT" | grep -Fq '"args": ["code", "C:\\Users\\x\\new.R", "C:\\a b\\c.md", "my file.md"]'; then record_pass
  else record_finding FAIL E071 parse-audit-args.py "unquoted Windows path: backslashes lost"; fi
  run_capturing "$PYTHON_BIN" "$PARSE_ARGS" 'code C:\tmp\ --loop my\ file.md "C:\a\ --x"'
  if echo "$RUN_STDOUT" | grep -Fq '"args": ["code", "C:\\tmp\\", "--loop", "my file.md", "C:\\a\\ --x"]'; then record_pass
  else record_finding FAIL E071 parse-audit-args.py "folder name that ends in a backslash: the flag after it is lost"; fi
fi

# ═══════════════════════════════════════════════════════════════════
# Summary
# ═══════════════════════════════════════════════════════════════════

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "Execution Test Summary"
echo "═══════════════════════════════════════════════════════════"
echo "- Package Path: $PACKAGE_ROOT"
echo "- Timestamp: $(date -u '+%Y-%m-%dT%H:%M:%SZ' 2>/dev/null || date '+%Y-%m-%dT%H:%M:%S')"
echo "- Total: $TOTAL_CHECKS | Pass: $PASS_COUNT | Fail: $FAIL_COUNT | Warn: $WARN_COUNT"
echo ""

if [[ ${#FINDINGS[@]} -gt 0 ]]; then
  echo "Findings"
  for f in "${FINDINGS[@]}"; do
    echo "- $f"
  done
  echo ""
fi

if [[ $FAIL_COUNT -gt 0 ]]; then
  exit 1
fi

exit 0
