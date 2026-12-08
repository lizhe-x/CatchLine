# 录制日清单（给负责人照着做）

照剧本第五版（`docs/marketing/video/script-v5.md`）第 4 节「录制日要多录的」写；没提到的照第四版。**这次录开会三段（M-zh、M-es、M-en）、面对面三段（F-zh、F-es、F-en），各 5 条，再加 B 版开头的「你想做什么？」三条（B0），一共约 2 小时。** 三种界面各录一遍：中文版 = 中文界面、我的语言中文；西语版 = 西语界面、我的语言西语；英语字版 = 英文界面、我的语言西语。

示范语音用 Polly 合成，不用找人念。开会一段你只要**用真 iPhone 录屏，同时让 App 存下会话文件**；**面对面一段要你动手**：点「面对面」、点一下说话条、在 Lin 那句的 3 秒里按住再松手，终端里的提词器（`tools/cue.py`）会倒数告诉你几时做。录完把文件放好告诉 Claude，后面的对时间、定 `PULL`、渲染都是 Claude 做。

---

## 0. 开始之前要有的

**先决条件：录制用的 iPhone 16 上的 App 调试版有「录下这次会话（调试）」开关（PR #21），而且你已经在这台 iPhone 16 上试过一次**：打开开关，录一小段，在「文件」App 里看得到 `SessionRecordings/<开始时间>/`，里面有 `info.json`、`mic.wav`、`session.jsonl`。没试过不要开录。

**先决条件 2：录制用的是 2.0.1**（最新一句在上、译文大字在上原文小字在下、顶部「字幕｜面对面」切换都已经有了）。旧版本不要录，否则实录和片子里的手机特写对不上。

**先决条件 3：示范语音是真声音，不是占位。** 2026-12-08 AWS 登录过期，`voice/F-zh.wav`、`F-es.wav`、`P1.wav` 现在是**静音占位**（`voice/F-zh.json` 里 `placeholder: true`）。先在终端跑 `aws sso login --profile catchline`（浏览器里点确认），再在 `assets/video/` 下跑 `python3 tools/tts.py`，看 `voice/notes.md` 里没有「占位」两个字才开录。`tools/cue.py` 遇到占位会拒绝放。

| 要有的 | 谁准备 | 没有会怎样 |
|---|---|---|
| App 调试版装在 iPhone 16 上，带上面那个开关 | 你用 Xcode 装（约 10 分钟，做法见 2.1） | 只能靠录屏逐帧找时刻，Claude 那边多费半天 |
| 示范语音 `voice/M.wav`、`voice/F-zh.wav`、`voice/F-es.wav`（见第 1 节） | `M.wav` 已经有了；F 两个要先登录 AWS 再合成（先决条件 3） | 只有静音，没法录 |
| Pro 账号（免费每天 3 分钟不够：六段各 5 条，加试录） | 你 | 录到一半没时间 |
| 一台 Mac（放示范语音、QuickTime 录屏），一根 iPhone 数据线 | 你 | — |
| 开会：一个小手机支架（放在 Mac 键盘区上沿）。面对面：一个小桌牌（手机斜靠着它，手够得着） | 你 | 摆位和片子对不上 |
| 一个安静的房间，一张桌子 | 你 | 底噪会被识别成字 |

---

## 1. 示范语音

用 Amazon Polly 合成，再用 ffmpeg 加快到 **1.25 倍**（`tools/tts.py`）。

| 文件 | 里面是 | 声音 | 录哪几段放 |
|---|---|---|---|
| `voice/M.wav`（约 13.7 秒） | M2 M3 L1（第五版去掉了 M1、M4） | Priya = Kiara；L1（Lin）= Jasmine | M-zh、M-es、M-en |
| `voice/F-zh.wav`（约 16.9 秒） | R1 → LF-zh（Lin 说中文）→ R2 | Sam = Danielle；Lin = Zhiyu | F-zh |
| `voice/F-es.wav`（约 16.9 秒） | R1 → LF-es（Lin 说西语）→ R2 | Sam = Danielle；Lin = Lupe | F-es、F-en |
| `voice/P1.wav` | 手机读出来的那句（示意） | Matthew | **录制日不放**（真手机自己读），只给成片音轨 |

