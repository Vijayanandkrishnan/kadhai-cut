#!/bin/zsh
# Turn 2 seconds of a clip into the sprite sheet overlays/broll-clip plays (6x4 frames at 12 fps):  scripts/clip_sheet.sh clip.mp4 <start s> out.jpg [w h]
ffmpeg -v error -y -ss $2 -t 2 -i "$1" -vf "fps=12,scale=${4:-540}:${5:-960}:force_original_aspect_ratio=increase,crop=${4:-540}:${5:-960},tile=6x4" -frames:v 1 -q:v 4 "$3"
