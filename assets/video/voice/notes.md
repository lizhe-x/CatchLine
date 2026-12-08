# 示范语音（Amazon Polly 合成）

由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 2026-12-08。

剧本第五版：开会 `M.wav`（M2 M3 L1）所有语言共用；餐厅·面对面 `F-zh.wav`、`F-es.wav` 只有 LF 那一格（6.0～9.0 秒）的声音不同，其余逐毫秒相同；`P1.wav` 是手机读出来的那句，只给成片音轨用，录制日不放。第四版的 `R.wav` 不再用。

**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo=1.25` 加快（P1 不加速）。只用这一种办法。

**语速**是量出来的，按人分开：词数 ÷ 说话时间。对外只能写这里量出来的数。

**声音**：Priya = Kiara（en-IN），Sam = Danielle（en-US），Lin 说英语 = Jasmine（en-SG），都是 generative；Lin 说中文 = Zhiyu、说西语 = Lupe，手机 = Matthew：有 generative 用 generative，没有用 neural（每句的 engine 写在 json 里）。

**占位**：json 里 `placeholder: true` 的文件有静音占位的句子（AWS 没登录时 `--placeholder` 出的），只给小样对时间，不能录制、不能进成片。

## `voice/M.wav`（开会（所有语言共用））

- 引擎 generative，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 13.65 秒
- priya：Kiara（en-IN），M2、M3，28 词，说话 6.27 秒，**实测语速 268 词/分钟**
- lin：Jasmine（en-SG），L1，6 词，说话 2.18 秒，**实测语速 165 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| M2 | priya | Kiara | generative | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 0.5 | 0.500 | 4.320 | 4.790 |
| M3 | priya | Kiara | generative | Lin, can your team get the checkout tests done by then? | 0.7 | 5.020 | 7.470 | 3.060 |
| L1 | lin | Jasmine | generative | Yes, understood. We'll finish by Monday. | 3.5 | 10.970 | 13.150 | 2.730 |

## `voice/F-zh.wav`（餐厅·面对面，中文版（Lin 说中文））

- 引擎 placeholder，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 16.90 秒；**占位：R1、LF-zh、R2 是静音**
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.6
- sam：Danielle（en-US），R1、R2，16 词，说话 3.70 秒，**实测语速 260 词/分钟**
- lin：Zhiyu（cmn-CN），LF-zh，16 词，说话 2.80 秒，**实测语速 343 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | placeholder | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.600 | — |
| LF-zh | lin | Zhiyu | placeholder | 鱼肉塔可，不要香菜，酱汁另外放。 | 2.4 | 6.000 | 8.800 | — |
| R2 | sam | Danielle | placeholder | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.400 | — |

## `voice/F-es.wav`（餐厅·面对面，西语版和英语字版（Lin 说西语））

- 引擎 placeholder，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 16.90 秒；**占位：R1、LF-es、R2 是静音**
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.6
- sam：Danielle（en-US），R1、R2，16 词，说话 3.70 秒，**实测语速 260 词/分钟**
- lin：Lupe（es-US），LF-es，10 词，说话 2.80 秒，**实测语速 214 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | placeholder | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.600 | — |
| LF-es | lin | Lupe | placeholder | Tacos de pescado, sin cilantro y con la salsa aparte. | 2.4 | 6.000 | 8.800 | — |
| R2 | sam | Danielle | placeholder | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.400 | — |

## `voice/P1.wav`（手机读出来的那句：只给成片音轨用，录制日不放（真手机在读））

- 引擎 placeholder，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；P1 不加速，只加手机音色 highpass=f=280,lowpass=f=6500；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 4.10 秒；**占位：P1 是静音**
- phone：Matthew（en-US），P1，9 词，说话 3.10 秒，**实测语速 174 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| P1 | phone | Matthew | placeholder | Fish tacos, no cilantro, and sauce on the side. | 0.5 | 0.500 | 3.600 | — |