F 的两个文件按固定时刻排：R1 从 1.9 秒开口，Lin 那句固定在 6.0～9.0 秒，R2 从 14.4 秒开口（等手机读完）。每句的原话、起止秒数、你要动手的四个时刻见 `voice/notes.md`。

- **重新生成**：`python3 assets/video/tools/tts.py`（要 aws 命令行 profile `catchline`、已 `aws sso login --profile catchline`，和 ffmpeg）。合成过的句子在缓存（`assets/video/out/tts-cache/`），重跑不花钱。`.wav` 不进 git，换一台 Mac 就跑一遍。
- **怎么放**：Mac 用**自己的喇叭外放**，系统音量开到**最大**，整天不动。开会：终端里 `afplay assets/video/voice/M.wav`。面对面：`python3 tools/cue.py F-zh`（它会放 WAV，见第 3 节）。**不戴耳机**、不接外置音箱。
- **不再用的文件**：`voice/R.*`（第四版餐厅），看到旧的就别用。

---

## 2. 录制当天的设置

### 2.1 iPhone（只用这一台，从头到尾不换）

- **真 iPhone，不用模拟器**（匿名登录要 App Attest）。**用 iPhone 16**：它本来就跑调试版，App Attest 用的是开发环境的密钥，直接覆盖安装同样的调试版最省事。不要用 iPhone 14 或其他跑正式版的手机。
- **装调试版**（在 Mac 上，录制日之前做好）：
  1. 切到 `main`（PR #21 合并之前用 `promo/session-recorder` 分支）；
  2. `cd ios && xcodegen generate`，打开 `Catchline.xcodeproj`；
  3. 目标选 iPhone 16，scheme 选 Catchline，按 ⌘R 运行（Run 默认就是 Debug）。**不要 Archive，也不要传 TestFlight。**
- **打开录制开关**：手机上 设置 → 滑到最下面 →「调试」→ 打开「录下这次会话（调试）」。开关会一直记住，**录完记得关掉**。
- 系统设置：
  - 打开「勿扰模式」（专注模式），关掉所有通知；
  - 电量 80% 以上，关「低电量模式」，录的时候插着线；
  - 连 Wi-Fi（不用蜂窝），记下网络；
  - 「显示与亮度」：浅色，亮度调到七八成并关「自动亮度」；
  - 「自动锁定」设成「永不」；
  - 系统文字大小用默认。
- **App 的界面语言**（iPhone 设置 → CatchLine → 语言）：**-zh 两段用简体中文；-es 两段用 Español；-en 两段用 English**（换语言 App 会重开，换完再检查一遍下面几项）。
- **App 里**：
  - 已经同意过首次的隐私说明（「同意并开始」那个框），录的时候不能弹出来；「你想做什么？」卡片已经出过（B0 那三条除外，见第 3 节）；
  - 语言栏左边（对方）留**自动**（第五版：首页说「不用先选语言」；第四版是选定 English）。试录时如果自动比选定 English 认错得多，开会那几段退回选定 English，语言栏照实显示，片子别的不用改；面对面一直用自动；
  - 语言栏右边（我）：**-zh 选中文；-es、-en 选 Español（西班牙语）**；
  - 设置 → 关键词：**M 几段填 `Atlas, Lin`；F 几段清空，什么都不填**；
  - **字号：开始前点两下 `A+`，每段 5 条都用这个字号，写进记录表**（换界面语言 App 重开以后看一眼字号还在不在，不在就再点两下）。调大后三句话一屏放不下、往上滚，没关系，这是真实样子；
  - 新的一句总在屏幕最上面，这是 App 本来的样子，不用管；
  - 每条录之前先把上一条的字清掉（点「新会话」→「清空并开始」，或者重开 App），屏幕从 `未开始`（西语 `Listo para empezar`，英文 `Ready`）开始；
  - **F 几段**：开录前顶部切回**字幕**（片子从字幕模式切过去），屏幕停在「听别人说」那页。手机会**真的出声**（系统语音外放）：手机音量开到七八成，不静音。
