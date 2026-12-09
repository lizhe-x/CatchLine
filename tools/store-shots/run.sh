#!/bin/zsh
# App Store screenshots: the same scenes as the website's, on an iPhone 18 Pro
# Max (1320 x 2868, the 6.9-inch size App Store Connect scales down for the
# smaller iPhones).
#
#   tools/store-shots/run.sh [--no-build] [zh-Hans en]
#
# PNGs go to /Volumes/zheli/devtools/store-shots/<lang>/. Look at them, then
# tools/store-shots/frame.py adds the headlines (captions.json) and writes the
# files to upload to /Volumes/zheli/devtools/store-shots/final/<lang>/.
set -eu
export SHOTS_NAME="CatchLine Store Shots" SHOTS_DEVICE=iPhone-18-Pro-Max
export SHOTS_OUT=/Volumes/zheli/devtools/store-shots
ARGS=()
[[ ${1:-} == --no-build ]] && { ARGS+=($1); shift; }
LANGS=($@); (( ${#LANGS} )) || LANGS=(zh-Hans en)
exec ${0:A:h:h}/website-shots/run.sh $ARGS $LANGS
