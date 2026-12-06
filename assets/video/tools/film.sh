#!/bin/zsh
# 一条命令出 A 首页版：（占位数据不在就先造）→ 逐帧渲染 scenes/a-home.html → 合成带音轨的 MP4。
# 用法（仓库根目录）：zsh assets/video/tools/film.sh [实录目录] [字 zh|es|en] [输出.mp4]
#   zsh assets/video/tools/film.sh                                       # 占位样片：英→中，中文字
#   zsh assets/video/tools/film.sh takes/M-zh-03 zh out/a-en-zh.mp4      # 正式：英→中
#   zsh assets/video/tools/film.sh takes/M-es-02 en out/a-en-es-en.mp4   # 正式：英→西，英语字（西语字等母语者看过再出）
# 本机规矩（照 CouchShip）：开渲之前看负载，一次只渲一条、只开一个无头浏览器，用完就关。
set -e
take=${1:-takes/sample-en-zh}
text=${2:-zh}
out=${3:-assets/video/out/a-${take:t}-${text}.mp4}
here=${0:A:h}
need() { command -v $1 >/dev/null || { echo "缺 $1：$2（先跑 zsh assets/video/tools/check_env.sh 看全）"; exit 1 } }
need ffmpeg '合成 MP4 要'
need node 'Node 22 以上'
if [[ ! -f $here/../$take/manifest.json ]]; then
  if [[ $take == takes/sample-* ]]; then
    python3 -I $here/sample_take.py --pair ${${take:t}#sample-} --out $here/../$take
  else
    echo "找不到 $take/manifest.json"; exit 1
  fi
fi
echo "负载：$(uptime | sed 's/.*load average[s]*: //')"
mkdir -p ${out:h}
node $here/render.mjs scenes/a-home.html --query "take=$take&text=$text" --video $out