- 录屏里**不能露出**：匿名 ID（设置页底部那串）、通知、别的 App。

### 2.2 Mac 和摆位

- iPhone 用**数据线**接 Mac。QuickTime Player → 文件 → 新建影片录制 → 录制按钮旁的小箭头，「摄像头」选你的 iPhone（画面会变成手机屏幕）。
- Mac 也开勿扰，关掉会响的东西。音量最大（第 1 节），整天不动。
- **M-zh、M-es（开会）**：手机立在**小支架上，放在 Mac 键盘区最上沿、屏幕前面、略偏右**，往后仰约 10 度，朝你转一点。**不挡 Mac 的摄像头，不压键盘。** 用胶带在 Mac 上标好位置，5 条不挪。
- **F-zh、F-es、F-en（面对面）**：手机**斜靠在桌上的小桌牌上**，你坐在手机前面手够得着，Mac 的喇叭在**一米外**（当服务员）。用胶带在桌上标好手机和 Mac 的位置，5 条不挪。QuickTime 只录屏，**不用它的声音**。

---

## 3. 录哪几段

| 顺序 | 编号 | 放什么 | 条数 | 界面 / 我的语言 | 关键词 |
|---|---|---|---|---|---|
| 1 | **M-zh** | `afplay voice/M.wav` | 5 | 中文 / 中文 | `Atlas, Lin` |
| 2 | **F-zh** | `python3 tools/cue.py F-zh` | 5 | 中文 / 中文 | 不填 |
| 3 | **M-es** | `afplay voice/M.wav` | 5 | Español / Español | `Atlas, Lin` |
| 4 | **F-es** | `python3 tools/cue.py F-es` | 5 | Español / Español | 不填 |
| 5 | **M-en** | `afplay voice/M.wav` | 5 | English / Español | `Atlas, Lin` |
| 6 | **F-en** | `python3 tools/cue.py F-es` | 5 | English / Español | 不填 |
| 7 | **B0-zh、B0-es、B0-en** | 不放声音 | 各 1 | 三种界面各一条 | — |

每条都存：QuickTime 录屏 + 会话文件夹（B0 只要录屏）。

**开会（M）每一条的做法**：

1. App 里清掉上一条，屏幕停在 `未开始`，顶部是**字幕**；
2. QuickTime 点录制；
3. App 里点 `开始`，等出现 `实时` 和「正在听…开始说话吧」；
4. 等 2 秒，在 Mac 上 `afplay` 放 `voice/M.wav`；**手别碰手机**；
5. 声音放完、最后一句翻译出来后再等 3 秒，点 `停止`；
6. QuickTime 停止，存成 `M-zh-01.mov` 这样的名字；在记录表里写一行，连同会话文件夹的名字。

**面对面（F）每一条的做法**（要你动手，先用 `python3 tools/cue.py F-zh --dry` 不出声练两遍）：

1. App 里清掉上一条，顶部切回**字幕**，屏幕停在「听别人说」那页、`未开始`；
2. QuickTime 点录制；
3. 终端里 `python3 tools/cue.py F-zh`（西语、英语界面用 `F-es`），手指放在手机旁边，按回车；倒数 3 秒后 Mac 开始放；
4. 照终端的大字做：**0.3 秒点顶部「面对面」→ 1.2 秒点一下说话条（只开始听，看到 `实时`）→ 服务员说完、5.8 秒按住说话条中间 → Mac 放 Lin 那句（6.0～9.0）→ 9.2 秒松手**。早晚 0.2 秒以内都行；
5. 松手后手机会自己用英语读出来（「正在读出…」），**别碰手机**；读完以后服务员（R2）才开口；
6. 最后一句字幕和翻译出来后再等 3 秒，点说话条旁边的停止；QuickTime 停止，存成 `F-zh-01.mov`；记录表写一行。
7. 如果手机读完晚于 13.9 秒（R2 开口时手机还在读，R2 会丢），告诉 Claude：要把 R2 往后挪、重出 WAV。

