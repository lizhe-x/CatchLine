# 示范语音（Amazon Polly 合成）

由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 2026-12-08。

剧本第五版：开会 `M.wav`（M2 M3 L1）所有语言共用；餐厅·面对面 `F-zh.wav`、`F-es.wav` 只有 LF 那一格（6.0～9.0 秒）的声音不同，其余逐毫秒相同；`P1.wav` 是手机读出来的那句，只给成片音轨用，录制日不放。第四版的 `R.wav` 不再用。

**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo=1.25` 加快（P1 不加速）。只用这一种办法。

**语速**是量出来的，按人分开：词数 ÷ 说话时间。对外只能写这里量出来的数。

**声音**：Priya = Kiara（en-IN），Sam = Danielle（en-US），Lin 说英语 = Jasmine（en-SG），都是 generative；Lin 说中文 = Zhiyu、说西语 = Lupe，手机 = Matthew，B 版旁白 = Wei（zh）、Mia（es）、Ruth（en）：有 generative 用 generative，没有用 neural（每句的 engine 写在 json 里）。B 版的 `F-zh-b.wav`、`F-es-b.wav` = F 再加 Lin 的「Thank you!」（L2）；`N-*.wav` 是旁白（不加速）。

**占位**：json 里 `placeholder: true` 的文件有静音占位的句子（AWS 没登录时 `--placeholder` 出的），只给小样对时间，不能录制、不能进成片。

## `voice/M.wav`（开会（所有语言共用））

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 13.65 秒
- priya：Kiara（en-IN），M2、M3，28 词，说话 6.27 秒，**实测语速 268 词/分钟**
- lin：Jasmine（en-SG），L1，6 词，说话 2.18 秒，**实测语速 165 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| M2 | priya | Kiara | generative | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 0.5 | 0.500 | 4.320 | 4.790 |
| M3 | priya | Kiara | generative | Lin, can your team get the checkout tests done by then? | 0.7 | 5.020 | 7.470 | 3.060 |
| L1 | lin | Jasmine | generative | Yes, understood. We'll finish by Monday. | 3.5 | 10.970 | 13.150 | 2.730 |

## `voice/F-zh.wav`（餐厅·面对面，中文版（Lin 说中文））

- 引擎 generative、neural，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 17.16 秒
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.71
- sam：Danielle（en-US），R1、R2，16 词，说话 3.59 秒，**实测语速 267 词/分钟**
- lin：Zhiyu（cmn-CN），LF-zh，16 词，说话 2.47 秒，**实测语速 389 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | generative | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.230 | 1.660 |
| LF-zh | lin | Zhiyu | neural | 鱼肉塔可，不要香菜，酱汁另外放。 | 2.77 | 6.000 | 8.470 | 3.090 |
| R2 | sam | Danielle | generative | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.660 | 2.830 |

## `voice/F-es.wav`（餐厅·面对面，西语版和英语字版（Lin 说西语））

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 17.16 秒
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.71
- sam：Danielle（en-US），R1、R2，16 词，说话 3.59 秒，**实测语速 267 词/分钟**
- lin：Lupe（es-US），LF-es，10 词，说话 2.66 秒，**实测语速 226 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | generative | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.230 | 1.660 |
| LF-es | lin | Lupe | generative | Tacos de pescado, sin cilantro y con la salsa aparte. | 2.77 | 6.000 | 8.659 | 3.320 |
| R2 | sam | Danielle | generative | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.660 | 2.830 |

## `voice/P1.wav`（手机读出来的那句：只给成片音轨用，录制日不放（真手机在读））

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；P1 不加速，只加手机音色 highpass=f=280,lowpass=f=6500；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 4.21 秒
- phone：Matthew（en-US），P1，9 词，说话 3.21 秒，**实测语速 168 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| P1 | phone | Matthew | generative | Fish tacos, no cilantro, and sauce on the side. | 0.5 | 0.500 | 3.710 | 3.250 |

## `voice/F-zh-b.wav`（B 版餐厅，中文版：F-zh 再加 Lin 的「Thank you!」）

- 引擎 generative、neural，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 20.64 秒
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.71
- sam：Danielle（en-US），R1、R2，16 词，说话 3.59 秒，**实测语速 267 词/分钟**
- lin：Zhiyu（cmn-CN），LF-zh、L2，18 词，说话 2.93 秒，**实测语速 369 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | generative | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.230 | 1.660 |
| LF-zh | lin | Zhiyu | neural | 鱼肉塔可，不要香菜，酱汁另外放。 | 2.77 | 6.000 | 8.470 | 3.090 |
| R2 | sam | Danielle | generative | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.660 | 2.830 |
| L2 | lin | Jasmine | generative | Thank you! | 3.019 | 19.679 | 20.137 | 0.570 |

## `voice/F-es-b.wav`（B 版餐厅，西语版和英语字版：F-es 再加 Lin 的「Thank you!」）

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM；每句从固定的秒数开口（第五版 2.1）
- 总长 20.64 秒
- 录制日的时刻（秒）：tap_mode 0.3，tap_listen 1.2，hold_down 5.8，hold_up 9.2，speak_start 10.5，speak_end 13.71
- sam：Danielle（en-US），R1、R2，16 词，说话 3.59 秒，**实测语速 267 词/分钟**
- lin：Lupe（es-US），LF-es、L2，12 词，说话 3.12 秒，**实测语速 231 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | generative | Hi there! Are you ready to order? | 1.9 | 1.900 | 3.230 | 1.660 |
| LF-es | lin | Lupe | generative | Tacos de pescado, sin cilantro y con la salsa aparte. | 2.77 | 6.000 | 8.659 | 3.320 |
| R2 | sam | Danielle | generative | You got it! No cilantro, sauce on the side. | 5.4 | 14.400 | 16.660 | 2.830 |
| L2 | lin | Jasmine | generative | Thank you! | 3.019 | 19.679 | 20.137 | 0.570 |

## `voice/N-zh.wav`（B 版旁白（中文），不加速）

- 引擎 soniox，区域 us-east-1；合成输出：Soniox tts-rt-v2，wav 24000 Hz；旁白不加速；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 27.75 秒
- narrator：Wei（zh），N1-zh、N2-zh、N3-zh、N4-zh、N5-zh、N6-zh、N7-zh、N8-zh，61 词，说话 21.85 秒，**实测语速 168 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| N1-zh | narrator | Wei | soniox | 英文会议跟不上？把 iPhone 立在屏幕前。 | 0.5 | 0.500 | 3.980 | 3.480 |
| N2-zh | narrator | Wei | soniox | 她问了什么，看中文就明白。 | 0.7 | 4.680 | 6.610 | 1.930 |
| N3-zh | narrator | Wei | soniox | 和外国人当面说话？切到面对面。 | 0.7 | 7.310 | 10.430 | 3.120 |
| N4-zh | narrator | Wei | soniox | 按住，用自己的语言说。 | 0.7 | 11.130 | 12.940 | 1.810 |
| N5-zh | narrator | Wei | soniox | 对方的回答，变成你的字幕。 | 0.7 | 13.640 | 16.340 | 2.700 |
| N6-zh | narrator | Wei | soniox | 对方不用装 App，直接说就行。 | 0.7 | 17.040 | 19.180 | 2.140 |
| N7-zh | narrator | Wei | soniox | 60 种语言，自动认出来。 | 0.7 | 19.880 | 22.510 | 2.630 |
| N8-zh | narrator | Wei | soniox | CatchLine，iPhone 上的实时翻译。每一句，都跟得上。 | 0.7 | 23.210 | 27.250 | 4.040 |

## `voice/N-es.wav`（B 版旁白（西语），不加速）

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；旁白不加速；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 32.99 秒
- narrator：Mia（es-MX），N1-es、N2-es、N3-es、N4-es、N5-es、N6-es、N7-es、N8-es，70 词，说话 27.09 秒，**实测语速 155 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| N1-es | narrator | Mia | generative | ¿Te pierdes en las reuniones en inglés? Pon tu iPhone frente a la pantalla. | 0.5 | 0.500 | 4.910 | 4.410 |
| N2-es | narrator | Mia | generative | Lo que te preguntó, ahí mismo, en tu idioma. | 0.7 | 5.610 | 8.710 | 3.100 |
| N3-es | narrator | Mia | generative | ¿Hablas con alguien en persona? Cambia a Cara a cara. | 0.7 | 9.410 | 12.990 | 3.580 |
| N4-es | narrator | Mia | generative | Mantén pulsado y habla en tu idioma. | 0.7 | 13.690 | 15.930 | 2.240 |
| N5-es | narrator | Mia | generative | Su respuesta aparece en tu idioma. | 0.7 | 16.630 | 18.580 | 1.950 |
| N6-es | narrator | Mia | generative | La otra persona no necesita la app. Solo habla. | 0.7 | 19.280 | 22.890 | 3.610 |
| N7-es | narrator | Mia | generative | Sesenta idiomas. Los reconoce automáticamente. | 0.7 | 23.590 | 27.240 | 3.650 |
| N8-es | narrator | Mia | generative | CatchLine. Traducción en vivo en tu iPhone. Catch every line. | 0.7 | 27.940 | 32.490 | 4.550 |

## `voice/N-en.wav`（B 版旁白（英语），不加速）

- 引擎 generative，区域 us-east-1；合成输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；旁白不加速；成品：24000 Hz 单声道 16 位 PCM；一句接一句（开头、结尾各 0.5 秒）
- 总长 30.29 秒
- narrator：Ruth（en-US），N1-en、N2-en、N3-en、N4-en、N5-en、N6-en、N7-en、N8-en，69 词，说话 24.39 秒，**实测语速 170 词/分钟**

| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|---|
| N1-en | narrator | Ruth | generative | Can't keep up in an English meeting? Stand your iPhone by the screen. | 0.5 | 0.500 | 4.260 | 3.760 |
| N2-en | narrator | Ruth | generative | What she asked is right there, in your language. | 0.7 | 4.960 | 8.210 | 3.250 |
| N3-en | narrator | Ruth | generative | Talking with someone in person? Switch to Face to Face. | 0.7 | 8.910 | 12.310 | 3.400 |
| N4-en | narrator | Ruth | generative | Hold and speak your own language. | 0.7 | 13.010 | 14.940 | 1.930 |
| N5-en | narrator | Ruth | generative | Their reply appears in your language. | 0.7 | 15.640 | 17.700 | 2.060 |
| N6-en | narrator | Ruth | generative | They don't need the app. They just talk. | 0.7 | 18.400 | 20.690 | 2.290 |
| N7-en | narrator | Ruth | generative | Sixty languages. It recognizes them on its own. | 0.7 | 21.390 | 24.610 | 3.220 |
| N8-en | narrator | Ruth | generative | CatchLine. Live translation on your iPhone. Catch every line. | 0.7 | 25.310 | 29.790 | 4.480 |
