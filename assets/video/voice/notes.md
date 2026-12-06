# 示范语音（Amazon Polly 合成）

由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 2026-12-05。

**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo=1.25` 加快，再拼成一段：开头、结尾各 0.5 秒空白，句间 0.7 秒停顿（都是加快以后的秒数）。只用这一种办法。

**语速**是量出来的：词数 ÷ 说话时间（每句起止之间的秒数加起来，不算句间停顿和头尾空白）。对外只能写这里量出来的数。括号里是把句间停顿也算进去的数，只供参考。

## `voice/M-kiara.wav`（英→中 会议）

- 声音：Kiara（en-IN），引擎 generative，区域 us-east-1
- Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；加快：ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM
- 总长 14.65 秒；51 词，说话 11.55 秒
- **实测语速 265 词/分钟**（含句间停顿 224）
- 每句时间：`voice/M-kiara.json`；音量曲线：`voice/M-kiara.envelope.json`

| 编号 | 原文 | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|
| M1 | Okay, quick update on Atlas before we run out of time. | 0.500 | 3.130 | 3.280 |
| M2 | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 3.829 | 7.649 | 4.790 |
| M3 | Lin, can your team get the checkout tests done by then? | 8.350 | 10.800 | 3.060 |
| M4 | If that's too tight, tell me today and we'll shift things around. | 11.499 | 14.149 | 3.320 |

## `voice/M-ruth.wav`（英→西 会议）

- 声音：Ruth（en-US），引擎 generative，区域 us-east-1
- Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；加快：ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM
- 总长 14.39 秒；51 词，说话 11.29 秒
- **实测语速 271 词/分钟**（含句间停顿 228）
- 每句时间：`voice/M-ruth.json`；音量曲线：`voice/M-ruth.envelope.json`

| 编号 | 原文 | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|
| M1 | Okay, quick update on Atlas before we run out of time. | 0.500 | 3.025 | 3.150 |
| M2 | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 3.725 | 7.625 | 4.870 |
| M3 | Mateo, can your team get the checkout tests done by then? | 8.325 | 10.665 | 2.920 |
| M4 | If that's too tight, tell me today and we'll shift things around. | 11.365 | 13.895 | 3.150 |

## `voice/R-matthew.wav`（两版的餐厅）

- 声音：Matthew（en-US），引擎 generative，区域 us-east-1
- Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；加快：ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM
- 总长 10.13 秒；35 词，说话 7.73 秒
- **实测语速 272 词/分钟**（含句间停顿 230）
- 每句时间：`voice/R-matthew.json`；音量曲线：`voice/R-matthew.envelope.json`

| 编号 | 原文 | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|
| R1 | Hi, welcome in! Our specials today are the Baja fish tacos and a mushroom risotto. | 0.500 | 4.559 | 5.070 |
| R2 | Both come with soup or salad. Which would you like? | 5.259 | 7.249 | 2.480 |
| R3 | And any allergies I should let the kitchen know about? | 7.949 | 9.629 | 2.100 |
