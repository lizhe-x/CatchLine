# 会话录制和 manifest.json 的格式

照剧本（PR #15 `docs/marketing/video/script.md`）第 6 节「网页演示」。**以 App 调试版「录下这次会话」开关真正存出来的东西为准**（PR #21，`ios/Catchline/Debug/SessionRecorder.swift`），这份文档照它写：

- **App 那边**：每次会话存出第 1 节的一个文件夹（`info.json`、`mic.wav`、`session.jsonl`）。
- **整理**：`tools/manifest.py` 把文件夹整理成第 2 节的 `manifest.json`，测试在 `tools/test_manifest.py`。
- **片子这边**（`kit/`）和以后首页的网页演示**只认 `manifest.json`**，不直接读 `session.jsonl`。

改格式要三处一起改（`SessionRecorder.swift`、`manifest.py`、`kit/`），并把对应的 `version` 加 1。

---

## 1. App 调试版存出来的（每次会话一个文件夹）

```
Documents/SessionRecordings/<yyyyMMdd-HHmmss>/
  info.json        机型、系统、App 版本、钟的说明
  mic.wav          App 从麦克风收到的声音，发给 Soniox 的就是这一路，原样
  session.jsonl    一行一个 JSON，按时间先后
```

只在 Debug 构建里有（全部代码在 `#if DEBUG` 里，上架版本没有），文件只存在手机本地。怎么拿到 Mac 见 `recording-day.md` 第 4 节。

### 1.1 同一个钟（最要紧的一条）

`session.jsonl` 里每一行都有 `t_ms`：**从这次会话开始算起的毫秒数**，取自系统单调时钟（`DispatchTime.uptimeNanoseconds`，不受网络校时影响），保留一位小数。声音、识别连接、识别结果全在这一个钟上：

- 声音通过 `audio` 行对上：每一块声音到达 App 的时刻 + 它在 `mic.wav` 里从第几个采样开始；
- Soniox 自己的词时间（`start_ms`、`end_ms`，从这条连接发出的第一个字节算起）通过 `stream_audio` 行对上：这条连接的声音从 `mic.wav` 第几个采样开始。断线重连后新连接从 0 重新算，也靠它换算，**重连的那一条不用作废**。

### 1.2 `info.json`

```json
{"format":"catchline-session-recording","version":1,
 "started_at":"2026-12-10T14:30:05.123+08:00",
 "clock":"t_ms = milliseconds since session start, monotonic host clock (DispatchTime.uptimeNanoseconds)",
 "audio":{"file":"mic.wav","sample_rate":16000,"channels":1,"encoding":"pcm_s16le","note":"…"},
 "device_model":"iPhone17,3","system":"iOS 26.1","app_version":"1.0.2","app_build":"57",
 "build_configuration":"Debug","audio_file_input":null}
```

`audio_file_input` 只在模拟器用文件当声音输入时有值。**不记**匿名 ID、账号、设备序列号。也**不记**网络（Wi-Fi / 蜂窝）和 App 界面语言：这两项整理时手填（`manifest.py --network`、`--ui-lang`）。

`tools/sample_take.py` 造的占位数据会多一个 `"placeholder": true`，真机录的没有这个键。

### 1.3 `mic.wav`

16 kHz、单声道、16 位整数 PCM，标准 WAV 头。App 收到的每一块声音都按顺序写进去，**包括静音时没发给 Soniox 的部分**，所以文件是连续的。它是降到 16 kHz 以后的声音，不是麦克风原始的 48 kHz，不拿来当片子的音轨（片子用干净的示范语音 `M.wav`）。

### 1.4 `session.jsonl`

一行一个 JSON，键按字母排序。按 `type` 分：

