#!/bin/zsh
# 开会这一段（第四版 A 版 A1～A3：m_open 后 2 秒 → m_talk → m_turn）的低清小样，有声音、有字，一条命令从头出到尾（照 CouchShip team/tools/preview.sh）：
#   zsh assets/video/3d/tools/preview.sh [清晰度 960x540] [采样 16] [每秒格数 30]
# 顺序：
#   1. 占位实录：录制日的真语音（voice/M.wav：M1～M3、Lin 的 L1）+ sample_take.py 编的识别和翻译，每句开口、说完照语音的 json；
#      3d/timeline.json 不在就按这条实录算 PULL（3d/tools/timeline.py）；
#   2. 问每个镜头每一格要会话钟上哪一刻的屏幕；
#   3. 那些时刻逐格渲同事半身（call_bust）→ 套件网页截会议窗口、手机屏幕（手机上「占位」小标还在；字号 FS=1.2，照录制日点两下 A+）；
#   4. 渲三个镜头（m_open 只渲 A 版用的后 2 秒）；
#   5. 接起来、叠 T 字 / 角标 K / L1 的气泡、配上语音、左上角压「小样 · 占位实录」（3d/tools/cut.py）。
# 真机实录有了以后：TAKE=takes/<编号> 重跑，画面、嘴、推拉镜头的时刻都跟着那条实录走（PULL 要先用 timeline.py 按主版重算一次）。
# Blender 不在默认位置：BLENDER=路径。输出：out/3d/draft/meeting-draft-2.mp4（镜头、贴图也在 out/3d/draft/）。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
export VOICE=${VOICE:-voice/M.wav}
export TAKE=${TAKE:-takes/sample-v4-en-zh}
OUT=${OUT:-out/3d/draft}; export TEX=$PWD/$OUT/tex; FS=${FS:-1.2}; TEXT=${TEXT:-zh}
NAME=${NAME:-meeting-draft-2}
res=${1:-960x540}; spp=${2:-16}; fps=${3:-30}
shots=(m_open m_talk m_turn)
typeset -A from; from=(m_open 2.0)                  # A 版：m_open 只用后 2.0 秒（a−2.0 起）
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|CUES|BUILT|STILL|FRAME|VIDEO|让路)|rror|Traceback|line [0-9]" | grep -v "^STILL" || true }
t0=$(date +%s); echo "负载 $(sysctl -n vm.loadavg)  $(date +%H:%M:%S)"

# 1. 占位实录（语音没改过就不重造）、PULL
if [[ ! -f $TAKE/manifest.json || $VOICE -nt $TAKE/manifest.json || tools/sample_take.py -nt $TAKE/manifest.json ]]; then
  [[ $TAKE == takes/sample-* ]] || { echo "$TAKE/manifest.json 不在：真机实录要先按 recording-day.md 做"; exit 1 }
  python3 -I tools/sample_take.py --script v3 --voice $VOICE --lines M1,M2,M3,L1 --lead-ms 4200 --out $TAKE | tail -1
fi
[[ -f 3d/timeline.json ]] || python3 -I 3d/tools/timeline.py --take $TAKE --voice $VOICE

# 2. 每一格要的屏幕时刻（会话的钟，秒）
need=(); start=
for s in $shots; do
  n=$(bl $s --fps $fps --t0 ${from[$s]:-0} --need-frames | grep ^NEED | cut -d' ' -f2); need+=(${(s:,:)n}); [[ -n $start ]] || start=${n%%,*}
done
uneed=(${(u)need}); times=${(j:,:)uneed}; echo "屏幕贴图 ${#uneed} 刻，从会话的 $start 秒起"

# 3. 同事半身 → 会议窗口 → 手机屏幕
rm -rf $TEX; mkdir -p $TEX
BUST_SCALE=.67 bl call_bust --spp 8 --still $TEX/bust --at $times
echo "半身图 $(ls $TEX/bust | wc -l | tr -d ' ') 张  $(date +%H:%M:%S)"
node 3d/tools/screens.mjs "scenes/screen-call.html?take=$TAKE&name=Priya&img=../$OUT/tex/bust/{ms}.png" $OUT/tex/call 1008 624 1 $times | tail -1
node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE&fs=$FS" $OUT/tex/phone 393 852 1.5 $times | tail -1
node 3d/tools/screens.mjs "3d/tools/label.html" $OUT/label 150 30 1 0 > /dev/null
echo "屏幕贴图截完  $(date +%H:%M:%S)"

# 4. 三个镜头；排字要的时刻（m_turn 顺带算出 Lin 的嘴在画面里的位置）
bl m_turn --res $res --cues | grep ^CUES | cut -d' ' -f2- > $OUT/cues.json
for s in $shots; do echo "== $s $(date +%H:%M:%S)"; bl $s --res $res --spp $spp --fps $fps --t0 ${from[$s]:-0} --crf 18 --out $OUT/$s.mp4; done

# 5. 接起来、叠字、配语音
python3 -I 3d/tools/cut.py --shots $OUT --order ${(j:,:)shots} --start $start --take $TAKE --voice $VOICE --cues $OUT/cues.json --text $TEXT --fps $fps \
  --label $OUT/label/000000.png --out $OUT/$NAME.mp4
echo "全部 $(( $(date +%s)-t0 )) 秒"
