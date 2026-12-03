#!/bin/sh
set -eu
OUT=${ARTIFACT_DIR:-artifacts}
mkdir -p "$OUT"
# Resolve the artifact path against the caller's directory, then run from the
# repository root so pytest.ini, tests/ and allurerc.mjs are always found.
OUT=$(cd "$OUT" && pwd)
cd "$(dirname "$0")"
# Prevent a new execution from inheriting stale successes or Allure history.
for name in junit.xml pytest-metadata.json workflow-summary.json allure-results allure-report \
            screenshots characters_introduction.txt application.log test-console.log quality-gate.log; do
  if [ -e "$OUT/$name" ]; then
    echo "Use a fresh ARTIFACT_DIR: $OUT/$name already exists" >&2
    exit 2
  fi
done
export ARTIFACT_DIR="$OUT" RMS_RUN_METADATA="$OUT/pytest-metadata.json"
mode=full
minimum=86
if [ "${OFFLINE:-false}" = true ]; then mode=offline; minimum=82; fi
minimum=${MIN_TESTS:-$minimum}
maximum=${MAX_FAILURES:-0}
for value in "$minimum" "$maximum"; do
  case $value in
    ''|*[!0-9]*) echo "MIN_TESTS and MAX_FAILURES must be non-negative integers" >&2; exit 2 ;;
  esac
done
app=0
if [ "$mode" = full ]; then
  python -m rms.main > "$OUT/application.log" 2>&1 || app=$?
fi
report=DISABLED
if [ "${ALLURE_ENABLED:-true}" = true ]; then
  set -- --alluredir="$OUT/allure-results" --clean-alluredir
  report=FAILED
else
  set --
fi
if [ "$mode" = offline ]; then set -- "$@" -m 'not live and not ui'; fi
rc=0
python -m pytest "$@" --junitxml="$OUT/junit.xml" --log-file="$OUT/pytest.log" > "$OUT/test-console.log" 2>&1 || rc=$?
cat "$OUT/test-console.log"
gate=0
python -m rms.gate "$OUT/junit.xml" --pytest-exit "$rc" --max-failures "$maximum" --min-tests "$minimum" > "$OUT/quality-gate.log" 2>&1 || gate=$?
cat "$OUT/quality-gate.log"
echo "Mode=$mode app_exit=$app pytest_exit=$rc gate_exit=$gate"
if [ "$report" = FAILED ]; then
  if [ -d "$OUT/allure-results" ] && find "$OUT/allure-results" -name '*-result.json' -size +0c | grep -q .; then
    printf 'ValidationScope=%s\nRevision=%s\nRunID=%s\n' "$mode" "${SOURCE_REVISION:-unknown}" "${PIPELINE_RUN_ID:-local}" > "$OUT/allure-results/environment.properties"
    if command -v allure >/dev/null 2>&1 && allure --version > "$OUT/allure-version.log" 2>&1 && grep -Eq '^3\.' "$OUT/allure-version.log" && allure generate "$OUT/allure-results" --config allurerc.mjs --output "$OUT/allure-report" > "$OUT/allure-generation.log" 2>&1 && find "$OUT/allure-report" -name '*.html' -size +0c | grep -q .; then
      report=GENERATED
    else
      echo 'Allure 3 generation failed or CLI unavailable; inspect logs and raw results.' >&2
    fi
  else
    echo 'No Allure results directory; inspect test-console.log.' >&2
  fi
fi
# Preserve failure evidence even when application, pytest, gate or reporting fails.
set --
if [ "$mode" = full ]; then set -- --app-exit "$app"; fi
summary=0
python -m rms.summary "$OUT" --mode "$mode" "$@" --pytest-exit "$rc" --gate-exit "$gate" --report-status "$report" --min-tests "$minimum" --max-failures "$maximum" --revision "${SOURCE_REVISION:-unknown}" --run-id "${PIPELINE_RUN_ID:-local}" || summary=$?
[ "$summary" -eq 0 ] && [ "$gate" -eq 0 ] && [ "$app" -eq 0 ] && [ "$report" != FAILED ]