| `type` | 其他字段 | 什么时候写 |
|---|---|---|
| `start` | `t_ms`（= 0）、`wall`（墙上时间，只用来记录） | 第一行 |
| `audio_first` | `t_ms` | 第一块声音到达 |
| `audio` | `t_ms`、`sample`（这块在 `mic.wav` 里从第几个采样开始）、`frames`（多少个采样，约 1600 = 100 毫秒） | 每一块声音到达。`t_ms` 是这块到 App 的时刻，它最后一个采样就在这之前录下 |
| `stream_open` | `t_ms`、`stream`（第几条连接，从 1 数）、`config`（发给 Soniox 的配置，API key 已去掉：`model`、`language_hints`、`translation.target_language`、`context.terms` 等） | 每开一条识别连接 |
| `stream_audio` | `t_ms`、`stream`、`stream_ms`（这条连接已经发了多少毫秒的声音）、`sample`（接下来发的是 `mic.wav` 第几个采样） | 一条连接开始发声音，或者发的声音在 `mic.wav` 里跳了一段 |
| `stream_audio_unmatched` | `t_ms`、`stream`、`stream_ms`、`frames` | 发出去的一块在 `mic.wav` 里没找到（不该出现；`manifest.py` 会报警告） |
| `message` | `t_ms`（收到的时刻）、`stream`、`response`（Soniox 发回的整条结果，**原样**：`tokens` 里原文和译文、中间结果和定稿、`<end>` / `<fin>` 都在，另有 `finished`、`final_audio_proc_ms` 等） | 每收到一条结果。按停止以后 Soniox 还会补发最后一句的定稿，这些也记 |
| `stop` | `t_ms` | 用户点停止 |

例子（节选）：

```json
{"t_ms":0.0,"type":"start","wall":"2026-12-10T14:30:05.123+08:00"}
{"t_ms":180.0,"type":"audio_first"}
{"frames":1600,"sample":0,"t_ms":180.0,"type":"audio"}
{"config":{"language_hints":["en"],"model":"stt-rt-v5","translation":{"target_language":"zh","type":"one_way"},…},"stream":1,"t_ms":340.0,"type":"stream_open"}
{"sample":0,"stream":1,"stream_ms":0.0,"t_ms":340.4,"type":"stream_audio"}
{"response":{"tokens":[{"text":"Morning,","start_ms":1900,"end_ms":2380,"is_final":false,"language":"en","translation_status":"original"}]},"stream":1,"t_ms":3300.0,"type":"message"}
{"t_ms":22820.0,"type":"stop"}
```

---

## 2. `manifest.json`（片子和网页演示唯一的时间依据）

```
python3 assets/video/tools/manifest.py <会话文件夹> [-o manifest.json]
    [--audio voice/M.wav [--offset-ms N]] [--envelope envelope.json] [--lines M1,M2,M3,M4,M5]
    [--screen-dir screen --screen-fps 30 --screen-offset-ms N] [--display-lag-ms N]
    [--take 3 --takes 5 --rank 3] [--network wifi] [--ui-lang zh-Hans] [--placeholder]
```

不带任何选项也能跑（录完当场看延迟用）；出片用的那份要带 `--audio`、`--lines`，有录屏再带 `--screen-*`。放在 `takes/<编号>/manifest.json`（编号例如 `M-zh-03` = 英→中会议段第 3 条）。

### 2.1 钟

**manifest 里所有 `*_ms` 的第 0 毫秒 = `mic.wav` 的第一个采样。** 所以 `recv_ms − end_ms` 直接就是「这个词说完以后多久到了 App」。

- `session.jsonl` 的 `t_ms` 减去 `clock.session_t_ms_of_zero` 就是 manifest 的钟。`mic.wav` 第一个采样在 `t_ms` 上的位置由 `audio` 行定：每块的到达时刻减去这块的长度，前后约 2 秒里取最早的那块作基准。
- 声音中途断过（来电、换耳机）时 `mic.wav` 是接着写的，但钟上有一段空白；`clock.audio_runs` 记每一段从 `mic.wav` 第几个采样开始、在钟上是第几毫秒。
- Soniox 的词时间按 `stream_audio` 换到 `mic.wav` 的采样，再换到这个钟上。
- `recv_ms` 是 App **收到**结果的时刻，屏幕画出来还要晚一两帧（剧本 6.1）；拿录屏量出来的差写进 `display_lag_ms`。

### 2.2 顶层

```json
{"format":"catchline-video-manifest","version":1,
 "meta":{…}, "clock":{…}, "audio":{…}, "events":{…}, "summary":{…},
 "messages":[…], "sentences":[…],
 "screen":{…}, "display_lag_ms":40}
```

