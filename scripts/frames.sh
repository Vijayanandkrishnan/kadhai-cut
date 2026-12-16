#!/bin/zsh
# Draw a contact sheet of up to 12 moments and print the quality check:  scripts/frames.sh <project> 1.2,3.4,9 sheet.jpg
set -e; HERE=${0:A:h}
J=$(node $HERE/cs.mjs contentskills_start_job "{\"name\":\"$1\",\"kind\":\"frames\",\"mode\":\"moments\",\"seconds\":[$2]}" | python3 -c "import json,sys;print(json.load(sys.stdin)['jobId'])")
$HERE/cs-wait.sh $J | python3 -c "
import json,sys,urllib.request
d=json.load(sys.stdin); print(d['status'], d.get('error') or '')
for o in d.get('outputs') or []:
    if o['path'].endswith('frames/sheet.jpg'): open(sys.argv[1],'wb').write(urllib.request.urlopen(o['url']).read()); print('wrote', sys.argv[1])
    if o['path'].endswith('qa-preview.json'):
        q=json.load(urllib.request.urlopen(o['url'])); print('check:', q['status']); [print(' ', i['level'], i['msg'][:240]) for i in q['issues']]" "$3"
