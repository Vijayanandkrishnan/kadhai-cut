#!/bin/zsh
# Wait for a ContentSkills job: scripts/cs-wait.sh <jobId>
HERE=${0:A:h}
while true; do
  out=$(node $HERE/cs.mjs contentskills_get_job "{\"jobId\":\"$1\"}")
  st=$(print -r -- "$out" | python3 -c "import json,sys;print(json.load(sys.stdin).get('status'))" 2>/dev/null)
  case "$st" in succeeded|failed|cancelled|done|error) print -r -- "$out"; exit 0;; esac
  sleep 15
done