| 字段 | 是什么 |
|---|---|
| `meta` | 见 2.3 |
| `clock` | `zero`、`unit`、`note`（说明文字），`session_t_ms_of_zero`（`mic.wav` 第一个采样在 `t_ms` 上是多少），`audio_runs` |
| `audio` | 见 2.4 |
| `events` | `session_start_ms`（会话开始，通常是个小负数）、`first_audio_ms`、`stop_ms`、`streams`（每条连接 `{stream, open_ms}`）、`unmatched_audio_chunks` |
| `summary` | 三种延迟各自的 `median`、`min`、`max`（毫秒） |
| `messages` | 每条 `message`，按 `recv_ms` 排好：`{recv_ms, stream, tokens, finished?, error_code?}`。`tokens` 是 Soniox 原样的，只是 `start_ms`、`end_ms` 换到了 manifest 的钟上，原来的值留在 `stream_start_ms`、`stream_end_ms` |
| `sentences` | 见 2.5 |
| `screen`（有录屏才有） | `{dir, fps, offset_ms, frames, pattern}`：录屏抽出的帧（`tools/frames.sh`，每秒 30 张）放在 `dir` 里（相对 manifest），`offset_ms` 是第 0 张在 manifest 的钟上是第几毫秒。片子里第几张 = `round((毫秒 − offset_ms) / 1000 × fps)` |
| `display_lag_ms`（可选） | 录屏上字出现比 `recv_ms` 晚多少（拿录屏核对 3 个点量出来）。超过 100 毫秒时网页演示统一加上这个差 |

### 2.3 `meta`

| 字段 | 从哪来 |
|---|---|
| `recording` | 会话文件夹名（`yyyyMMdd-HHmmss`） |
| `recorded_at`、`device_model`、`system`、`app_version`、`app_build`、`audio_file_input` | `info.json` |
| `source_languages`、`target_language`、`terms`、`model` | 第一条连接的 `config`（`language_hints`、`translation.target_language`、`context.terms`、`model`） |
| `network` | `--network`（`wifi` / `cellular`），App 不记 |
| `ui_lang` | `--ui-lang`（`zh-Hans`、`en`…），App 不记。片子的占位手机画面用它挑界面文字；没填就按翻译语言猜（中文 → `zh-Hans`，其他 → `en`） |
| `take`、`takes_total`、`take_rank` | `--take`、`--takes`、`--rank`：第几条、一共录了几条、按翻译落定延迟排第几（用中间那条） |
| `placeholder` | `--placeholder` 或 `info.json` 里有 `"placeholder": true`：造出来的数据，片子每一帧写「占位，非真实速度」，不出「真机实录，未加速」角标 |

### 2.4 `audio`

| 字段 | 是什么 |
|---|---|
| `file` | 干净的示范语音（`--audio`，片子音轨、网页演示播的那一个），路径相对 manifest 所在目录 |
| `offset_ms` | 示范语音的第 0 毫秒在 manifest 的钟上是第几毫秒：**manifest 的钟 = 示范语音里的位置 + offset_ms** |
| `offset_from` | `align.py`（没给 `--offset-ms` 时，拿 `mic.wav` 和示范语音比对音量曲线，精度 10 毫秒）或 `--offset-ms`（手给的 `mic.wav` 里的位置） |
| `align_corr` | `align.py` 的相关系数，低于 0.6 说明没对上，要人听一下 |
| `duration_ms` | 示范语音多长 |
| `envelope` | 音量曲线文件（`tools/envelope.py` 生成：`{"hz":60,"values":[0～1, …]}`），嘴和声波按它动。两个语言对共用一份 |
| `mic_file`、`mic_duration_ms` | `mic.wav` 和它的长度 |

没带 `--audio` 时 `file`、`offset_ms` 是 `null`，片子出不了，但延迟照样算。

### 2.5 `sentences`

一「句」是 App 屏幕上的一行（一段原文加它下面的翻译），分行规则照 App 自己的（`Transcript.swift` 和 `CaptionScreen.swift`；`manifest.py` 的 Python 版和 `kit/replay.js` 是同一套，`test_manifest.py` 拿仓库里两份真实的 Soniox 会话和 `TranscriptTests.swift` 的期望核对，并核对两边每一刻屏幕上的字一样）。Soniox 的分句不一定和台词 M1～M5 一一对上；对不上的那条就不选，或者换台词重录。

