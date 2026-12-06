#!/bin/zsh
# 把一条真机录屏抽成每秒 30 张 JPG，放进实录目录的 screen/（kit/phone.js 按会话的钟换图）。
# 用法：zsh assets/video/tools/frames.sh 录屏.mov assets/video/takes/M-zh-03 [从第几秒] [到第几秒]
# 只抽、不剪中间、不变速。录屏第 0 帧（也就是「从第几秒」那一刻）在会话的钟里是第几毫秒，
# 写进 manifest.json 的 screen.offset_ms（manifest.py --screen-dir screen --screen-offset-ms …），见 manifest-format.md 第 3 节。
set -e
src=$1; take=$2; ss=${3:-0}; to=$4
[[ -f $src && -n $take ]] || { echo '用法：zsh frames.sh 录屏.mov 实录目录 [从第几秒] [到第几秒]'; exit 1 }
mkdir -p $take/screen
rm -f $take/screen/f*.jpg(N)
ffmpeg -v error -y -ss $ss ${to:+-to} ${to} -i $src -vf "fps=30,scale=1179:-2" -q:v 3 -start_number 0 $take/screen/f%05d.jpg
echo "$take/screen：$(ls $take/screen | wc -l | tr -d ' ') 张"
