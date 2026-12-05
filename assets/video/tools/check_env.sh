#!/bin/zsh
# 看本机有没有做片子要的东西。只查不装：缺什么照提示，由负责人决定装不装。
ok() { print -P "%F{green}有%f  $1  $2" }
no() { print -P "%F{red}缺%f  $1  $2" }
if command -v ffmpeg >/dev/null; then ok ffmpeg "$(ffmpeg -version | head -1 | cut -d' ' -f3)"; else no ffmpeg '合成 MP4、抽录屏帧、混音都要（brew install ffmpeg）'; fi
if command -v ffprobe >/dev/null; then ok ffprobe ''; else no ffprobe '跟 ffmpeg 一起装'; fi
if command -v node >/dev/null; then ok node "$(node -v)（要 22 以上，自带 WebSocket）"; else no node '渲染脚本 render.mjs 要'; fi
chrome=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
if [[ -x $chrome ]]; then ok 'Chrome' "$("$chrome" --version 2>/dev/null)（无头模式逐帧截图，临时用户目录，不碰你自己的浏览器资料）"
else no 'Chrome' '或别的 Chromium 系浏览器，用 CHROME=路径 指定'; fi
if command -v python3 >/dev/null; then ok python3 "$(python3 -V 2>&1)"; else no python3 'manifest.py、envelope.py、align.py 要'; fi
python3 -c 'import numpy' 2>/dev/null && ok numpy '' || print '    numpy 没有也行：align.py、envelope.py 是纯 Python 写的，只是慢一点'
if command -v say >/dev/null; then ok say '只给占位样片念示范语音用'; else no say '只影响占位样片'; fi
