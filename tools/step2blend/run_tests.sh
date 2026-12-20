#!/usr/bin/env bash
# Unit tests (any python3) + end-to-end on the synthetic fixture (needs Blender + Stage-A python with OCP).
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python3}"
"$PY" -m unittest discover -s "$HERE/tests" -p 'test_*.py' -v 2>&1 | tail -25
rc=${PIPESTATUS[0]}
if [ -n "${STEP2BLEND_BLENDER:-}" ] || [ -x "$HOME/opt/blender/blender" ] || [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then
  echo "--- e2e"
  STEP2BLEND_E2E=1 "$PY" -m unittest "$HERE/tests/test_e2e_fixture.py" -v 2>&1 | tail -15
  rc2=${PIPESTATUS[0]}; [ $rc -eq 0 ] && rc=$rc2
fi
exit $rc
