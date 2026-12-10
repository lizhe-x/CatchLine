#!/bin/zsh
# 只渲干净的三维镜头（不叠字、不配音），放成 film.py --shots-root 要的样子：
#   zsh assets/video/3d/tools/shots.sh 输出根 [清晰度 1920x1080] [采样 24] [贴图放大倍数 1.5 = 相对 720p 那套]
# 中文主版：<根>/m_open m_talk m_turn r_talk r_say r_back；所有语言共用的长镜头 <根>/b/r_open r_reply；英文、西语版手机看得清的 <根>/en|es/m_talk r_talk r_back。
# 已经渲好的不重渲（先写到 .part 再改名，断了重跑就接着来）。镜头、实录、参数和 preview.sh（CLEAN=1）、b.sh 一样，只是大。
# 竖版：SHOT_ENV="ASPECT=9x16" 之类的环境变量照样传进镜头文件。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..
R=$1; res=${2:-1920x1080}; spp=${3:-24}; K=${4:-1.5}; fps=30; RMAX=6.3; RCUT=${RCUT:-4.5}
PH=$(( 1.5 * K )); CALL=$K; BUST=$(( .67 * K ))
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|VIDEO|让路)|rror|Traceback|line [0-9]" || true }
mkdir -p $R/b $R/en $R/es
# group 目录 贴图目录 语音 实录 界面 场景 镜头[:起点[:终点]]…
group() {
  local dir=$1 tex=$2; export VOICE=$3 TAKE=$4 TEX=$PWD/$2; local ui=$5 scene=$6; shift 6
  local todo=() need=() x s a n; for x in $@; do s=${x%%:*}; [[ -f $dir/$s.mp4 ]] || todo+=($x); done
  (( $#todo )) || { echo "$dir 都在"; return 0 }
  for x in $todo; do a=(${(s.:.)x}); n=$(bl $a[1] --fps $fps --t0 ${a[2]:-0} ${a[3]:+--t1} ${a[3]:-} --need-frames | grep ^NEED | cut -d' ' -f2); need+=(${(s:,:)n}); done
  need=(${need/#-*/0.000}); need=(${(u)need}); local times=${(j:,:)need}
  rm -rf $tex; mkdir -p $tex
  if [[ $scene == meeting ]]; then
    BUST_SCALE=$BUST bl call_bust --spp 8 --still $tex/bust --at $times
    node 3d/tools/screens.mjs "scenes/screen-call.html?take=$TAKE&name=Priya&img=../$tex/bust/{ms}.png" $tex/call 1008 624 $CALL $times | tail -1
  fi
  node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE&fs=1.2&ui=$ui&clean=1" $tex/phone 393 852 $PH $times | tail -1
  for x in $todo; do a=(${(s.:.)x}); echo "== $dir/$a[1] $(date +%H:%M:%S)"
    bl $a[1] --res $res --spp $spp --fps $fps --t0 ${a[2]:-0} ${a[3]:+--t1} ${a[3]:-} --crf 14 --out $dir/$a[1].part.mp4; mv $dir/$a[1].part.mp4 $dir/$a[1].mp4; done
}
group $R $R/tex voice/M.wav takes/sample-v5-m-zh zh-Hans meeting m_open:2.4 m_talk m_turn
group $R $R/tex-r voice/F-zh.wav takes/sample-v5-f-zh zh-Hans restaurant r_talk r_say r_back
( export CUT=b REPLY_B=$RMAX; group $R/b $R/b/tex voice/F-zh-b.wav takes/sample-v5-f-zh-b zh-Hans restaurant r_open:-0.6 r_reply:0:$RCUT )
group $R/en $R/en/tex voice/M.wav takes/sample-v5-m-es en meeting m_talk
group $R/en $R/en/tex-r voice/F-es.wav takes/sample-v5-f-es en restaurant r_talk r_back
group $R/es $R/es/tex voice/M.wav takes/sample-v5-m-es es meeting m_talk
group $R/es $R/es/tex-r voice/F-es.wav takes/sample-v5-f-es es restaurant r_talk r_back
echo "都渲好了 $(date +%H:%M:%S)"
