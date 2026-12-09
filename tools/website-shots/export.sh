#!/bin/zsh
# After looking at run.sh's PNGs: writes website/static/shots/<shot>-<lang>.jpg
# (598 x 1300, used as {{shot:<shot>-<lang>}} on the pages). Needs ffmpeg.
set -eu
OUT=/Volumes/zheli/devtools/website-shots
DEST=${0:A:h:h:h}/website/static/shots
for pair in zh-Hans:zh es:es en:en; do
  for shot in captions face-to-face full-screen settings; do
    ffmpeg -v error -y -i $OUT/${pair%%:*}/$shot.png -vf "scale=598:1300:flags=lanczos" \
      -map_metadata -1 -q:v 3 $DEST/$shot-${pair##*:}.jpg
  done
done
ls -l $DEST