**B0（B 版开头「你想做什么？」卡片）**：删了 App 重装，或在调试设置里重置那张卡片；QuickTime 录屏，等卡片出现、点第一行「听别人说」，停。三种界面各一条，不放声音。

**这次的几条规矩**：

- **Lin 的句子（L1、LF）也放**：它们在同一个 WAV 里，从同一个喇叭出来，照实录下来，不跳过、不剪。
- **选哪一条**：照旧取延迟居中的那条，**只按对方的话算**（开会 M2、M3；面对面 R1、R2 的译文落定，再加「松手到开始读」），L 句不算。**不挑最快的。** 每段各挑各的。
- **核一下**：`PULL` 按中文版选定那条定（第 4 节），别的语言那条最后一句（M3、R2）的翻译落定不能晚于 `PULL − 0.4` 秒。5 条都不行，告诉 Claude。
- **L1 认错了字不用重录**（片子里那一刻镜头在 Lin 脸上）。**LF 认错了要重录**（面对面的特写里看得清它，手机读的也是它）。

**哪些情况这一条作废、重录**：屏幕上出现 `重连中…`；弹出任何通知或提示框；手碰到了手机；有人说话、有别的声音；对方的话识别错得离谱（意思错了）。识别有小毛病但意思对，照样留着，**不许在录屏上改字**。

**记录表**（每条一行，存成 `takes/<编号>/notes.md`，或者先写在纸上拍照发给 Claude）：

| 编号 | 时间 | 会话文件夹 | 网络 | 语言栏 | 界面 | 关键词 | 字号 | 作废？为什么 |
|---|---|---|---|---|---|---|---|---|
| M-zh-01 | 10:05 | 20261210-100512 | Wi-Fi | 自动 → 中文 | 中文 | Atlas, Lin | A+ 两下 | |
| F-zh-01 | 10:25 | 20261210-102530 | Wi-Fi | 自动 ↔ 中文 | 中文 | 不填 | A+ 两下 | |
| M-es-01 | 10:45 | 20261210-104510 | Wi-Fi | 自动 → Español | Español | Atlas, Lin | A+ 两下 | |
| F-en-01 | 11:35 | 20261210-113520 | Wi-Fi | 自动 ↔ Español | English | 不填 | A+ 两下 | |

机型、iOS、App 版本不用抄：会话文件夹里的 `info.json` 记着。网络、界面语言、字号 App 不记，要写在这里。

**以后再录**（这次不录）：R-I-*（面试）、R-ML（5 种语言）、R-S / R-K / R-X（开始、关键词页、导出）、R-Lock（锁屏）。

---

## 4. 怎么把文件拿出来

**命名**：`M-zh-01` … `M-zh-05`、`F-zh-01` … `F-zh-05`，`M-es-*`、`F-es-*`、`M-en-*`、`F-en-*` 同样，`B0-zh`、`B0-es`、`B0-en`。录屏、会话文件夹、记录表都用同一个编号。

1. **录屏**：QuickTime 存到 Mac 上 `~/Movies/CatchLine/`，文件名 `M-zh-01.mov`。不用剪、不用压。
2. **会话文件夹**（`info.json` + `mic.wav` + `session.jsonl`，格式见 `manifest-format.md` 第 1 节）：在手机的 `SessionRecordings/<开始时间>/` 里，三种办法任选：
   - **设置页最下面「分享最近一次」→ 隔空投送到 Mac**，收到的是一个 zip，解压就是那个文件夹。只能分享最近一条，所以**录一条传一条**；
   - iPhone「文件」App →「我的 iPhone」→ CatchLine → SessionRecordings → 长按文件夹 → 共享 → 隔空投送；
   - 用线连 Mac：访达 → 左边栏点 iPhone →「文件」→ CatchLine → 把 SessionRecordings 整个拖出来（一次拿全，最省事）。
