#!/bin/zsh
# 第五版 B 版（docs/marketing/video/script-v5.md 2.5，带声音，约 56 秒，不超过 60）：A 版加声音，再加
#   B0 开头「你想做什么？」卡片（3.0 秒，scenes/b0-chooser.html，旁白 N1）→ A1～A3 开会（同 A 版）→
#   A4 放长 2.0 秒（r_open 从 −0.6 秒渲，3.6 秒，旁白 N2）→ A5～A7 同 A 版 → A8 放长（r_reply CUT=b：Sam 写完收起本子，
#   Lin 说「Thank you!」= voice/F-xx-b.wav 的 L2，再接旁白 N3，镜头按 N3 的长短放长）→「60 种语言」卡片（scenes/b5-langs.html，旁白 N4）→
#   长片尾（scenes/end.html &audio=1，旁白 N5）。开会、餐厅的对话期间不压旁白（旁白只在 B0、A4、A8 道谢之后、两张卡片上）。
#   zsh assets/video/3d/tools/b.sh [zh|es|en] [清晰度 1280x720] [采样 20] [每秒格数 30]
# 跟网站临时版一样不带标记（CLEAN=1 那套：不压占位标记、不出「真机实录」、不说速度），片尾有小字 2（AI 配音声明）。
# 先要有同一种语言的 A 版有声临时版（CLEAN=1 和 CLEAN=1 AUDIO=1 ONLY=- 的 preview.sh a <语言> 1280x720 20）：开会那段的片子和 wav、
# 餐厅的镜头、cues 直接拿来用。语音：python3 tools/tts.py --only F-zh-b / F-es-b / N-zh / N-es / N-en。
# B 版自己的镜头（r_open 长版、r_reply B 版）所有语言共用，放 out/3d/clean/b/；每种语言的东西放 out/3d/clean/b/<语言>/；
# 成片 out/3d/release-interim/b-<语言>.mp4（-16 LUFS），静帧 out/3d/v5-stills/b-<语言>-*.png（每个镜头一张）。
# 只重新拼（不重渲 B 版的三维镜头）：镜头在就不重渲；要重渲就删掉 out/3d/clean/b/r_open.mp4、r_reply.mp4。
setopt err_exit
BLENDER=${BLENDER:-/Volumes/zheli/Applications/Blender.app/Contents/MacOS/Blender}
cd ${0:A:h}/../..                                   # assets/video
lang=zh; [[ $1 == (zh|es|en) ]] && { lang=$1; shift }
res=${1:-1280x720}; spp=${2:-20}; fps=${3:-30}; W=${res%x*}; H=${res#*x}
tl=zh; [[ $lang == zh ]] || tl=es
typeset -A UIL; UIL=(zh zh-Hans es es en en); UI=${UIL[$lang]}
OUT=out/3d/clean; LOUT=$OUT; [[ $lang == zh ]] || LOUT=$OUT/$lang
BD=$OUT/b; BL=$BD/$lang; REL=${REL:-out/3d/release-interim}; ST=out/3d/v5-stills; CRF=${B_CRF:-22}
TAKE_M=takes/sample-v5-m-$tl; TAKE_R=takes/sample-v5-f-$tl; VB=voice/F-$tl-b.wav
B0_DUR=3.0; OPEN_T0=-0.6; REPLY_MAX=6.3              # r_reply B 版渲一条最长的，各语言按自己的旁白剪短
for f in $OUT/meeting-draft-5-$lang.mp4 $OUT/meeting-draft-5-$lang.wav $LOUT/cues-restaurant.json $VB voice/N-$lang.wav; do
  [[ -f $f ]] || { echo "缺 $f：先出 A 版有声临时版（preview.sh 的 CLEAN=1、AUDIO=1）和 tts.py 的 B 版语音"; exit 1 }; done
bl() { nice -n 10 $BLENDER -b --factory-startup --python 3d/bl/run.py -- "$@" 2>&1 | grep -E "^(NEED|VIDEO|让路)|rror|Traceback|line [0-9]" || true }
dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 $1 }
mkdir -p $BL $REL $ST; t0=$(date +%s)
echo "B 版 $lang  $(date +%H:%M:%S)  负载 $(sysctl -n vm.loadavg)"

