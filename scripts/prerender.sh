#!/bin/zsh
# Draw every section at full size into the cache, so the final make mostly joins them:  scripts/prerender.sh <project> <storyboard.json>
HERE=${0:A:h}
for s in $(python3 -c "import json,sys;print(' '.join(x['id'] for x in json.load(open(sys.argv[1]))['sections']))" "$2"); do
  t=$SECONDS; J=$(node $HERE/cs.mjs contentskills_start_job "{\"name\":\"$1\",\"kind\":\"preview\",\"section\":\"$s\",\"scale\":1}" | python3 -c "import json,sys;print(json.load(sys.stdin).get('jobId',''))" 2>/dev/null)
  [[ -z $J ]] && { echo "$s: could not start"; exit 1; }
  echo "$s $($HERE/cs-wait.sh $J | python3 -c "import json,sys;print(json.load(sys.stdin)['status'])") $((SECONDS-t)) s"
done; echo "total $SECONDS s"
