#!/bin/zsh
# 出看样子用的静帧，每张的时刻写在镜头文件的 STILLS 里（第四版：看屏幕、看手机、拉回、看脸…）。
#   zsh assets/video/3d/tools/stills.sh [清晰度 960x540] [采样 16] [输出目录 out/3d/stills] [镜头 m_open m_talk m_turn | r_open r_talk r_reply]
# 顺序：问每个镜头要哪几刻的屏幕 → 渲同事半身（call_bust）→ 套件网页截会议窗口和手机屏幕 → 渲镜头。
# Blender 不在 /Applications：用 BLENDER=路径 指定（默认是负责人这台 Mac 的外接盘）。实录用 TAKE=takes/<编号>（默认占位），语音 VOICE=voice/M.wav。
# 手机字号 FS=1.2（录制日点两下 A+，第四版第 7 节）。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
res=${1:-960x540}; spp=${2:-16}; out=${3:-out/3d/stills}; shift $(( $# < 3 ? $# : 3 )); shots=($@); (( $#shots )) || shots=(m_open m_talk m_turn)
# 餐厅的镜头（r_ 开头）用餐厅的语音和实录，只有手机屏幕；一次只出一个场景的镜头
if [[ ${shots[1]} == r_* ]]; then scene=restaurant; export VOICE=${VOICE:-voice/R.wav} TAKE=${TAKE:-takes/sample-v4-r-en-zh} TEX=${TEX:-$PWD/out/3d/tex-r}
else scene=meeting; export VOICE=${VOICE:-voice/M.wav} TAKE=${TAKE:-takes/sample-v4-en-zh} TEX=${TEX:-$PWD/out/3d/tex}; fi
FS=${FS:-1.2}
if [[ ! -f $TAKE/manifest.json ]]; then
  if [[ $scene == meeting ]]; then python3 -I tools/sample_take.py --script v3 --voice $VOICE --lines M1,M2,M3,L1 --lead-ms 4200 --out $TAKE
  else python3 -I tools/sample_take.py --script v3 --voice $VOICE --lines R1,R2,L2 --lead-ms 3200 --terms '' --out $TAKE; fi
fi
python3 -I 3d/tools/timeline.py --scene $scene --take $TAKE --voice $VOICE --if-missing
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|BUILT|STILL|让路)|rror|Traceback|line [0-9]" }
echo "负载 $(sysctl -n vm.loadavg)"
need=(); for s in $shots; do n=$(bl $s --need | grep ^NEED | cut -d' ' -f2); need+=(${(s:,:)n}); done
times=${(j:,:)${(u)need}}; echo "屏幕要这几刻（会话的钟，秒）：$times"
rm -rf $TEX/bust $TEX/call $TEX/phone
rel=${TEX#$PWD/}
if [[ $scene == meeting ]]; then
  bl call_bust --spp $spp --still $TEX/bust --at $times
  node 3d/tools/screens.mjs "scenes/screen-call.html?take=$TAKE&name=Priya&img=../$rel/bust/{ms}.png" $rel/call 1008 624 1.5 $times
fi
node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE&fs=$FS" $rel/phone 393 852 3 $times
for s in $shots; do bl $s --res $res --spp $spp --still $out; done
echo "静帧在 $out"