# 0. B 版要用的那条餐厅实录：和 A 版一样，只把音量曲线换成带「Thank you!」的（Lin 在 r_reply 里的嘴跟着 L2 动）
BT=takes/sample-v5-f-zh-b
if [[ ! -f $BT/manifest.json || voice/F-zh-b.envelope-lin.json -nt $BT/manifest.json ]]; then
  rm -rf $BT; cp -R takes/sample-v5-f-zh $BT
  for w in '' -lin -sam; do cp voice/F-zh-b.envelope$w.json $BT/envelope$w.json; done; touch $BT/manifest.json
fi

# 1. 排时间（片子的秒）：开会那段原样；餐厅那段从 r_open 的 −0.6 秒起；旁白按 voice/N-<语言>.json 的长短摆
plan=$(python3 -I - $lang $fps $B0_DUR $OPEN_T0 $(dur $OUT/meeting-draft-5-$lang.mp4) $LOUT/cues-restaurant.json ${VB%.wav}.json voice/N-$lang.json <<'EOF'
import json, math, sys
lang, fps, b0, ot0, md, cues, vb, nj = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), *sys.argv[6:]
c = json.load(open(cues)); v = {x['id']: x for x in json.load(open(vb))['sentences']}; n = {x['id'][:2]: x for x in json.load(open(nj))['sentences']}
q = lambda s: math.ceil(s * fps - 1e-6) / fps                      # 往上取整到一格
nd = lambda k: n[k]['end'] - n[k]['start']
start = c['open0'] / 1000 + ot0                                     # 餐厅第一格在会话的钟上（秒）
rb0 = b0 + md                                                       # 餐厅那段在片子的第几秒开始
film = lambda ms: rb0 + ms / 1000 - start
a = c['a'] / 1000
r0 = film(c['reply0'])
ty0, ty1 = rb0 + a + v['L2']['start'] - start, rb0 + a + v['L2']['end'] - start
at = {'N1': .35, 'N2': rb0 + .35, 'N3': ty1 + .3}
r1 = rb0 + a + v['R1']['start'] - start
assert at['N2'] + nd('N2') < r1 - .25, f'N2 压到 R1 了（{at["N2"] + nd("N2"):.2f} ≥ {r1 - .25:.2f}）'
assert at['N1'] + nd('N1') < b0 + 1.6 + .5 - .2, 'N1 压到 M2 了'
reply = max(3.2, q(at['N3'] + nd('N3') + .45 - r0))
c0 = r0 + reply
at['N4'] = c0 + .4; card = max(3.0, q(nd('N4') + .4 + .6))
e0 = c0 + card
at['N5'] = e0 + .7; end = max(5.4, q(nd('N5') + .7 + 1.8))
total = e0 + end
print(f'START={start:.4f} REPLY_B={reply:.4f} CARD={card:.4f} ENDB={end:.4f} TOTAL={total:.3f} R0={r0:.3f} TY={ty0:.3f} RB0={rb0:.4f} C0={c0:.3f} E0={e0:.3f}')
print('NARR=(' + ' '.join(f'{k}:{at[k]:.3f}:{n[k]["start"]:.3f}:{n[k]["end"]:.3f}' for k in sorted(at)) + ')')
EOF
)
eval $plan; echo "$plan"
(( REPLY_B <= REPLY_MAX )) || { echo "r_reply 要 $REPLY_B 秒，比渲的 $REPLY_MAX 长：改 REPLY_MAX"; exit 1 }
(( TOTAL <= 60 )) || { echo "B 版 $TOTAL 秒，超过 60"; exit 1 }

