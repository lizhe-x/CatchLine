#!/bin/zsh
# 第四版 A 版的低清小样，有声音、有字，一条命令从头出到尾（照 CouchShip team/tools/preview.sh）：
#   zsh assets/video/3d/tools/preview.sh [meeting|restaurant|a] [zh|es|en] [清晰度 960x540] [采样 16] [每秒格数 30]
#   meeting（默认）：开会 A1～A3（m_open 后 2 秒 → m_talk → m_turn），出 out/3d/draft/meeting-draft-4-<语言>.mp4
#   restaurant：餐厅 A4～A6（r_open 后 2 秒 → r_talk → r_reply），出 out/3d/draft/restaurant-draft-3-<语言>.mp4
#   a：两段都出，再接片尾 A7（scenes/end.html 截 3 秒），出整条 A 版 out/3d/draft/a-draft-3-<语言>.mp4
#   语言（剧本第四版第 6 节，和网站一样三种；默认 zh）：
#     zh：中文界面、英→简体中文的手机，中文的字和片尾（实录 takes/sample-v4-en-zh、takes/sample-v4-r-en-zh）；
#     es：英文界面、英→西班牙语的手机，西语的字和片尾（西语是草稿）；
#     en：三维画面和 es 是同一份，只换英语的字和片尾。es、en 用同一对英→西实录（takes/sample-v4-en-es、takes/sample-v4-r-en-es）。
#     人、场景、机位、3d/timeline.json、英语语音、名字、Lin 的气泡，所有语言一样。
#     只有手机看得清的 m_talk、r_talk 每条实录渲一份：英→中在 out/3d/draft/，英→西在 out/3d/draft/en-es/（es、en 共用）。
#     m_open、m_turn、r_open、r_reply 所有语言共用 out/3d/draft/ 里主版渲好的（es、en 不重渲它们，不在才渲）。
#     会议窗口（同事半身、会议画面）不分语言：es、en 直接用主版截好的贴图（out/3d/draft/tex/bust、call），缺几刻才自己截。
#   ONLY="m_talk r_talk"：只重渲这几个镜头，别的镜头用已经渲好的（不在就照样渲）；
#   ONLY=-：一个都不重渲（贴图也不截），只重新叠字、配声音、接片子。
# 每一段的顺序：
#   1. 占位实录：录制日的真语音（voice/M.wav 或 voice/R.wav）+ sample_take.py 编的识别和翻译，每句开口、说完照语音的 json；
#      3d/timeline.json 里还没有这一段的 PULL 就按这条实录算（3d/tools/timeline.py --if-missing）；
#   2. 问每个镜头每一格要会话钟上哪一刻的屏幕；
#   3. 那些时刻截屏幕贴图：开会是同事半身（call_bust）→ 会议窗口 → 手机屏幕；餐厅只有手机屏幕
#      （手机上「占位」/「Placeholder」小标还在；字号 FS=1.2，照录制日点两下 A+）；
#   4. 渲镜头（全景只渲 A 版用的后 2 秒）；
#   5. 接起来、叠 T 字 / 角标 K（只在真机实录时出）/ Lin 的气泡、配上语音（餐厅放到 L2 说完后 0.5 秒）、
#      左上角压「小样 · 占位实录」/「Draft · placeholder」/「Borrador · grabación provisional」（3d/tools/cut.py）。
# 整条 A 版：开会 + 餐厅 + 片尾背靠背接起来（每段自己的声音已经对好，片尾静音）。
# 真机实录有了以后：TAKE=takes/<开会那条> TAKE_R=takes/<餐厅那条> 重跑（PULL 要先用 timeline.py 按主版重算一次），例如
#   TAKE=takes/M-zh-03 TAKE_R=takes/R-zh-02 zsh 3d/tools/preview.sh a zh
#   TAKE=takes/M-es-04 TAKE_R=takes/R-es-01 zsh 3d/tools/preview.sh a es；再 ONLY=- 同样的 TAKE 跑 a en（只换字）。
# Blender 不在默认位置：BLENDER=路径。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
part=meeting; [[ $1 == (meeting|restaurant|a) ]] && { part=$1; shift }
lang=zh; [[ $1 == (zh|es|en) ]] && { lang=$1; shift }
TEXT=$lang; pair=en-zh; [[ $lang == zh ]] || pair=en-es
OUT=${OUT:-out/3d/draft}; FS=${FS:-1.2}
LOUT=$OUT; [[ $pair == en-zh ]] || LOUT=$OUT/$pair    # 这条实录自己的镜头、贴图、排字时刻放哪；主版（英→中）就是 $OUT
OWN=(m_talk r_talk)                                    # 手机看得清、每条实录各渲一份的镜头
TAKE_M=${TAKE:-takes/sample-v4-$pair}; TAKE_R=${TAKE_R:-takes/sample-v4-r-$pair}
NAME_M=${NAME_M:-meeting-draft-4-$lang}; NAME_R=${NAME_R:-restaurant-draft-3-$lang}; NAME_A=${NAME_A:-a-draft-3-$lang}; END_DUR=${END_DUR:-3.0}
typeset -A LABEL LABEL_W
LABEL=(zh '小样 · 占位实录' en 'Draft · placeholder' es 'Borrador · grabación provisional'); LABEL_W=(zh 150 en 180 es 290)
res=${1:-960x540}; spp=${2:-16}; fps=${3:-30}
only=(${=ONLY:-})
typeset -A from; from=(m_open 2.0 r_open 1.0)       # A 版：全景只用后 2.0 秒（开会 m_open 4 秒里的后 2 秒，餐厅 r_open 3 秒里的后 2 秒）
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|CUES|BUILT|STILL|FRAME|VIDEO|让路)|rror|Traceback|line [0-9]" | grep -v "^STILL" || true }
t0=$(date +%s); echo "负载 $(sysctl -n vm.loadavg)  $(date +%H:%M:%S)  语言 $lang（实录 $pair）"
mkdir -p $LOUT; LAB=$OUT/label-$lang
node 3d/tools/screens.mjs "3d/tools/label.html?text=${LABEL[$lang]}" $LAB ${LABEL_W[$lang]} 30 1 0 > /dev/null