```json
{"id":2,"line":"M2","source":"We're moving it from Friday to next Wednesday.","target":"我们把它从周五改到下周三。",
 "speech_start_ms":6205.0,"speech_end_ms":8540.0,
 "first_word_ms":6979.0,"source_final_ms":9242.0,"target_first_ms":9639.0,"target_done_ms":9833.0,
 "latency":{"first_word_ms":503.0,"source_final_ms":702.0,"target_done_ms":1293.0},
 "words":[{"text":" We're","start_ms":6205.0,"end_ms":6476.0,"final_ms":7427.0,"language":"en","translated":true},…],
 "target_pieces":[{"text":"我们把它从","recv_ms":9639.0},…],
 "source_events":[{"t_ms":6979.0,"final":"","live":"We're"},…],
 "target_events":[{"t_ms":9639.0,"final":"我们把它从","live":""},…]}
```

| 字段 | 是什么 |
|---|---|
| `id` | App 里这一行的编号 |
| `line` | 台词编号（`--lines M1,M2,…` 按先后标在有说话时间的句子上；没给就是 `null`，片子按先后取） |
| `source`、`target` | 最后的原文和翻译 |
| `speech_start_ms`、`speech_end_ms` | 这句开始说、说完（这一行第一个词的 `start_ms`、最后一个词的 `end_ms`，Soniox 的词时间，约 ±70 毫秒） |
| `first_word_ms` | 屏幕上第一次出现这一行的字（含浅色） |
| `source_final_ms` | 原文最后一个词定稿 |
| `target_first_ms`、`target_done_ms` | 翻译第一次出现（含浅色）、最后一段译文到达 |
| `latency` | 三个延迟：`first_word_ms`（`first_word_ms` − 第一个词的 `end_ms`）、`source_final_ms`（`source_final_ms − speech_end_ms`）、`target_done_ms`（`target_done_ms − speech_end_ms`） |
| `words` | 每个原文词：起止时间、定稿时刻 `final_ms`、语言、要不要翻译 |
| `target_pieces` | 每段译文收到的时刻 |
| `source_events`、`target_events` | 原文、翻译每次变化的时刻 `t_ms` 和当时的字：`final` 定稿的（深色）、`live` 还没定的（浅色） |

片子用到的是 `line`、`speech_start_ms`、`speech_end_ms`、`first_word_ms`、`source_final_ms`、`target_first_ms`、`target_done_ms`（`kit/lanes.js`、`scenes/a-home.html`），手机占位画面和网页演示用 `messages` 逐条重放（`kit/replay.js`）。镜头什么时候换、时间条怎么画，全从这些数算出来，不手调。

---

## 3. 从录完到出片

```
手机：SessionRecordings/<时间>/（info.json + mic.wav + session.jsonl） ──隔空投送 / 访达──>  assets/video/takes/M-zh-03/session/
Mac：QuickTime 录屏 M-zh-03.mov            ──────────────>  zsh tools/frames.sh M-zh-03.mov takes/M-zh-03
示范语音 voice/M.wav                        ──────────────>  python3 -I tools/envelope.py voice/M.wav takes/M-zh-03/envelope.json

python3 -I tools/manifest.py takes/M-zh-03/session -o takes/M-zh-03/manifest.json --audio voice/M.wav \
    --lines M1,M2,M3,M4,M5 --network wifi --ui-lang zh-Hans \
    --screen-dir screen --screen-offset-ms <对出来的数> --take 3 --takes 5 --rank 3
zsh tools/film.sh takes/M-zh-03 zh out/a-en-zh.mp4
```

（命令在 `assets/video/` 下跑时路径照写；在仓库根目录跑时前面加 `assets/video/`。）

**录屏的 `--screen-offset-ms` 怎么定**：录屏和会话不是同一台机器的钟。用录屏里能认出的事件对：第一条带字的结果画上屏幕的那一帧 ≈ 那条的 `recv_ms` + `display_lag_ms`；再用第二、三句各核一次（剧本第 5 节第 9 步：每句三个点，差超过 2 帧就返工）。`display_lag_ms` 没量之前先按 0 算。

`tools/sample_take.py` 造的占位数据走的是同一条路：造一个和 App 存出来一模一样的会话文件夹，再跑 `envelope.py`、`manifest.py`（`align.py` 自己找 offset）。可以拿它当例子看每个文件长什么样：`python3 -I assets/video/tools/sample_take.py` 后看 `assets/video/takes/sample-en-zh/`。
