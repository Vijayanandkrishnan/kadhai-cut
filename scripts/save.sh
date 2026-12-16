#!/bin/zsh
# Build a storyboard and save it as the project's next revision:  scripts/save.sh <project> <build_storyboard.py>
set -e; HERE=${0:A:h}; P=$1; B=$2; D=${B:A:h}
KC_PROJECT=$P python3 "$B"
REV=$(node $HERE/cs.mjs contentskills_get_project "{\"name\":\"$P\"}" | python3 -c "import json,sys;print(json.load(sys.stdin)['revision'])")
node $HERE/cs.mjs contentskills_save_storyboard "$(python3 - "$P" "$REV" "$D" <<'PY'
import json, sys
p, rev, d = sys.argv[1:]; load = lambda n: json.load(open(f'{d}/{n}'))
print(json.dumps({'name': p, 'storyboard': load('storyboard.json'), 'plan': load('plan.json'), 'expectedRevision': int(rev)}))
PY
)" | python3 -c "
import json,sys;d=json.load(sys.stdin);print('revision',d.get('revision'));p=d.get('problems') or []; print('\n'.join(p) or 'no problems'); sys.exit(bool(p))"