# 2. B 版自己的三维镜头（所有语言共用，屏幕贴图用中文主版的：手机在远处 / 背对镜头）
if [[ ! -f $BD/r_open.mp4 || ! -f $BD/r_reply.mp4 ]]; then
  export TEX=$PWD/$BD/tex-r VOICE=voice/F-zh-b.wav TAKE=$BT CUT=b REPLY_B=$REPLY_MAX
  n1=$(bl r_open --fps $fps --t0 $OPEN_T0 --need-frames | grep ^NEED | cut -d' ' -f2); n2=$(bl r_reply --fps $fps --need-frames | grep ^NEED | cut -d' ' -f2)
  all=(${(s:,:)n1} ${(s:,:)n2}); all=(${all/#-*/0.000}); all=(${(u)all})   # r_open 从 −0.6 秒起：会话的钟是负的那几格屏幕和第 0 刻一样（还没人碰手机）
  rm -rf $BD/tex-r; node 3d/tools/screens.mjs "scenes/screen-phone.html?take=$BT&fs=1.2&ui=zh-Hans&clean=1" $BD/tex-r/phone 393 852 1.5 ${(j:,:)all} | tail -1
  echo "== r_open（B 版，从 $OPEN_T0 秒起）$(date +%H:%M:%S)"; bl r_open --res $res --spp $spp --fps $fps --t0 $OPEN_T0 --crf 18 --out $BD/r_open.mp4
  echo "== r_reply（B 版，$REPLY_MAX 秒）$(date +%H:%M:%S)"; bl r_reply --res $res --spp $spp --fps $fps --crf 18 --out $BD/r_reply.mp4
  unset TEX VOICE TAKE CUT REPLY_B
fi
# 这种语言的 r_reply：剪到 REPLY_B 秒
ffmpeg -v error -y -i $BD/r_reply.mp4 -frames:v $(python3 -c "print(round($REPLY_B*$fps))") -c:v libx264 -crf 16 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 $BL/r_reply.mp4

# 3. 餐厅那段（B 版）：接镜头、叠字、配语音（同 A 版的 cut.py，声音放到 L2 说完）
python3 -I 3d/tools/cut.py --shots $BL:$BD:$LOUT:$OUT --order r_open,r_talk,r_say,r_back,r_reply --start $START --take $TAKE_R --voice $VB \
  --cues $LOUT/cues-restaurant.json --scene restaurant --text $lang --fps $fps --audio-end L2 --phone-wav voice/P1.wav \
  --audio-wav $BL/restaurant-b.wav --out $BL/restaurant-b.mp4 | tail -1

# 4. 二维的三段：B0、「60 种语言」、长片尾（逐格截图，1920×1080 排、按 $W 缩）
frames() { python3 -c "print(','.join(f'{i/$fps:.4f}' for i in range(round($1*$fps))))" }
card2d() {   # card2d 名字 网页 秒数
  rm -rf $BL/$1; node 3d/tools/screens.mjs "$2" $BL/$1 1920 1080 $(python3 -c "print($W/1920)") $(frames $3) | tail -1
  ffmpeg -v error -y -framerate $fps -pattern_type glob -i "$BL/$1/*.png" -c:v libx264 -crf 16 -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 $BL/$1.mp4
}
card2d b0 "scenes/b0-chooser.html?take=$TAKE_M&ui=$UI&text=$lang&clean=1&dur=$B0_DUR" $B0_DUR
card2d langs "scenes/b5-langs.html?text=$lang&take=$TAKE_R&clean=1&dur=$CARD" $CARD
card2d end "scenes/end.html?text=$lang&take=$TAKE_R&clean=1&audio=1" $ENDB

# 5. 声音：对白（B0 静音 + 开会 wav + 餐厅 B 版 wav + 两张卡片静音）+ 旁白（按片子的秒摆），旁白先调到和对白一样响，再整条 loudnorm 两遍到 -16 LUFS
A=$BL/audio; rm -rf $A; mkdir -p $A
ffmpeg -v error -y -f lavfi -t $B0_DUR -i anullsrc=r=48000:cl=mono -i $OUT/meeting-draft-5-$lang.wav -i $BL/restaurant-b.wav -f lavfi -t $(( CARD + ENDB )) -i anullsrc=r=48000:cl=mono \
  -filter_complex "[0:a][1:a][2:a][3:a]concat=n=4:v=0:a=1[a]" -map "[a]" -c:a pcm_s16le $A/dialog.wav
lufs() { ffmpeg -hide_banner -i $1 -af ebur128 -f null - 2>&1 | grep -E '^\s+I:' | tail -1 | awk '{print $2}' }
ins=(); fl=(); i=1
for x in $NARR; do
  k=${x%%:*}; r=${x#*:}; at=${r%%:*}; r=${r#*:}; s=${r%%:*}; e=${r#*:}
  ffmpeg -v error -y -i voice/N-$lang.wav -af "atrim=$(( s - 0.03 )):$(( e + 0.06 )),asetpts=N/SR/TB,aresample=48000" -ac 1 -c:a pcm_s16le $A/$k.wav
  ins+=(-i $A/$k.wav); fl+=("[${i}:a]adelay=$(python3 -c "print(round(($at-0.03)*1000))"):all=1,apad[n$i]"); (( i++ ))
done
ffmpeg -v error -y $(for k in N1 N2 N3 N4 N5; do echo -i $A/$k.wav; done) -filter_complex "concat=n=5:v=0:a=1" -c:a pcm_s16le $A/narr-all.wav
gain=$(python3 -c "print(round($(lufs $A/dialog.wav) - $(lufs $A/narr-all.wav) - 1.0, 2))")
echo "旁白比对白调 $gain dB（对白 $(lufs $A/dialog.wav) LUFS，旁白 $(lufs $A/narr-all.wav) LUFS）"
mix="[0:a]apad[d];${(j:;:)fl}"; for j in {1..$((i-1))}; do mix+=";[n$j]volume=${gain}dB[g$j]"; done
mix+=";[d]$(for j in {1..$((i-1))}; do printf '[g%d]' $j; done)amix=inputs=$i:duration=first:normalize=0[m]"
ffmpeg -v error -y -i $A/dialog.wav $ins -filter_complex "$mix" -map "[m]" -t $TOTAL -ar 48000 -ac 1 -c:a pcm_s16le $A/raw.wav
LN="I=-16:TP=-2:LRA=11"
m=$(ffmpeg -hide_banner -i $A/raw.wav -af loudnorm=$LN:print_format=json -f null - 2>&1 | python3 -c "import sys,json; t=sys.stdin.read(); d=json.loads(t[t.rindex('{'):t.rindex('}')+1]); print(':'.join(f'measured_{k}={d[\"input_\"+k]}' for k in ('i','tp','lra','thresh'))+f':offset={d[\"target_offset\"]}')")

# 6. 接起来出成片
OUTB=$REL/b-$lang.mp4
ffmpeg -v error -y -i $BL/b0.mp4 -i $OUT/meeting-draft-5-$lang.mp4 -i $BL/restaurant-b.mp4 -i $BL/langs.mp4 -i $BL/end.mp4 -i $A/raw.wav \
  -filter_complex "[0:v][1:v][2:v][3:v][4:v]concat=n=5:v=1:a=0,format=yuv420p[v];[5:a]loudnorm=${LN}:${m}:linear=true,aresample=48000,afade=t=in:d=0.015,afade=t=out:st=$(( TOTAL - 0.4 )):d=0.4[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf $CRF -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 128k -ar 48000 -ac 1 -t $TOTAL -movflags +faststart $OUTB
printf '  %-44s %s KB，%s 秒\n' $OUTB $(( $(stat -f %z $OUTB) / 1024 )) $(dur $OUTB)
ffmpeg -hide_banner -i $OUTB -vn -af loudnorm=print_format=json -f null - 2>&1 | python3 -c "import sys,json; t=sys.stdin.read(); d=json.loads(t[t.rindex('{'):t.rindex('}')+1]); print(f'  响度 {d[\"input_i\"]} LUFS，真峰值 {d[\"input_tp\"]} dBTP')"

# 7. 每个镜头一张静帧（片子的秒）：B0 触点、A1～A3（stillpoints.py 的时刻 + B0）、A4、A5～A7（餐厅时刻按 B 版的起点）、A8 道谢、卡片、片尾
python3 -I - $LOUT/cues-meeting.json $LOUT/cues-restaurant.json $B0_DUR $RB0 $START $TY $C0 $E0 <<'EOF' | while read k sec; do
import json, sys
m, r = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); b0, rb0, start, ty, c0, e0 = map(float, sys.argv[3:])
fm = lambda ms: b0 + (ms - m['open0'] - 2400) / 1000
fr = lambda ms: rb0 + ms / 1000 - start
for k, s in [('B0', 1.95), ('A1', b0 + .8), ('A2', fm(min(m['d'][1] + 400, m['pull'] - 150))), ('A3', fm((m['s'][2] + m['e'][2]) / 2)),
             ('A4', rb0 + 2.4), ('A5', fr(r['hold_down'] + 1900)), ('A6', fr(r['speak0'] + .7 * (r['speak1'] - r['speak0']))),
             ('A7', fr(min(r['d'][1] + 400, r['pull'] - 150))), ('A8', ty + .3), ('B4', c0 + 1.5), ('B5', e0 + 2.0)]:
    print(k, f'{s:.3f}')
EOF
  ffmpeg -v error -y -ss $sec -i $OUTB -frames:v 1 $ST/b-$lang-$k.png && echo "  $ST/b-$lang-$k.png（$sec 秒）"; done
echo "全部 $(( $(date +%s)-t0 )) 秒"
