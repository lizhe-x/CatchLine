# CatchLine 宣传片：场景套件和渲染流程

剧本在 PR #15（`docs/marketing/video/script.md`）。做法照同一家公司给 CouchShip 做的片子（`PocketPane/docs/video.md`、`PocketPane/assets/video/`）：每个镜头是一个网页，画面完全由时间决定（`renderAt(t)`），无头 Chrome 逐帧截图，ffmpeg 合成。

**片子里的速度必须是真的**：字幕、翻译什么时候出现，全部来自真机录下的 `manifest.json`（格式见 `manifest-format.md`），镜头切换的时刻也从它算出来，不手调、不剪快。实录比预算长，片子就变长。

## 一条命令出片

```sh
zsh assets/video/tools/check_env.sh          # 先看工具齐不齐（只查不装）
zsh assets/video/tools/film.sh               # 占位样片：英→中、中文字（数据不在会先用 sample_take.py 造）
zsh assets/video/tools/film.sh takes/M-zh-03 zh out/a-en-zh.mp4      # 真机实录到了以后：英→中
zsh assets/video/tools/film.sh takes/M-es-02 en out/a-en-es-en.mp4   # 英→西，英语字（西语字等母语者看过再出）
```

单独渲一页、截静帧：

```sh
node assets/video/tools/render.mjs scenes/a-home.html --query "take=takes/sample-en-zh&text=zh" --still 输出目录 0 4.6 10.6
node assets/video/tools/render.mjs scenes/a-home.html --query "…" --info     # 只打出长度、各镜头时刻、音轨位置
```

本地预览（看样子用，不出片）：在 `assets/video/` 下 `python3 -m http.server 8123`，浏览器开 `http://localhost:8123/scenes/a-home.html?t=10.6`。

**多久**：首页版约 20～24 秒、600～720 帧，本机（12 核，渲染时负载 12 左右）截图约 45 秒，合成几秒，连启动一共 1 分钟出头。本机规矩照 CouchShip：开渲前看负载（`film.sh` 会打出来），一次只渲一条、只开一个无头浏览器（临时用户目录，不碰负责人自己的浏览器），用完就关。

## 本机工具（2026-12-05 查的）

| 工具 | 本机 | 用来 |
|---|---|---|
| ffmpeg / ffprobe | 有（9.0.2） | 合成 MP4、混音轨、抽录屏帧 |
| Node | 有（v26，要 22 以上） | `render.mjs` 用自带的 WebSocket 连无头 Chrome |
| Google Chrome | 有（158，`/Applications`） | 无头模式逐帧截图；别的 Chromium 系浏览器用 `CHROME=路径` |
| Python 3 | 有（3.9，系统自带） | `manifest.py`、`envelope.py`、`align.py`、`sample_take.py` |
| numpy | **没有** | 不需要：比对和音量曲线是纯 Python 写的（比对 30 秒声音约几秒） |
| say（macOS 自带） | 有 | 只给最早的二维占位样片念示范语音（三维片的占位用 `voice/M.wav`、`voice/R.wav`） |

**示范语音**已经合成好：`voice/M.wav`（开会）、`voice/R.wav`（餐厅），Amazon Polly generative 加快到 1.25 倍，由 `tools/tts.py` 出（有缓存，重跑基本不花钱）；`.wav` 不进 git，每句的时间 `voice/*.json` 和 `voice/notes.md` 进 git。

**还缺的**（不是本机软件，是素材）：App 调试版「录下这次会话」（PR #21，装到 iPhone 16 上）；英→中真机录屏 M-zh、R-zh 各 5 条。见 `recording-day.md`。B 版的旁白（豆包密钥只能负责人自己用）和配乐工具还没搬，等 A 版点头。

## 文件

