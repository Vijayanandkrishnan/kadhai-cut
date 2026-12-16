#!/bin/zsh
# Send files into a project's assets/:  scripts/upload.sh <project> <file>...
set -e; HERE=${0:A:h}; P=$1; shift
get() { python3 -c "import json,sys;d=json.load(sys.stdin);print(d$1)"; }
for f in "$@"; do
  b=${f:t}; case "$b" in *.png) ct=image/png;; *.jpg|*.jpeg) ct=image/jpeg;; *.mp4) ct=video/mp4;; *) ct=application/octet-stream;; esac
  r=$(node $HERE/cs.mjs contentskills_create_upload_url "{\"name\":\"$P\",\"path\":\"assets/$b\",\"contentType\":\"$ct\"}")
  url=$(print -r -- "$r" | get "['upload']['url']"); id=$(print -r -- "$r" | get "['fileId']")
  curl -sf -o /dev/null -X PUT -H "content-type: $ct" --data-binary @"$f" "$url"
  node $HERE/cs.mjs contentskills_complete_upload "{\"name\":\"$P\",\"fileId\":\"$id\"}" > /dev/null; echo "$b uploaded"
done
