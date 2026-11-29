#!/bin/bash
# Smoke test: stub model + mock evaluator drive ple-harness/serve.py end to end.
# Usage: bash run_smoke.sh   (run from the ple-harness directory)
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
UV=/tmp/uvvenv/bin/uv
VENV=/tmp/smoke-venv
TASKDIR=/tmp/smoke-task

rm -rf "$TASKDIR"
mkdir -p "$TASKDIR/app/files/output"
printf 'Simply supported beam: span L = 6 m, uniform load w = 12 kN/m.\n' \
  > "$TASKDIR/app/input.txt"

if [ ! -x "$VENV/bin/python" ]; then
  $UV venv "$VENV" --python 3.12 -q
  $UV pip install --python "$VENV/bin/python" -q \
    openai==3.26.1 websockets==15.0.1
fi

cd "$HERE"
"$VENV/bin/python" smoke-test/stub_model.py > smoke-test/stub.log 2>&1 &
STUB_PID=$!
PORT=8767 MODEL_NAME=gemini-3.8-flash MODEL_API=google-cloud/gemini-3.8-flash \
  OPENAI_BASE_URL=http://127.0.0.1:8765/v1 OPENAI_API_KEY=stub-dummy-local-only \
  REASONING_EFFORT=medium \
  "$VENV/bin/python" serve.py > smoke-test/serve.log 2>&1 &
SERVE_PID=$!
sleep 3
"$VENV/bin/python" smoke-test/mock_eval.py 2>&1 | tee smoke-test/mock.log
RC=${PIPESTATUS[0]}
kill $SERVE_PID $STUB_PID 2>/dev/null
wait 2>/dev/null
echo "--- deliverable ---"
cat "$TASKDIR/app/files/output/memo.md" 2>/dev/null || echo "(no memo written)"
echo "--- serve.log (tail) ---"
tail -5 smoke-test/serve.log
echo "mock_eval exit: $RC"
