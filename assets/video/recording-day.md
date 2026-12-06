# 录制日清单（给负责人照着做）

照剧本第四版（`docs/marketing/video/script-v4.md`）第 7 节写。**这次录四段：先英→中（开会 M-zh、餐厅 R-zh），再英→西（开会 M-es、餐厅 R-es），各 5 条，一共约 1.5 小时。** 负责人 2026-12-06 定所有语言版都做：中文版用 M-zh、R-zh；西语版、英语版用同一对 M-es、R-es（三维画面一样，只换画面上的字）。面试、5 种语言、功能镜头这些还是以后再录（见第 3 节最后）。

示范语音已经合成好了，不用找人念。你要做的只有一件事：**用真 iPhone 录屏，同时让 App 存下会话文件**。录完把文件放好告诉 Claude，后面的对时间、定 `PULL`、渲染都是 Claude 做。

---

## 0. 开始之前要有的

**先决条件：录制用的 iPhone 16 上的 App 调试版有「录下这次会话（调试）」开关（PR #21），而且你已经在这台 iPhone 16 上试过一次**：打开开关，录一小段，在「文件」App 里看得到 `SessionRecordings/<开始时间>/`，里面有 `info.json`、`mic.wav`、`session.jsonl`。没试过不要开录。

**先决条件 2：字幕列表要先改成「最新一句永远在最上面」。** 片子是照这个样子做的（负责人 2026-12-06 定：片子保持，App 之后改）。2026-12-06 的 App（`ios/Catchline/Views/CaptionScreen.swift`）还是旧的在上、最新的在下面、自动滚到底。录制用的那个版本没改好之前不要开录，否则实录和片子里的手机特写对不上。

| 要有的 | 谁准备 | 没有会怎样 |
|---|---|---|
| App 调试版装在 iPhone 16 上，带上面那个开关 | 你用 Xcode 装（约 10 分钟，做法见 2.1） | 只能靠录屏逐帧找时刻，Claude 那边多费半天 |
| 示范语音 `voice/M.wav`、`voice/R.wav`（见第 1 节） | 已经有了 | — |
| Pro 账号（免费每天 3 分钟不够：四段各 5 条，加试录） | 你 | 录到一半没时间 |
| 一台 Mac（放示范语音、QuickTime 录屏），一根 iPhone 数据线 | 你 | — |
| 开会：一个小手机支架（放在 Mac 键盘区上沿）。餐厅：一个小桌牌（手机斜靠着它） | 你 | 摆位和片子对不上 |
| 一个安静的房间，一张桌子 | 你 | 底噪会被识别成字 |

---

## 1. 示范语音（已经合成好）

用 Amazon Polly generative 合成，再用 ffmpeg 加快到 **1.25 倍**。所有语言版本共用这两个文件，每种语言录的时候放的都是同一个 WAV。

| 文件 | 里面是 | 声音 |
|---|---|---|
| `assets/video/voice/M.wav`（约 20.6 秒） | M1 M2 M3 L1 M4 | Priya = Kiara；L1（Lin）= Jasmine |
| `assets/video/voice/R.wav`（约 15.9 秒） | R1 R2 L2 R3 | Sam = Danielle；L2（Lin）= Jasmine |

每句的原话、起止秒数见 `voice/notes.md`。M4、R3 片子里不用，照样放完。

- **重新生成**：在仓库根目录 `python3 assets/video/tools/tts.py`（要 aws 命令行 profile `catchline` 和 ffmpeg）。每句都在缓存（`assets/video/out/tts-cache/`）里，重跑基本不花钱。`.wav` 不进 git，换一台 Mac 就跑一遍。
- **怎么放**：Mac 用**自己的喇叭外放**，系统音量开到**最大**，整天不动。终端里 `afplay assets/video/voice/M.wav`（不弹窗、没有提示音）。**不戴耳机**、不接外置音箱。
- **不再用的文件**：`voice/M-kiara.*`、`voice/M-ruth.*`、`voice/R-danielle.*`（第三版的，已删掉；看到旧的就别用）。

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
- **App 的界面语言**（iPhone 设置 → CatchLine → 语言）：**M-zh、R-zh 用简体中文；M-es、R-es 用 English**（换语言 App 会重开，换完再检查一遍下面几项）。
- **App 里**：
  - 已经同意过首次的隐私说明（「同意并开始」那个框），录的时候不能弹出来；
  - 「听」选 **English**，不要选自动识别；
  - 「翻译成」：**M-zh、R-zh 选简体中文；M-es、R-es 选 Spanish（西班牙语）**；
  - 设置 → 关键词：**M-zh、M-es 填 `Atlas, Lin`；R-zh、R-es 清空，什么都不填**；
  - **字号：开始前点两下 `A+`，每段 5 条都用这个字号，写进记录表**（换界面语言 App 重开以后看一眼字号还在不在，不在就再点两下）。调大后三句话一屏放不下、往上滚，没关系，这是真实样子；
  - 新的一句总在屏幕最上面，这是 App 本来的样子，不用管；
  - 每条录之前先把上一条的字清掉（点「新会话」→「清空并开始」，或者重开 App），屏幕从 `未开始`（英文界面是 `Ready`）开始。
