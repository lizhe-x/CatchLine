# 会话录制和 manifest.json 的格式

2026-12-05 写，照剧本（PR #15 `docs/marketing/video/script.md`）第 6 节「网页演示」。两边按这份对齐：

- **App 那边**（调试版「录下这次会话」开关，另一个 PR）：每次会话存出第 1 节的两个文件。
- **片子这边**（本目录）：`tools/manifest.py` 把它们整理成第 2 节的 `manifest.json`；片子（`kit/`）和以后首页的网页演示只认 `manifest.json`。

改格式要两边一起改，并把 `version` 加 1。

---

## 1. App 调试版存出来的（每次会话一个文件夹）

```
<会话文件夹>/
  mic.wav          App 发给识别服务的那一路声音，原样
  session.jsonl    一行一个 JSON
```

只在调试版里有，不进上架版本；文件只存在手机本地，用 AirDrop 或 Finder 拿到 Mac（见 `recording-day.md`）。

### 1.1 同一个钟（最要紧的一条）

所有毫秒数都在**同一个钟**上，叫「会话的钟」：

- **第 0 毫秒 = `mic.wav` 第一个样本被麦克风录下的那一刻。**
- `mic.wav` 从头到尾连续，中间不丢、不补、不重复；它的第 n 个样本就在会话的钟的 `n / 16000 × 1000` 毫秒。
- 识别服务返回的每个词的 `start_ms`、`end_ms` 是这个词在发出去的声音里的位置，所以天然就在这个钟上（前提是一次会话只开一条识别连接，见 1.4）。
- `recv_ms` = App 收到这条结果的时刻 − 第 0 毫秒，用单调时钟算（`ContinuousClock` / `mach_absolute_time` / `ProcessInfo.systemUptime`），**不要用墙上时间 `Date()`**（会被网络校时拨动）。

这样「这个词说完以后过了多久出现在屏幕上」直接就是 `recv_ms − end_ms`，不用对两台设备的表。

如果 App 在连上识别服务之前先把声音攒着、连上后一口气发出去，第 0 毫秒仍然是**录下**第一个样本的时刻，不是发出去的时刻。

### 1.2 `mic.wav`

- 16 kHz、单声道、16 位整数 PCM（和 App 发给 Soniox 的格式一样：`AudioCapture.swift` 的 `StreamAudioFormat`），标准 WAV 头。
- 内容就是发给识别服务的字节，不做降噪、不改音量。

### 1.3 `session.jsonl`

第一行是 `start`，之后每收到一条识别结果写一行 `result`，按收到的先后写。

**`start`**（第一行，必须有）：

```json
{"type":"start","version":1,
 "started_at":"2026-12-12T10:03:11Z",
 "device":"iPhone16,2","ios":"18.6","app_version":"1.0.2","app_build":"57",
 "network":"wifi",
 "source_lang":"en","target_lang":"zh","ui_lang":"zh-Hans",
 "keywords":["Atlas","Lin"],
 "audio":{"file":"mic.wav","sample_rate":16000,"channels":1,"format":"pcm_s16le"}}
```

| 字段 | 是什么 | 必须 |
|---|---|---|
| `version` | 这份格式的版本，现在是 1 | 是 |
| `started_at` | 第 0 毫秒的墙上时间（ISO 8601，UTC），只用来记录 | 是 |
| `device` | 机型标识（`utsname.machine`，例如 `iPhone16,2`） | 是 |
| `ios`、`app_version`、`app_build` | iOS 版本、App 版本号和构建号 | 是 |
| `network` | `wifi` / `cellular` / `unknown`（`NWPathMonitor` 当时的结果） | 尽量 |
| `source_lang`、`target_lang` | 听的语言、翻译成的语言（App 里的代码，例如 `en`、`zh`、`es`） | 是 |
| `ui_lang` | App 界面当时用的语言（例如 `zh-Hans`、`en`） | 是 |
| `keywords` | 设置里「关键词」当时填的内容，拆成数组 | 是 |
| `audio` | 声音文件名和格式 | 是 |

**不要写进去的**：匿名 ID、账号、设备序列号、任何能认出这台手机或这个人的东西（片子和网页演示会公开用到这份数据的一部分）。

**`result`**（每收到一条识别结果一行）：

