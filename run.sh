#!/bin/sh
set -eu
OUT=${ARTIFACT_DIR:-artifacts}
mkdir -p "$OUT"
app=0
minimum=17
if [ "${OFFLINE:-false}" = true ]; then minimum=14; fi
if [ "${OFFLINE:-false}" != true ]; then
  python -m rms.main > "$OUT/application.log" 2>&1 || app=$?
fi
rc=0
if [ "${OFFLINE:-false}" = true ]; then
  python -m pytest -m 'not live' --junitxml="$OUT/junit.xml" --log-file="$OUT/pytest.log" > "$OUT/test-console.log" 2>&1 || rc=$?
else
  python -m pytest --junitxml="$OUT/junit.xml" --log-file="$OUT/pytest.log" > "$OUT/test-console.log" 2>&1 || rc=$?
fi
cat "$OUT/test-console.log"
python -m rms.gate "$OUT/junit.xml" --pytest-exit "$rc" --max-failures "${MAX_FAILURES:-0}" --min-tests "${MIN_TESTS:-$minimum}"
exit "$app"