```
kit/                场景零件（浏览器里跑，全由 t 决定）
  stage.js          1920×1080 画框，给 render.mjs 用的 renderAt(t)、sceneDur()、sceneAudio()
  world.js          桌面、线框笔记本、手机框和支架、三个机位（全景 / 说话 / 手机特写），镜头平稳推拉
  data.js           读地址参数（?take= &text=）、manifest.json、envelope.json；音量查询
  replay.js         给 manifest 和一个时刻，算出那一刻 App 屏幕上有哪几行字（照 App 的 Transcript，和 manifest.py 逐刻核对过；网页演示也用）
  meeting.js        笔记本里的会议窗口：大格子（Maya）、说话亮框、声波、四个小格子（不照任何会议软件）
  talker.js         简笔画人物，嘴的开合 = 那一刻的音量
  wave.js           声波条、喇叭弧线、时间条上轨的声波
  phone.js          手机屏幕：有录屏就按会话的钟换帧（screen/f%05d.jpg）；没有就画占位画面并写明「占位」
  lanes.js          双轨时间条：上轨声波，下轨英文块、翻译块，「说完」细线，1 秒刻度
  cards.js          每个镜头那一行字、「真机实录，未加速」角标、占位标记、整屏文字卡片、片尾
  langs.js          「60 种语言」卡片（B7）：英文不动、译文每 0.4 秒换，支持从右往左
  text.js           画面上的字：中文、西语（草稿）、英语三份；占位画面用的 App 界面字
  video.css         样式，配色照官网 site.css
scenes/
  a-home.html       A 首页版（A1～A5 一页连续，片尾淡回第一帧，可循环）
  end.html          片尾单独一页（B 版接片用）
  b7-langs.html     「60 种语言」卡片（?langs=takes/R-ML/langs.json；没给就用占位译文并写「占位」）
tools/
  check_env.sh      查本机工具
  film.sh           一条命令出 A 版
  render.mjs        逐帧渲染 + 合成（含音轨对位）
  join.py           几段接成一片，段间淡 0.4 秒（B 版用）
  frames.sh         真机录屏抽成每秒 30 张
  envelope.py       示范语音 → 音量曲线
  align.py          mic.wav 和示范语音比对，算 audio.offset_ms
  manifest.py       App 调试版存的会话文件夹（info.json + mic.wav + session.jsonl）→ manifest.json，顺带打出每句三个延迟（PR #21 写的，并进了片子要的选项）
  test_manifest.py  manifest.py 的测试：python3 -m unittest discover -s assets/video/tools -v
  tts.py            用 Amazon Polly 合成示范语音 voice/M.wav、voice/R.wav（1.25 倍），旁边出每句时间和音量曲线
  sample_take.py    造占位实录（say 或 --voice 给的合成语音 + 编的识别结果），会话文件夹和 App 存的格式一样，再走 manifest.py
manifest-format.md  App 调试版存什么、manifest.json 长什么样（和 App 那边对齐用）
recording-day.md    录制日清单
takes/              每条实录一个目录（manifest.json、notes.md、session.jsonl 进 git；录屏帧、声音不进）
```

`frames/`、`out/`、`*.mp4`、`*.mov`、`*.wav` 不进 git（`.gitignore`）。占位数据 `takes/sample-*` 也不进，随时重造。

## 占位样片

`tools/sample_take.py` 造的数据 `meta.placeholder = true`：示范语音是 macOS `say` 念的，识别结果和翻译是脚本按假设的延迟编的，手机画面是网页画的。只用来看节奏和样子。片子每一帧左上、右下角都写「占位，非真实速度」，「真机实录，未加速」角标不出现。**不能拿去发布。**

## 三维片（剧本第三版，`docs/marketing/video/script-v3.md`）

做法照 CouchShip（`PocketPane/docs/video.md` 10.3）：Blender 5.2 无界面渲，场景、人物全用代码搭，不下载模型、贴图、字体；每个镜头一个文件，`build()` 搭一次、`pose(t)` 摆成 t 秒的样子，画面只由时间决定。手机和笔记本屏幕不手画：用套件的网页（`scenes/screen-phone.html`、`scenes/screen-call.html`）按会话的钟截成图，贴到三维的屏幕上。

```sh
zsh assets/video/3d/tools/stills.sh                          # 看样子的静帧（960×540，采样 16）→ out/3d/stills/
zsh assets/video/3d/tools/stills.sh 1920x1080 48             # 正式清晰度
zsh assets/video/3d/tools/stills.sh 960x540 8 out/3d/draft m_talk   # 只出一个镜头
```

Blender 不在 `/Applications` 时用 `BLENDER=路径`（默认是这台 Mac 外接盘上的 `/Volumes/zheli/Applications/Blender.app`）。实录用 `TAKE=takes/<编号>`，默认是 `sample_take.py --script v3` 造的占位数据，手机屏幕右上角压一个小「占位」。

```
3d/bl/        kit3d.py、anim.py、people.py 照搬 CouchShip（people.py 加了 pocket、cap 两个开关）；
              cast.py 人物（Lin、Priya、Sam，发型另做）；sets.py 场景（Desk 书桌、Diner 餐厅、侧夹手机架）；
              tex.py 读 manifest、envelope，按会话的钟找屏幕图；run.py 渲染入口
3d/shots/     m_talk（肩后 → 手机特写）、m_turn（正面）、r_open（餐厅全景）、call_bust（会议窗口里的同事）、cast_sheet（自查用）
3d/tools/     stills.sh 出静帧；screens.mjs 截套件屏幕网页
```
