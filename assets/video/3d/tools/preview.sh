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
# CLEAN=1（只有明说才开，默认永远带标记）：网站首页的临时版，真机实录出来之前先挂着。和小样同一个剪辑，只是不压三处占位标记：
#   左上角「小样 · 占位实录」、片尾两角的「占位」标、手机屏幕上的红色「占位」小标（屏幕贴图带 &clean=1 重截，镜头全部重渲）。
#   手机画面还是网页画的：不加「真机实录」之类的话，也不出角标 K。整条静音（不要音轨），网页用的码率。
#   镜头、贴图放 out/3d/clean（不碰小样的），成片和封面放 out/3d/release-interim/：home-<语言>.mp4、.png、.jpg。
#   封面是 m_talk 自己钟上 COVER_AT 秒（默认 12.7：三句英文和翻译都在手机上）的干净三维画面，不叠字。例如
#   CLEAN=1 zsh 3d/tools/preview.sh a zh 1280x720 20
# AUDIO=1（和 CLEAN=1 一起用）：网站首页的有声版（静音版自动播放，点喇叭从 0 秒重放有声的）。画面和静音版一样，只是片尾小字下面
#   多一行「英语配音为 AI 合成」/ English voices are AI-generated / Voces en inglés generadas con IA（end.html 的 &audio=1；
#   不写「真机实录」那半句，手机画面还是网页画的）。声音就是小样那条（M.wav、R.wav，已经 1.25 倍，不重合成、不挪），
#   cut.py --audio-wav 存无损的，接上片尾 3 秒静音，loudnorm 两遍到 -16 LUFS、真峰值 -2 dBTP，开头 15 毫秒淡入、结尾淡出，AAC 128k。
#   出 release-interim/home-<语言>-audio.mp4，不碰静音的 home-<语言>.mp4 和封面。镜头已经渲好就加 ONLY=-，每种语言一条命令：
#   CLEAN=1 AUDIO=1 ONLY=- zsh 3d/tools/preview.sh a zh 1280x720 20     （es、en 同样，换语言）
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
part=meeting; [[ $1 == (meeting|restaurant|a) ]] && { part=$1; shift }
lang=zh; [[ $1 == (zh|es|en) ]] && { lang=$1; shift }
TEXT=$lang; pair=en-zh; [[ $lang == zh ]] || pair=en-es
CLEAN=${CLEAN:-0}; CQ=; [[ $CLEAN == 1 ]] && CQ='&clean=1'     # 网页场景的 &clean=1（kit/data.js 的 D.clean()）
AUDIO=${AUDIO:-0}; [[ $AUDIO == 1 && $CLEAN != 1 ]] && { echo "AUDIO=1 只给网站版用，要和 CLEAN=1 一起"; exit 1 }
OUT=${OUT:-out/3d/draft}; [[ $CLEAN == 1 ]] && OUT=${OUT:#out/3d/draft} && OUT=${OUT:-out/3d/clean}; FS=${FS:-1.2}
REL=${REL:-out/3d/release-interim}; COVER_AT=${COVER_AT:-12.7}; WEB_CRF=${WEB_CRF:-24}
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
t0=$(date +%s); echo "负载 $(sysctl -n vm.loadavg)  $(date +%H:%M:%S)  语言 $lang（实录 $pair）$([[ $CLEAN == 1 ]] && echo '  CLEAN=1：不压占位标记，镜头放 '$OUT)"
mkdir -p $LOUT; LAB=$OUT/label-$lang; labarg=(--label $LAB/000000.png)
if [[ $CLEAN == 1 ]]; then labarg=(); else node 3d/tools/screens.mjs "3d/tools/label.html?text=${LABEL[$lang]}" $LAB ${LABEL_W[$lang]} 30 1 0 > /dev/null; fi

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
    node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$TAKE&fs=$FS$CQ" $tex/phone 393 852 1.5 $times | tail -1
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
  local extra=(); [[ $scene == restaurant ]] && extra=(--audio-end L2); [[ $AUDIO == 1 ]] && extra+=(--audio-wav $OUT/$name.wav)
  local search=$LOUT; [[ $LOUT == $OUT ]] || search=$LOUT:$OUT
  python3 -I 3d/tools/cut.py --shots $search --order ${(j:,:)shots} --start $start --take $TAKE --voice $VOICE --cues $LOUT/cues-$scene.json --scene $scene \
    --text $TEXT --fps $fps $labarg $extra --out $OUT/$name.mp4
}