```json
{"type":"result","recv_ms":3220,
 "tokens":[{"text":"Morning,","start_ms":1900,"end_ms":2380,"confidence":0.97,"is_final":false,"language":"en","translation_status":"original"}]}
```

| 字段 | 是什么 | 必须 |
|---|---|---|
| `recv_ms` | 收到这条结果的时刻（会话的钟，整数毫秒） | 是 |
| `tokens` | 识别服务发回来的 `tokens` 数组，**原样存**，一个字段都不删不改（包括 `<end>`、`<fin>` 这类控制词，和 `translation_status` 为 `translation` / `none` 的词）。没有 `tokens` 的结果（比如只有 `finished`）也写一行，`tokens` 写 `[]` | 是 |
| `raw` | 想多存的话，可以把这条结果里 `tokens` 以外的字段放这里（例如 `final_audio_proc_ms`、`total_audio_proc_ms`） | 否 |

**可选的 `ui`**（有更好，没有也能做）：App 把这一条结果交给界面的时刻。

```json
{"type":"ui","ms":3236,"event":"applied","rows":1}
```

`ms` 是会话的钟；`event` 现在只有 `applied`（Transcript 应用完这条结果、界面即将重画）；`rows` 是那一刻的行数。用来估「收到结果到画上屏幕」差多少，网页演示要用。

**结束**：会话停下时可以写一行 `{"type":"stop","ms":…}`，不写也行。

### 1.4 一次会话只能有一条识别连接

`start_ms`、`end_ms` 是相对于一条识别连接的声音算的。如果录制中途断线重连（屏幕上出现 `Reconnecting…` / `重连中…`），新连接的词时间又从 0 算，和 `mic.wav` 对不上。**这一条作废重录**；App 那边可以在重连时写一行 `{"type":"reconnect","ms":…}`，整理工具看到就拒收。

---

## 2. `manifest.json`（片子和网页演示唯一的时间依据）

由 `tools/manifest.py` 生成，放 `takes/<编号>/manifest.json`（编号例如 `M-zh-03` = 英→中会议段第 3 条）。

```json
{"version":1,
 "meta":{...},
 "audio":{"file":"../../voice/M.wav","offset_ms":1200,"duration_ms":21430,"envelope":"envelope.json"},
 "screen":{"dir":"screen","fps":30,"offset_ms":-850,"frames":812,"pattern":"f%05d.jpg"},
 "display_lag_ms":40,
 "messages":[{"recv_ms":3220,"tokens":[...]}, ...],
 "sentences":[{...}, ...]}
```

| 字段 | 是什么 |
|---|---|
| `meta` | `start` 那一行的 `started_at`、`device`、`ios`、`app_version`、`app_build`、`network`、`source_lang`、`target_lang`、`ui_lang`、`keywords`，加上 `take`（第几条）、`takes`（一共录了几条）、`rank`（按翻译落定延迟排第几，用中间那条）、`placeholder`（造出来的数据为 `true`，片子每帧会写「占位，非真实速度」，真实录制为 `false`） |
| `audio.file` | 干净的示范语音（片子音轨、网页演示播的那一个），路径相对 manifest 所在目录 |
| `audio.offset_ms` | 示范语音的第 0 毫秒在会话的钟里是第几毫秒：**会话的钟 = 示范语音里的位置 + offset_ms**。由 `tools/align.py` 拿 `mic.wav` 和示范语音比对音量曲线算出（精度 10 毫秒） |
| `audio.duration_ms` | 示范语音多长 |
| `audio.envelope` | 音量曲线文件（`tools/envelope.py` 生成：`{"hz":60,"values":[0～1, …]}`，每 1/60 秒一个值），嘴和声波按它动。两个语言对共用一份 |
| `screen`（有录屏才有） | 录屏抽出的帧（`tools/frames.sh`，每秒 30 张）放在 `dir` 里；`offset_ms` 是第 0 张在会话的钟里是第几毫秒。片子里第几张 = `round((会话毫秒 − offset_ms) / 1000 × fps)` |
| `display_lag_ms`（可选） | 录屏上字出现的时刻比 `recv_ms` 晚多少（拿录屏核对 3 个点量出来）。超过 100 毫秒时网页演示统一加上这个差 |
| `messages` | 每条 `result`：`recv_ms` 和 `tokens`（原样），按 `recv_ms` 排好 |
| `sentences` | 每一句整理好的时间，见下表 |
| `ui`（可选） | `session.jsonl` 里的 `ui` 行原样 |