- 录屏里**不能露出**：匿名 ID（设置页底部那串）、通知、别的 App。

### 2.2 Mac 和摆位

- iPhone 用**数据线**接 Mac。QuickTime Player → 文件 → 新建影片录制 → 录制按钮旁的小箭头，「摄像头」选你的 iPhone（画面会变成手机屏幕）。
- Mac 也开勿扰，关掉会响的东西。音量最大（第 1 节），整天不动。
- **M-zh、M-es（开会）**：手机立在**小支架上，放在 Mac 键盘区最上沿、屏幕前面、略偏右**，往后仰约 10 度，朝你转一点。**不挡 Mac 的摄像头，不压键盘。** 用胶带在 Mac 上标好位置，5 条不挪。
- **R-zh、R-es（餐厅）**：手机**斜靠在桌上的小桌牌上**，Mac 的喇叭在**一米外**。用胶带在桌上标好手机和 Mac 的位置，5 条不挪。

---

## 3. 录哪几段

按这个顺序录四段（英→中两段录完，再把摆位换回开会，录英→西两段）：

| 顺序 | 编号 | 放什么 | 条数 | 界面 / 翻译 | 关键词 |
|---|---|---|---|---|---|
| 1 | **M-zh** | `voice/M.wav`，一口气放完 | **5 条** | 中文界面 / 英→简体中文 | `Atlas, Lin` |
| 2 | **R-zh** | `voice/R.wav`，一口气放完 | **5 条** | 中文界面 / 英→简体中文 | 不填 |
| 3 | **M-es** | `voice/M.wav`，一口气放完 | **5 条** | 英文界面（English）/ 英→西班牙语 | `Atlas, Lin` |
| 4 | **R-es** | `voice/R.wav`，一口气放完 | **5 条** | 英文界面（English）/ 英→西班牙语 | 不填 |

每条都存：QuickTime 录屏 + 会话文件夹。

**每一条的做法**：

1. App 里清掉上一条，屏幕停在 `未开始`；
2. QuickTime 点录制；
3. App 里点 `开始`，等出现 `实时` 和「正在听…开始说话吧」（英文界面：`Start`，等出现 `Live` 和 `Listening… start talking`）；
4. 等 2 秒，在 Mac 上 `afplay` 放示范语音；**手别碰手机**；
5. 声音放完、最后一句翻译出来后再等 3 秒，点 `停止`（`Stop`）；
6. QuickTime 停止，存成 `M-zh-01.mov` 这样的名字（编号见第 4 节）；
7. 在记录表里写一行，**连同会话文件夹的名字**（开始那一刻的时间，例如 `20261210-143005`）。

**一条录音 = 从点开始到点停止**，App 每条存成一个文件夹，文件夹名就是开始的时间。按停止以后 Soniox 还会补发最后一句的定稿，所以**等最后一句字幕和翻译都出来了再开始下一条**。

**这次的几条规矩**：

- **Lin 的两句（L1、L2）也放**：它们在同一个 WAV 里，从同一个喇叭出来，照实录下来，不跳过、不剪。
- **选哪一条**：取延迟居中的那条，**只按对方的话算**（开会 M1～M3，餐厅 R1～R2），L 句不算。**不挑最快的。** 英→中、英→西各挑各的。
- **英→西还要核一下**：`PULL` 按英→中选定那条定（第 4 节），英→西那条最后一句（M3、R2）的翻译落定不能晚于 `PULL − 0.4` 秒。5 条都不行，告诉 Claude。
- **L 句认错了字不用重录**（片子里那一刻镜头在 Lin 脸上，看不清手机）。
- **翻译落定比说完晚 1.7 秒或更多**（看 `manifest.py` 打出来的延迟），告诉 Claude：L1、L2 前面的停顿要加长，重出 WAV 再录。

**哪些情况这一条作废、重录**：屏幕上出现 `重连中…`；弹出任何通知或提示框；手碰到了手机；有人说话、有别的声音；对方的话识别错得离谱（意思错了）。识别有小毛病但意思对，照样留着，**不许在录屏上改字**。

