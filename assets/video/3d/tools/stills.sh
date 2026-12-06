#!/bin/zsh
# 出看样子用的静帧（剧本第三版第 7 节第 1 问：书桌肩后、书桌正面、餐厅全景、手机特写），每张的时刻写在镜头文件的 STILLS 里。
#   zsh assets/video/3d/tools/stills.sh [清晰度 960x540] [采样 16] [输出目录 out/3d/stills] [镜头 m_talk m_turn r_open]
# 顺序：问每个镜头要哪几刻的屏幕 → 渲同事半身（call_bust）→ 套件网页截会议窗口和手机屏幕 → 渲镜头。
# Blender 不在 /Applications：用 BLENDER=路径 指定（默认是负责人这台 Mac 的外接盘）。实录用 TAKE=takes/<编号>（默认占位）。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
export TAKE=${TAKE:-takes/sample-v3-en-zh} TEX=${TEX:-$PWD/out/3d/tex}
[[ -f $TAKE/manifest.json ]] || python3 -I tools/sample_take.py --script v3
res=${1:-960x540}; spp=${2:-16}; out=${3:-out/3d/stills}; shift $(( $# < 3 ? $# : 3 )); shots=($@); (( $#shots )) || shots=(m_talk m_turn r_open)
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|BUILT|STILL|让路)|rror|Traceback|line [0-9]" }
echo "负载 $(sysctl -n vm.loadavg)"
need=(); for s in $shots; do n=$(bl $s --need | grep ^NEED | cut -d' ' -f2); need+=(${(s:,:)n}); done
times=${(j:,:)${(u)need}}; echo "屏幕要这几刻（会话的钟，秒）：$times"
rm -rf $TEX/bust $TEX/call $TEX/phone
bl call_bust --spp $spp --still $TEX/bust --at $times
node 3d/tools/screens.mjs "scenes/screen-call.html?take=$TAKE&name=Priya&img=../out/3d/tex/bust/{ms}.png" out/3d/tex/call 1008 624 1.5 $times
node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE" out/3d/tex/phone 393 852 3 $times
for s in $shots; do bl $s --res $res --spp $spp --still $out; done
echo "静帧在 $out"