**录屏的 `screen.offset_ms` 怎么定**：录屏和会话不是同一台机器的钟。用录屏里能认出的事件对：第一条带字的结果画上屏幕的那一帧 ≈ 第一条有字的 `recv_ms` + `display_lag_ms`；再用第二、三句各核一次（剧本第 5 节第 9 步：每句三个点，差超过 2 帧就返工）。没有 `ui` 行时 `display_lag_ms` 先按 0 算。

### 2.1 `sentences`

一「句」是 App 屏幕上的一行（一段英文加它下面的翻译），分行规则照 App 自己的（`Transcript.swift`；`kit/replay.js` 和 `tools/manifest.py` 是同一套逻辑）。Soniox 的分句不一定和台词 M1～M5 一一对上；对不上的那条就不选，或者换台词重录。

```json
{"line":"M2","speech_start_ms":6205,"speech_end_ms":8540,
 "first_word_ms":6940,
 "source_events":[{"ms":6940,"final":"","live":"We're"},{"ms":7300,"final":"","live":"We're moving"},…],
 "source_final_ms":9220,
 "target_events":[{"ms":9700,"final":"我们把它从周五改到下周三。","live":""}],
 "target_first_ms":9700,"target_done_ms":9700,
 "source":"We're moving it from Friday to next Wednesday.","target":"我们把它从周五改到下周三。",
 "latency_ms":{"first_word":464,"source_final":680,"target_done":1160}}
```

| 字段 | 是什么 |
|---|---|
| `line` | 台词编号（`--lines M1,M2,…` 按先后标上） |
| `speech_start_ms`、`speech_end_ms` | 这句开始说、说完的时刻（这一行定稿原文的第一个词的 `start_ms`、最后一个词的 `end_ms`） |
| `first_word_ms` | 屏幕上第一次出现这一行的字的时刻（`recv_ms`） |
| `source_events` | 英文每次变化的时刻和当时的字：`final` 定稿的（深色）、`live` 还没定的（浅色） |
| `source_final_ms` | 英文整句定稿（不再有浅色字）的时刻 |
| `target_events` | 翻译每次变化的时刻和当时的字 |
| `target_first_ms`、`target_done_ms` | 翻译第一个字出现、最后一次变化（落定）的时刻 |
| `source`、`target` | 最后的英文和翻译 |
| `latency_ms` | 三个延迟：第一个词（`first_word_ms` − 第一个词的 `end_ms`）、英文定稿（`source_final_ms − speech_end_ms`）、翻译落定（`target_done_ms − speech_end_ms`）。5 条都算，按翻译落定排序，用中间那条，抄进 `takes/<编号>/notes.md` |

所有 `*_ms` 都是会话的钟。片子里镜头什么时候换、时间条怎么画，全从这些数算出来，不手调（`scenes/a-home.html`）。

---

## 3. 从录完到出片

```
手机：会话文件夹（mic.wav + session.jsonl）  ──AirDrop──>  assets/video/takes/M-zh-03/session/
Mac：QuickTime 录屏 M-zh-03.mov            ──────────────>  zsh tools/frames.sh M-zh-03.mov takes/M-zh-03
示范语音 voice/M.wav                        ──────────────>  python3 -I tools/envelope.py voice/M.wav takes/M-zh-03/envelope.json

python3 -I tools/manifest.py takes/M-zh-03/session --audio voice/M.wav --out takes/M-zh-03/manifest.json \
    --screen-dir screen --screen-offset-ms <对出来的数> --take 3 --takes 5 --rank 3
zsh tools/film.sh takes/M-zh-03 zh out/a-en-zh.mp4
```

（命令在 `assets/video/` 下跑时路径照写；在仓库根目录跑时前面加 `assets/video/`。）

`tools/sample_take.py` 造的占位数据走的是同一条路（造一份 `session.jsonl` 和 `mic.wav`，再跑 `envelope.py`、`manifest.py`、`align.py`），可以拿它当例子看每个文件长什么样：`python3 -I assets/video/tools/sample_take.py` 后看 `assets/video/takes/sample-en-zh/`。