**记录表**（每条一行，存成 `takes/<编号>/notes.md`，或者先写在纸上拍照发给 Claude）：

| 编号 | 时间 | 会话文件夹 | 网络 | 听 → 翻译 | 界面 | 关键词 | 字号 | 作废？为什么 |
|---|---|---|---|---|---|---|---|---|
| M-zh-01 | 10:05 | 20261210-100512 | Wi-Fi | en → zh | 中文 | Atlas, Lin | A+ 两下 | |
| R-zh-01 | 10:25 | 20261210-102530 | Wi-Fi | en → zh | 中文 | 不填 | A+ 两下 | |
| M-es-01 | 10:45 | 20261210-104510 | Wi-Fi | en → es | English | Atlas, Lin | A+ 两下 | |
| R-es-01 | 11:05 | 20261210-110520 | Wi-Fi | en → es | English | 不填 | A+ 两下 | |

机型、iOS、App 版本不用抄：会话文件夹里的 `info.json` 记着。网络、界面语言、字号 App 不记，要写在这里。

**以后再录**（这次不录）：R-I-*（面试）、R-ML（5 种语言）、R-S / R-K / R-X（开始、关键词页、导出）、R-Lock（锁屏）。那时同一个 `M.wav`、`R.wav`，只改翻译语言和界面语言。

---

## 4. 怎么把文件拿出来

**命名**：`M-zh-01` … `M-zh-05`、`R-zh-01` … `R-zh-05`、`M-es-01` … `M-es-05`、`R-es-01` … `R-es-05`。录屏、会话文件夹、记录表都用同一个编号。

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
   `R-zh-01`、`M-es-01`、`R-es-01` … 一样放在 `assets/video/takes/<编号>/session/`。
   想当场看延迟：`python3 assets/video/tools/manifest.py assets/video/takes/M-zh-01/session`，同一个文件夹里会生成 `manifest.json`，终端打出三种延迟和每句的字。
   录屏留在 `~/Movies/CatchLine/`，告诉 Claude 在哪就行。`.mov`、`.wav` 不进 git。
4. **都只放本机**，不传网盘、不发外部网站。
5. 跑一下 `zsh assets/video/tools/check_env.sh` 看工具齐不齐，然后告诉 Claude「录完了，在哪」。
6. 文件都拿到、核过数量以后：手机上**关掉「录下这次会话（调试）」**；要清手机上的录音，点设置页的「删除全部录音」。

之后 Claude 做：对时间（`align.py`）、整理 `manifest.json`、按对方的话算延迟挑中间那条；**选定主版以后跑 `3d/tools/timeline.py` 定 `PULL`**（在 `assets/video/` 下）：

```sh
python3 -I 3d/tools/timeline.py --take takes/M-zh-0N                                       # 开会
python3 -I 3d/tools/timeline.py --scene restaurant --take takes/R-zh-0N --voice voice/R.wav  # 餐厅
```

写进 `3d/timeline.json` 以后是死数，别的语言不改它（M-es、R-es 只拿来核，不跑 `timeline.py`）。然后抽帧、核对录屏和数据、出三个语言的 A 版：

```sh
TAKE=takes/M-zh-0N TAKE_R=takes/R-zh-0N zsh 3d/tools/preview.sh a zh             # 中文版
TAKE=takes/M-es-0N TAKE_R=takes/R-es-0N zsh 3d/tools/preview.sh a es             # 西语版（重渲 m_talk、r_talk）
TAKE=takes/M-es-0N TAKE_R=takes/R-es-0N ONLY=- zsh 3d/tools/preview.sh a en      # 英语版（同一份三维，只换字）
```

---

## 5. 大约要多久

| 事 | 时间 |
|---|---|
| 摆位、调设置、试录一条 | 10 分钟 |
| M-zh 5 条（每条约 21 秒，加清屏、存文件、记录约 1.5 分钟） | 10 分钟 |
| 换摆位（桌牌、Mac 挪到一米外）、清空关键词、试一条 | 5 分钟 |
| R-zh 5 条（每条约 16 秒） | 10 分钟 |
| 换回开会摆位；App 界面换 English、翻译换 Spanish、关键词填回 `Atlas, Lin`、看字号；试一条 | 10 分钟 |
| M-es 5 条 | 10 分钟 |
| 换餐厅摆位、清空关键词、试一条 | 5 分钟 |
| R-es 5 条 | 10 分钟 |
| 拷文件、放进仓库、核一遍数量（20 条） | 15 分钟 |
| **合计** | **约 1.5 小时**（不算录制日之前装调试版的 10 分钟） |

作废重录的会多花一点；建议整块时间一次录完，每段中途不挪手机、不改音量。
