#!/bin/zsh
# Phones often film in HDR. Edited as normal video, skin turns grey-green. Run this on every take first.
#   scripts/fix_colour.sh take.mp4 take-sdr.mp4        convert an HLG take to normal colour (a normal take is copied)
#   scripts/fix_colour.sh --tag cut.mp4 final.mp4      label a finished video as normal colour, without re-encoding
set -e
(( $# >= 2 )) || { sed -n '2,4p' "$0"; exit 1; }
if [[ $1 == --tag ]]; then
  [[ $# == 3 && ${2:A} != ${3:A} ]] || { echo "Give an input and a different output."; exit 1; }
  ffmpeg -v error -y -i "$2" -map 0:v:0 -map '0:a?' -c copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 -movflags +faststart "$3"
  echo "Labelled as normal colour: $3"; exit 0
fi
[[ ${1:A} != ${2:A} ]] || { echo "Give a different output name."; exit 1; }
transfer=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of default=nw=1:nk=1 "$1" | head -1)
case "$transfer" in
  arib-std-b67)   # HLG: keep the brightness, bring the wide colours into the normal range
    ffmpeg -v error -y -i "$1" -map 0:v:0 -map '0:a?' -vf "zscale=pin=bt2020:tin=bt709:min=bt2020nc:rin=tv:t=linear,format=gbrpf32le,zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p" \
      -c:v libx264 -preset fast -crf 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a copy -movflags +faststart "$2"
    echo "Was HDR (HLG). Converted: $2. Look at the skin in a few frames before going on.";;
  smpte2084) echo "This take is HDR (PQ), which this script does not convert. Export it as SDR, or film with HDR off."; exit 2;;
  *) cp "$1" "$2"; echo "Not HDR (${transfer:-no label}). Copied unchanged: $2";;
esac
