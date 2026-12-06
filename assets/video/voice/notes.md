# 示范语音（Amazon Polly 合成）

由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 2026-12-05。

剧本第四版：所有语言版本共用这两个文件，录制日每种语言放的都是同一个 WAV，所以每句的开口、说完在所有语言里一样。第三版的 `M-kiara`、`M-ruth`、`R-danielle` 不再用，已删掉。

**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo=1.25` 加快，再拼成一段：开头、结尾各 0.5 秒空白，句间默认 0.7 秒停顿，L1 前面 3.5 秒、L2 前面 3.2 秒、M4 前面 1.0 秒、R3 前面 1.0 秒（都是加快以后的秒数）。只用这一种办法。

**语速**是量出来的，按人分开：词数 ÷ 说话时间（这个人每句起止之间的秒数加起来，不算停顿和头尾空白）。对外只能写这里量出来的数。

**声音**：Priya = Kiara（en-IN），Sam（女服务员）= Danielle（en-US），Lin = Jasmine（en-SG），都是 generative。Lin 的声音 2026-12-05 负责人定的。

**音量曲线**：`<名字>.envelope.json` 是整条的；`<名字>.envelope-<who>.json` 只有这个人的句子，别人说话时是 0，片子里谁的嘴就跟谁的这一条动。

## `voice/M.wav`（开会（所有语言共用；M4 备用，片子不用））

- 引擎 generative，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；加快：ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM
- 总长 20.63 秒
- priya：Kiara（en-IN），M1、M2、M3、M4，51 词，说话 11.55 秒，**实测语速 265 词/分钟**
- lin：Jasmine（en-SG），L1，6 词，说话 2.18 秒，**实测语速 165 词/分钟**
- 每句时间：`voice/M.json`；音量曲线：`voice/M.envelope.json`、`voice/M.envelope-<who>.json`

| 编号 | 谁 | 声音 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|
| M1 | priya | Kiara | Okay, quick update on Atlas before we run out of time. | 0.5 | 0.500 | 3.130 | 3.280 |
| M2 | priya | Kiara | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 0.7 | 3.829 | 7.649 | 4.790 |
| M3 | priya | Kiara | Lin, can your team get the checkout tests done by then? | 0.7 | 8.350 | 10.800 | 3.060 |
| L1 | lin | Jasmine | Yes, understood. We'll finish by Monday. | 3.5 | 14.300 | 16.480 | 2.730 |
| M4 | priya | Kiara | If that's too tight, tell me today and we'll shift things around. | 1.0 | 17.480 | 20.130 | 3.320 |

## `voice/R.wav`（餐厅（所有语言共用；R3 备用，片子不用））

- 引擎 generative，区域 us-east-1；Polly 输出：ogg_vorbis 24000 Hz，按正常语速（不用 SSML）；加快：ffmpeg atempo=1.25；成品：24000 Hz 单声道 16 位 PCM
- 总长 15.86 秒
- sam：Danielle（en-US），R1、R2、R3，35 词，说话 8.39 秒，**实测语速 250 词/分钟**
- lin：Jasmine（en-SG），L2，5 词，说话 1.57 秒，**实测语速 191 词/分钟**
- 每句时间：`voice/R.json`；音量曲线：`voice/R.envelope.json`、`voice/R.envelope-<who>.json`

| 编号 | 谁 | 声音 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |
|---|---|---|---|---|---|---|---|
| R1 | sam | Danielle | Hi, welcome in! Our specials today are the Baja fish tacos and a mushroom risotto. | 0.5 | 0.500 | 4.850 | 5.440 |
| R2 | sam | Danielle | Both come with soup or salad. Which would you like? | 0.7 | 5.550 | 7.720 | 2.710 |
| L2 | lin | Jasmine | The risotto, please. With salad. | 3.2 | 10.920 | 12.490 | 1.970 |
| R3 | sam | Danielle | And any allergies I should let the kitchen know about? | 1.0 | 13.490 | 15.360 | 2.330 |