[[ $part == restaurant ]] || segment meeting voice/M.wav $TAKE_M $LOUT/tex $NAME_M m_open m_talk m_turn
[[ $part == meeting ]] || segment restaurant voice/R.wav $TAKE_R $LOUT/tex-r $NAME_R r_open r_talk r_reply

if [[ $part == a ]]; then
  # 片尾 A7：scenes/end.html 逐格截 END_DUR 秒（占位实录时左上、右下压着那种语言的「占位」），静音；再把三段背靠背接起来
  W=${res%x*}; H=${res#*x}; END=end-$lang; EQ=; [[ $AUDIO == 1 ]] && { END=end-$lang-audio; EQ='&audio=1' }; rm -rf $OUT/$END; ends=$(python3 -c "print(','.join(f'{i/$fps:.4f}' for i in range(round($END_DUR*$fps))))")
  node 3d/tools/screens.mjs "scenes/end.html?text=$TEXT&take=$TAKE_R$CQ$EQ" $OUT/$END 1920 1080 $(python3 -c "print($W/1920)") $ends | tail -1
  ffmpeg -v error -y -framerate $fps -pattern_type glob -i "$OUT/$END/*.png" -f lavfi -t $END_DUR -i anullsrc=r=48000:cl=mono \
    -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 128k -shortest $OUT/$END.mp4
  if [[ $AUDIO == 1 ]]; then
    # 网站有声版：画面和静音版同样接、同样压（片尾换成带 AI 配音那行的），声音 = 两段的无损 wav + 片尾静音，loudnorm 两遍
    mkdir -p $REL; HOME_A=$REL/home-$lang-audio; RAW=$OUT/home-$lang-audio-raw.wav; FULL=$OUT/home-$lang-audio-full.mp4
    ffmpeg -v error -y -i $OUT/$NAME_M.wav -i $OUT/$NAME_R.wav -f lavfi -t $END_DUR -i anullsrc=r=48000:cl=mono \
      -filter_complex "[0:a][1:a][2:a]concat=n=3:v=0:a=1[a]" -map "[a]" -c:a pcm_s16le $RAW
    LN="I=-16:TP=-2:LRA=11"
    m=$(ffmpeg -hide_banner -i $RAW -af loudnorm=$LN:print_format=json -f null - 2>&1 | python3 -c "import sys,json; t=sys.stdin.read(); d=json.loads(t[t.rindex('{'):t.rindex('}')+1]); print(':'.join(f'measured_{k}={d[\"input_\"+k]}' for k in ('i','tp','lra','thresh'))+f':offset={d[\"target_offset\"]}')")
    adur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $RAW)
    ffmpeg -v error -y -i $OUT/$NAME_M.mp4 -i $OUT/$NAME_R.mp4 -i $OUT/$END.mp4 -i $RAW \
      -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];[3:a]loudnorm=${LN}:${m}:linear=true,aresample=48000,afade=t=in:d=0.015,afade=t=out:st=$(( adur - 0.05 )):d=0.05[a]" \
      -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf $WEB_CRF -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
      -c:a aac -b:a 128k -ar 48000 -ac 1 -t $adur -movflags +faststart $FULL
    # 片尾之前的画面要和静音版逐格一样：x264 往后看几十格，片尾一换，片尾前一秒多的压缩噪声就跟着变。所以片尾之前直接抄静音版的
    # 码流（片尾第一格两边都是关键帧才行），片尾这几秒用新压的，声音用新压的。没有静音版、或者片尾那格不是关键帧，就用整条新压的
    K=$(python3 -c "print(round(sum(float(x) for x in '$(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$NAME_M.mp4) $(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$NAME_R.mp4)'.split()) * $fps))")
    key() { ffprobe -v error -select_streams v -show_entries frame=key_frame -of csv=p=0 $1 | sed -n "$((K+1))p" }
    if [[ -f $REL/home-$lang.mp4 && $(key $REL/home-$lang.mp4) == 1 && $(key $FULL) == 1 ]]; then
      SP=$OUT/splice-$lang; rm -rf $SP; mkdir -p $SP
      ffmpeg -v error -i $REL/home-$lang.mp4 -map 0:v -c copy -f segment -segment_frames $K -reset_timestamps 1 $SP/silent-%d.mp4
      ffmpeg -v error -i $FULL -map 0:v -c copy -f segment -segment_frames $K -reset_timestamps 1 $SP/audio-%d.mp4
      printf "file '%s'\nfile '%s'\n" ${SP:A}/silent-0.mp4 ${SP:A}/audio-1.mp4 > $SP/list.txt
      ffmpeg -v error -y -f concat -safe 0 -i $SP/list.txt -i $FULL -map 0:v -map 1:a -c copy -movflags +faststart $HOME_A.mp4
      echo "片尾之前（0～$((K-1)) 格）抄静音版 $REL/home-$lang.mp4 的码流，片尾和声音新压"
    else
      cp $FULL $HOME_A.mp4; echo "注意：静音版不在或片尾第 $K 格不是关键帧，整条新压（片尾前一秒多的画面和静音版有压缩上的细小差别）"
    fi
    printf '  %-44s %s KB\n' $HOME_A.mp4 $(( $(stat -f %z $HOME_A.mp4) / 1024 ))
    echo "$HOME_A.mp4：$(ffprobe -v error -show_entries format=duration -of csv=p=0 $HOME_A.mp4) 秒"
    ffmpeg -hide_banner -i $HOME_A.mp4 -vn -af loudnorm=print_format=json -f null - 2>&1 | python3 -c "import sys,json; t=sys.stdin.read(); d=json.loads(t[t.rindex('{'):t.rindex('}')+1]); print(f'  响度 {d[\"input_i\"]} LUFS，真峰值 {d[\"input_tp\"]} dBTP，LRA {d[\"input_lra\"]} LU')"
    echo "全部 $(( $(date +%s)-t0 )) 秒"; exit 0
  fi
  if [[ $CLEAN == 1 ]]; then
    # 网站临时版：直接从三段接成静音的成片（不要音轨），网页码率；封面单独渲一张 m_talk 的干净静帧（不叠字）
    mkdir -p $REL; HOME_V=$REL/home-$lang
    ffmpeg -v error -y -i $OUT/$NAME_M.mp4 -i $OUT/$NAME_R.mp4 -i $OUT/$END.mp4 -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]" -map "[v]" -an \
      -c:v libx264 -preset slow -crf $WEB_CRF -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart $HOME_V.mp4
    TEX=$PWD/$LOUT/tex VOICE=voice/M.wav TAKE=$TAKE_M bl m_talk --res $res --spp $spp --still $REL --at $COVER_AT --name home-$lang
    sips -s format jpeg -s formatOptions 85 $HOME_V.png --out $HOME_V.jpg > /dev/null
    for f in $HOME_V.mp4 $HOME_V.png $HOME_V.jpg; do printf '  %-44s %s KB\n' $f $(( $(stat -f %z $f) / 1024 )); done
    echo "$HOME_V.mp4：$(ffprobe -v error -show_entries format=duration -of csv=p=0 $HOME_V.mp4) 秒"; echo "全部 $(( $(date +%s)-t0 )) 秒"; exit 0
  fi
  ffmpeg -v error -y -i $OUT/$NAME_M.mp4 -i $OUT/$NAME_R.mp4 -i $OUT/$END.mp4 \
    -filter_complex "[0:v][0:a][1:v][1:a][2:v][2:a]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
    -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 128k -ar 48000 -movflags +faststart $OUT/$NAME_A.mp4
  for f in $NAME_M $NAME_R $END; do printf '  %-24s %s 秒\n' $f $(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$f.mp4); done
  echo "$OUT/$NAME_A.mp4：$(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/$NAME_A.mp4) 秒"
fi
echo "全部 $(( $(date +%s)-t0 )) 秒"