# segment 场景 语音 实录 贴图目录 输出名 镜头…
segment() {
  local scene=$1 name=$5; export VOICE=$2 TAKE=$3 TEX=$PWD/$4; local tex=$4; shift 5; local shots=($@)
  # 1. 占位实录（语音、sample_take.py 没改过就不重造）、PULL
  if [[ ! -f $TAKE/manifest.json || $VOICE -nt $TAKE/manifest.json || tools/sample_take.py -nt $TAKE/manifest.json ]]; then
    [[ $TAKE == takes/sample-* ]] || { echo "$TAKE/manifest.json 不在：真机实录要先按 recording-day.md 做"; exit 1 }
    if [[ $scene == meeting ]]; then python3 -I tools/sample_take.py --pair $pair --script v3 --voice $VOICE --lines M1,M2,M3,L1 --lead-ms 4200 --out $TAKE | tail -1
    else python3 -I tools/sample_take.py --pair $pair --script v3 --voice $VOICE --lines R1,R2,L2 --lead-ms 3200 --terms '' --out $TAKE | tail -1; fi
  fi
  python3 -I 3d/tools/timeline.py --scene $scene --take $TAKE --voice $VOICE --if-missing
  # 2. 每一格要的屏幕时刻（会话的钟，秒）
  local need=() start= n s
  for s in $shots; do
    n=$(bl $s --fps $fps --t0 ${from[$s]:-0} --need-frames | grep ^NEED | cut -d' ' -f2); need+=(${(s:,:)n}); [[ -n $start ]] || start=${n%%,*}
  done
  local uneed=(${(u)need}); local times=${(j:,:)uneed}; echo "== $scene：屏幕贴图 ${#uneed} 刻，从会话的 $start 秒起"
  # 哪些镜头要渲：m_talk、r_talk 放 $LOUT（这条实录自己的），别的放 $OUT（所有语言共用：别的语言有就不重渲）
  local render=() d; local -A dir
  for s in $shots; do
    d=$OUT; (( ${OWN[(Ie)$s]} )) && d=$LOUT; dir[$s]=$d
    if [[ -f $d/$s.mp4 ]] && { [[ $d != $LOUT || $ONLY == - ]] || { (( $#only )) && (( ! ${only[(Ie)$s]} )) } }; then
      echo "== $s 用已经渲好的 $d/$s.mp4"; continue
    fi
    render+=($s)
  done
  # 3. 屏幕贴图（一个镜头都不渲就不用截）
  if (( $#render )); then
    rm -rf $TEX; mkdir -p $TEX
    if [[ $scene == meeting ]]; then
      # 会议窗口不分语言：别的语言先拿主版截好的，一刻不缺才用
      local miss=1
      if [[ $LOUT != $OUT && -d $OUT/tex/bust && -d $OUT/tex/call ]]; then
        miss=$(python3 -c "import os,sys; print(sum(not all(os.path.exists(os.path.join(sys.argv[1], k, '%06d.png' % round(float(t)*1000))) for k in ('bust','call')) for t in sys.argv[2].split(',')))" $OUT/tex $times)
        (( miss )) || { ln -s ${OUT:A}/tex/bust $TEX/bust; ln -s ${OUT:A}/tex/call $TEX/call; echo "半身图、会议画面用主版截好的（$OUT/tex）" }
      fi
      if (( miss )); then
        BUST_SCALE=.67 bl call_bust --spp 8 --still $TEX/bust --at $times
        echo "半身图 $(ls $TEX/bust | wc -l | tr -d ' ') 张  $(date +%H:%M:%S)"
        node 3d/tools/screens.mjs "scenes/screen-call.html?take=$TAKE&name=Priya&img=../$tex/bust/{ms}.png" $tex/call 1008 624 1 $times | tail -1
      fi
    fi
    node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE&fs=$FS" $tex/phone 393 852 1.5 $times | tail -1
    echo "屏幕贴图截完  $(date +%H:%M:%S)"
  fi
  # 4. 镜头；排字要的时刻（最后一个镜头 m_turn / r_reply 顺带算出 Lin 的嘴、脸、头顶在画面里的位置）
  bl ${shots[-1]} --res $res --cues | grep ^CUES | cut -d' ' -f2- > $LOUT/cues-$scene.json
  for s in $render; do
    echo "== $s $(date +%H:%M:%S)"; local ts=$(date +%s)
    bl $s --res $res --spp $spp --fps $fps --t0 ${from[$s]:-0} --crf 18 --out ${dir[$s]}/$s.mp4
    echo "   $s 渲了 $(( $(date +%s)-ts )) 秒"
  done
  # 5. 接起来、叠字、配语音（镜头先在 $LOUT 找，再在 $OUT 找）
  local extra=(); [[ $scene == restaurant ]] && extra=(--audio-end L2)
  local search=$LOUT; [[ $LOUT == $OUT ]] || search=$LOUT:$OUT
  python3 -I 3d/tools/cut.py --shots $search --order ${(j:,:)shots} --start $start --take $TAKE --voice $VOICE --cues $LOUT/cues-$scene.json --scene $scene \
    --text $TEXT --fps $fps --label $LAB/000000.png $extra --out $OUT/$name.mp4
}

[[ $part == restaurant ]] || segment meeting voice/M.wav $TAKE_M $LOUT/tex $NAME_M m_open m_talk m_turn
[[ $part == meeting ]] || segment restaurant voice/R.wav $TAKE_R $LOUT/tex-r $NAME_R r_open r_talk r_reply

if [[ $part == a ]]; then
  # 片尾 A7：scenes/end.html 逐格截 END_DUR 秒（占位实录时左上、右下压着那种语言的「占位」），静音；再把三段背靠背接起来
  W=${res%x*}; H=${res#*x}; END=end-$lang; rm -rf $OUT/$END; ends=$(python3 -c "print(','.join(f'{i/$fps:.4f}' for i in range(round($END_DUR*$fps))))")
  node 3d/tools/screens.mjs "scenes/end.html?text=$TEXT&take=$TAKE_R" $OUT/$END 1920 1080 $(python3 -c "print($W/1920)") $ends | tail -1
  ffmpeg -v error -y -framerate $fps -pattern_type glob -i "$OUT/$END/*.png" -f lavfi -t $END_DUR -i anullsrc=r=48000:cl=mono \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest $OUT/$END.mp4
  ffmpeg -v error -y -i $OUT/$NAME_M.mp4 -i $OUT/$NAME_R.mp4 -i $OUT/$END.mp4 \
    -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
    -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 128k -ar 48000 -movflags +faststart $OUT/$NAME_A.mp4
  for f in $NAME_M $NAME_R $END; do printf '  %-24s %s 秒\n' $f $(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$f.mp4); done
  echo "$OUT/$NAME_A.mp4：$(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$NAME_A.mp4) 秒"
fi
echo "全部 $(( $(date +%s)-t0 )) 秒"