3. 放进仓库，文件夹改名成 `session`：
   ```
   assets/video/takes/M-zh-01/session/info.json
   assets/video/takes/M-zh-01/session/mic.wav
   assets/video/takes/M-zh-01/session/session.jsonl
   assets/video/takes/M-zh-01/notes.md
   ```
   `F-zh-01`、`M-es-01`、`F-en-01` … 一样放在 `assets/video/takes/<编号>/session/`。
   想当场看延迟：`python3 assets/video/tools/manifest.py assets/video/takes/M-zh-01/session`，同一个文件夹里会生成 `manifest.json`，终端打出三种延迟和每句的字。
   录屏留在 `~/Movies/CatchLine/`，告诉 Claude 在哪就行。`.mov`、`.wav` 不进 git。
4. **都只放本机**，不传网盘、不发外部网站。
5. 跑一下 `zsh assets/video/tools/check_env.sh` 看工具齐不齐，然后告诉 Claude「录完了，在哪」。
6. 文件都拿到、核过数量以后：手机上**关掉「录下这次会话（调试）」**；要清手机上的录音，点设置页的「删除全部录音」。

之后 Claude 做：对时间（`align.py`）、整理 `manifest.json`、按对方的话算延迟挑中间那条；面对面那条再写上界面事件（手机几时开始读、读完从录屏里「正在读出…」出现、消失那两格量；App 的会话文件里没有记）：

```sh
python3 -I tools/cue.py inject takes/F-zh-0N --voice voice/F-zh.wav --speak-start <秒> --speak-end <秒>
```

**选定主版以后跑 `3d/tools/timeline.py` 定 `PULL`、手机读的起止**（在 `assets/video/` 下）：

```sh
python3 -I 3d/tools/timeline.py --take takes/M-zh-0N                                          # 开会
python3 -I 3d/tools/timeline.py --scene restaurant --take takes/F-zh-0N --voice voice/F-zh.wav  # 面对面
```

写进 `3d/timeline.json` 以后是死数，别的语言不改它（-es、-en 只拿来核）。然后抽帧、核对录屏和数据、出三个语言的 A 版：

```sh
TAKE=takes/M-zh-0N TAKE_R=takes/F-zh-0N zsh 3d/tools/preview.sh a zh
TAKE=takes/M-es-0N TAKE_R=takes/F-es-0N zsh 3d/tools/preview.sh a es
TAKE=takes/M-en-0N TAKE_R=takes/F-en-0N zsh 3d/tools/preview.sh a en
```

---

## 5. 大约要多久

| 事 | 时间 |
|---|---|
| 登录 AWS、合成 F 两段和 P1（先决条件 3） | 5 分钟 |
| 摆位、调设置、试录一条；`cue.py --dry` 练两遍 | 15 分钟 |
| M-zh 5 条（每条约 14 秒，加清屏、存文件、记录约 1.5 分钟） | 8 分钟 |
| 换摆位（桌牌、Mac 挪到一米外）、清空关键词、切回字幕、试一条 | 5 分钟 |
| F-zh 5 条（每条约 17 秒，加动手和存文件约 2 分钟） | 10 分钟 |
| 换界面 Español、我的语言 Español，M-es、F-es 各 5 条（含换摆位） | 25 分钟 |
| 换界面 English，M-en、F-en 各 5 条（含换摆位） | 25 分钟 |
| B0 三条（重装或重置卡片） | 10 分钟 |
| 拷文件、放进仓库、核一遍数量（30 条 + 3 条） | 15 分钟 |
| **合计** | **约 2 小时**（不算录制日之前装调试版的 10 分钟） |

作废重录的会多花一点；建议整块时间一次录完，每段中途不挪手机、不改音量。
