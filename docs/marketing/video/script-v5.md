# CatchLine 宣传片剧本 第五版：两个模式，两场戏；面对面是重头

2026-12-08 写。只写**和第四版不一样的地方**；没提到的照第四版（`origin/main:docs/marketing/video/script-v4.md`）：人物 Lin / Priya / Sam 的样子、软陶质感、Blender 代码流程、机位名（全景、看屏幕、看手机、拉回、看脸、越肩、侧面双人）、推拉各一次直线移动、Polly generative + `atempo=1.25`、片子的钟 = 语音文件的钟、切镜头不切时间。

依据：面对面的行为照 `docs/face-to-face/requirements.md`（2.0.1）和 `Localizable.xcstrings` 里的原文；画面上的字照 `origin/promo/f2f-launch`（PR #54）的首页和面对面页。

**现阶段手机屏幕是网页画的占位**：不出「真机实录」角标，不写任何速度说法；下面所有「约几秒」都是排片用的估计，不是对外的数。

---

## 1. 这一版讲什么

**Lin 一天里用了 App 的两个模式。开会时她只需要听懂：手机立在屏幕前，Priya 的每一句变成字幕、翻成她的语言，手机不出声，她自己用简单的英语答。到了餐厅，她要说一句用英语说不清的话（不要香菜、酱汁另放）：她在顶部切到「面对面」，按住说话条用自己的语言说，松手，手机用英语读给服务员听；服务员照常回答，回答变成她看得懂的字幕。** 片子就是首页那两句话：「对方说的每句话变成字幕，翻成中文。和外国人面对面说话？它双向翻译，还能把你的话读给对方听。」

和第四版比，改了四处：

| # | 改什么 | 为什么 |
|---|---|---|
| 1 | **餐厅整场改成面对面的一来一回**（不另加第三场） | ① 第四版两场 37 秒，再加一场完整的双向对话至少 14 秒，过 45 秒；② 「单向看懂服务员」和面对面都是「和面前的陌生人说话」，留两场是重复，而且首页第 4 张卡片现在就把这个场合交给面对面；③ 场景、Sam、桌子全部复用，不用新人物；④ 两场戏正好对上 App 第一屏「你想做什么？」的两行：听别人说 / 和面前的人对话 |
| 2 | **开会去掉 M1，只留 M2、M3、L1** | 省出约 3.3 秒给面对面；M2 + M3 + 回答本身是完整的一件事。`Atlas` 关键词在 A 版本来也没露出 |
| 3 | **手机上的字幕样子照 2.0.1**：译文大字在上，原文灰色小字在下；译文没到时大字位置是浅色「…」；顶部多了「字幕｜面对面」切换；语言栏左边是对方、右边是我，显示「自动」 | App 改了（F2F-03，2026-12-08）。「自动」对应首页第三条「不用先选语言」 |
| 4 | **Lin 在餐厅说的是自己的语言**（中文版说中文，西语版和英语字版说西语）；气泡多一种：**手机的气泡** | 面对面的定义就是各说各的语言。静音看时，「她的气泡是中文 → 手机的气泡是英文 → 服务员点头」就是整个功能 |

**「你想做什么？」卡片 A 版不单独拍**（要多 2.6 秒），它的两行标题用作两场戏的章节标签（见 2.3）；B 版开头拍（第 2.4 节）。

红线的新说法（照首页 FAQ）：字幕模式不出声、从不提示答案（开会一场演的就是这个）；面对面读出来的是**她自己按住时说的话**，不是 App 替她想的话。

---

## 2. 分镜

### 2.1 台词和声音

**开会** `voice/M.wav`（所有语言共用）

| 编号 | 谁 | Polly 声音 | 原话 | 约几秒 | 前面停 |
|---|---|---|---|---|---|
| M2 | Priya | Kiara（en-IN） | We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 3.8（实测） | 开头 0.5 |
| M3 | Priya | Kiara | Lin, can your team get the checkout tests done by then? | 2.5（实测） | 0.7 |
| L1 | Lin | Jasmine（en-SG） | Yes, understood. We'll finish by Monday. | 2.2（实测） | 3.5 |

M1、M4 不进 WAV（缓存还在，要恢复不花钱）。

**餐厅** `voice/F-zh.wav`、`voice/F-es.wav`（两个文件只有 LF 那一格里的声音不同，其余逐毫秒相同）

| 编号 | 谁 | Polly 声音 | 原话 | 约几秒 | WAV 里的位置（估） |
|---|---|---|---|---|---|
| — | — | — | （空白：切模式、点一下说话条） | — | 0–1.9 |
| R1 | Sam | Danielle（en-US） | Hi there! Are you ready to order? | 1.7 | 1.9–3.6 |
| LF-zh | Lin | Zhiyu（cmn-CN）※ | 鱼肉塔可，不要香菜，酱汁另外放。 | ≤3.0 | 固定格 6.0–9.0 |
| LF-es | Lin | Lupe（es-US）或 Mia（es-MX）※ | Tacos de pescado, sin cilantro y con la salsa aparte. | ≤3.0 | 同一格 6.0–9.0 |
| P1 | **手机** | 不在 WAV 里（录制日是真手机在读） | Fish tacos, no cilantro, and sauce on the side.（预期译文，以 App 实际输出为准） | 约 3.1，不加速 | 约 10.5–13.6 |
| R2 | Sam | Danielle | You got it! No cilantro, sauce on the side. | 2.0 | 14.4–16.4 |

- **固定格**：LF 不管哪种语言都从 6.0 开始，最晚 9.0 说完，短了后面补静音。所以 R2 的开口、镜头的切点在所有语言里一样，「片子的钟 = 语音文件的钟」不破。
- R1 够长（26 个字母）：面对面的「自动」要一句至少 12 个字母才认定对方的语言。
- R2 复述了一遍「不放香菜、酱汁另放」：静音的观众从字幕上能看出对方**听对了**。
- R2 必须在手机读完之后才开口（读的时候麦克风收到的声音会丢掉）。14.4 是估的；第一条实录出来，若手机读完晚于 13.9，把 R2 往后挪，重出 WAV。
- ※ Zhiyu、Lupe/Mia 有没有 generative 引擎我这次没查成（AWS 登录过期）。开工先跑 `aws polly describe-voices --engine generative --language-code cmn-CN`（和 `es-US`、`es-MX`）。没有就看第 5 节第 2 问。
- LF 照旧规矩 1.25 倍；P1 是手机读的，不是示范语音，**不加速**。

### 2.2 A 版（首页静音循环，估 41 秒，9 个镜头）

`a` = 那场戏 WAV 的第 0 秒。开会 `a` = 片子 1.6；餐厅 `a` = 片子 17.0。

| 镜头 | 片子的秒 | 场景 / 文件 | 镜头运动 | 画面 | 台词 | 字 |
|---|---|---|---|---|---|---|
| A1 | 0–1.6 | 开会 `m_open` | 全景，慢推 | Lin 在书桌前开视频会议，手机立在屏幕前。Priya 在格子里点头 | 无 | 章 1，T1 |
| A2 | 1.6–12.2 | 开会 `m_talk` | 看屏幕 1.5 秒 → 推 1.0 → 看手机 7.0（慢推近 8%）→ 拉 0.9 → 拉回 0.2 | 2.1 Priya 开口，格子亮，Lin 的头转向手机。推到手机时 M2 说到一半，字正在出。M2、M3 的译文在特写里落定（约 7.3、10.5）。拉出来时 Lin 点头，头转回屏幕 | M2 M3 | T2 T3 T4 |
| A3 | 12.2–15.4 | 开会 `m_turn` | 看脸，不动 | Lin 看着 Priya，吸气，说 L1（12.6–14.8），笑。手机背对镜头，**没有声波、没有气泡从手机出来** | L1 | 气泡 L1，T8 |
| A4 | 15.4–17.0 | 餐厅 `r_open` | 全景，慢推 | 靠窗卡座。Sam 拿着本子走到桌边。Lin 放下菜单，手伸向斜靠在桌牌上的手机 | 无 | 章 2，T5 |
| A5 | 17.0–27.5 | 餐厅 `r_talk`（前段） | 切到**看手机**，停留期间慢推近 8% | Lin 的食指从画面下沿进来：17.3 点顶部「面对面」；18.2 点一下说话条；Sam 在后面虚着，18.9–20.6 嘴在动；22.8 手指**按住**说话条，条变色缩一点；23.0–26.0 Lin 说 LF；26.2 松手 | R1，LF | T6 T7 |
| A6 | 27.5–31.4 | 餐厅 `r_say`（侧面双人机位） | 不动 | **重头镜头。** 手机在读：手机顶上冒出手机的气泡，英文一个词一个词出；手机到 Sam 之间两三道小声波弧。Sam 身子前倾、侧耳听，读完点头。Lin 看着 Sam，嘴闭着 | P1 | 手机气泡，T9 |
| A7 | 31.4–36.3 | 餐厅 `r_talk`（后段） | 越肩 0.8 秒 → 推 0.9 → 看手机 2.3 → 拉 0.9 回越肩 | 31.4 Sam 开口说 R2，一只手比一下「没问题」。推到手机时她的回答正在出，译文落定（约 34.8）。拉出来时 Lin 抬头 | R2 | T10 |
| A8 | 36.3–37.5 | 餐厅 `r_reply`（侧面双人） | 不动 | Lin 笑着点头，Sam 低头在本子上写 | 无 | — |
| A9 | 37.5–40.9 | 片尾（二维） | — | 第 3 节，淡回 A1 | 无 | E |

- 估算：开会 15.4 秒，餐厅 22.1 秒，片尾 3.4 秒，**合计约 41 秒**，离 45 秒留 4 秒给真实的等待（松手到出声、译文落定）。超了先砍 A8，再把 A1、A4 各收 0.3 秒；不砍台词。
- A5 里 Lin 不在画面里（只有手指），这段她的嘴不用做；LF 的气泡不出，观众从手机上看她的话（小字原文一个词一个词长出来）。
- A6 的声波弧是二维叠加层里的三道细弧线，从手机指向 Sam，只在 P1 期间有。不是第四版删掉的那种躺在桌上的圈。
- 音轨：M2 M3 L1 / R1 LF P1 R2，访客点开声音才听到。P1 用什么声音见第 5 节第 2 问。

### 2.3 手机屏幕上逐行显示什么

**规矩（两场都一样，照 2.0.1）**：最新一句在最上面；要翻译的话，**译文是大字，原文是下面的灰色小字**；译文没到时大字位置是浅色「…」。顶部从上到下：切换条 → 状态行（圆点、状态、计时、`A−` `A+`、设置）→ 语言栏（左对方、右我）。语言栏的确切写法以 `LanguagePairDisplay` 的输出为准。

三种界面：中文版 = 中文界面、我的语言中文；西语版 = 西语界面、我的语言西语；英语字版 = 英文界面、我的语言西语（照第四版的做法，译文和西语版相同）。

**开会（A2，字幕模式）**

| 位置 | 中文版 | 西语版 | 英语字版 |
|---|---|---|---|
| 切换条 | **字幕**｜面对面 | **Subtítulos**｜Cara a cara | **Captions**｜Face to Face |
| 状态行 | ● 实时 00:00:0x | ● En vivo | ● Live |
| 语言栏 | 自动 → 中文 | Automático → Español | Auto → Español |
| 底部 | 停止 | Detener | Stop |
| M3 行（上，后出） | 大：Lin，你的团队能在那之前完成结账测试吗？<br>小：Lin, can your team get the checkout tests done by then? | 大：Lin, ¿tu equipo puede terminar las pruebas de pago para entonces?<br>小：同左英文 | 同西语版 |
| M2 行（下，先出） | 大：我们把上线从周五提前到周三，所以所有测试必须在周一前完成。<br>小：We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday. | 大：Vamos a adelantar el lanzamiento del viernes al miércoles, así que todas las pruebas tienen que terminar el lunes.<br>小：同左英文 | 同西语版 |

译文是占位写的，正式以 App 实际输出为准，不改字。

**餐厅（A5、A7，面对面）**，按时间顺序（餐厅 WAV 的钟）：

| 时刻 | 发生什么 | 中文版屏幕 | 西语版 | 英语字版 |
|---|---|---|---|---|
| 0.0 | 刚拿起来，还在字幕模式、没在听 | 切换条 **字幕**｜面对面；空白区：「听别人说」「会议、课堂、视频、通话。只显示字幕和翻译，手机不出声。」「点「开始」就会开始听。」；底部「开始」 | **Subtítulos**｜Cara a cara；「Escuchar a otros」「Reuniones, clases, videos, llamadas. Solo muestra subtítulos y traducción; el teléfono no emite sonido.」「Toca Empezar para comenzar a escuchar.」；Empezar | **Captions**｜Face to Face；"Listen to others" / "Meetings, classes, videos, calls. Shows captions and translation only; the phone stays silent." / "Tap Start to begin listening."；Start |
| 0.3 | 手指点「面对面」 | 切换条 字幕｜**面对面**；语言栏 自动 ↔ 中文；空白区：「和面前的人对话」「你们各说各的语言。按住说话，手机替你读给对方听。」「按住下方的条说话，或点一下开始听。」；底部整条说话条（喇叭筒图标）：**按住说话** / 或点一下，先听对方说 | Subtítulos｜**Cara a cara**；Automático ↔ Español；「Hablar con alguien frente a ti」「Cada uno habla su idioma. Mantén pulsado para hablar y el teléfono se lo lee en voz alta.」「Mantén pulsada la barra de abajo y habla, o tócala para empezar a escuchar.」；**Mantén y habla** / o toca para solo escuchar | Captions｜**Face to Face**；Auto ↔ Español；"Talk with someone in front of you" / "You each speak your own language. Hold to speak, and the phone reads it aloud to them." / "Hold the bar below and speak, or tap it to start listening."；**Hold and Speak** / or tap to just listen |
| 1.2 | 点一下说话条：只开始听 | 状态行 未开始 → 连接中… → ● 实时（西语 En vivo，英文 Live）；空白区最后一行换成「说话时按住下方的条，松手就会读出来。对方的回答会显示在这里。」；说话条：按住说话 / 松手后读给对方听；旁边出现停止按钮 | 「Mantén pulsada la barra mientras hablas para que se lea en voz alta. Sus respuestas aparecen aquí.」；Mantén y habla / Suelta para decirlo en voz alta | "Hold the bar while you speak to have it read aloud. Their replies appear here."；Hold and Speak / Release to say it aloud |
| 1.9–约 5.0 | Sam 说 R1，空白区消失，出第一行 | 大：… → 你好！可以点餐了吗？<br>小：Hi there! Are you ready to order? | 大：¡Hola! ¿Ya quieren pedir?<br>小：同英文 | 同西语版 |
| 约 5.0 | 认出对方的语言 | 语言栏 **自动 · 英语** ↔ 中文；说话条第二行变成「松手后用英语读给对方」 | Automático · inglés ↔ Español；Suelta para decirlo en voz alta en inglés | Auto · English ↔ Español；Release to say it aloud in English |
| 5.8 | 手指按住 | 说话条变色：**正在听…** / 松手读出英语 | **Escuchando…** / Suelta para decirlo en inglés | **Listening…** / Release to say it in English |
| 6.0–9.0 | Lin 说 LF，最上面出她的行 | 大：…<br>小：鱼肉塔可，不要香菜，酱汁另外放。（一个词一个词长出来） | 小：Tacos de pescado, sin cilantro y con la salsa aparte. | 同西语版 |
| 9.2 | 松手 | 说话条：转圈 + **正在准备…** | **Preparando…** | **Preparing…** |
| 约 10.4 | 译文到 | 她那行的大字：Fish tacos, no cilantro, and sauce on the side. 行右边两个按钮：喇叭、全屏 | 同（大字是英文） | 同 |
| 约 10.5–13.6 | 手机读出来（A6，侧面，屏幕看不清） | 说话条：**正在读出…**；那行的喇叭变成停止图标 | **Diciéndolo en voz alta…** | **Saying It Aloud…** |
| 14.4–约 17.8 | Sam 说 R2，最上面出新行（A7 推到手机时正在出） | 大：… → 没问题！不放香菜，酱汁另放。<br>小：You got it! No cilantro, sauce on the side.<br>说话条回到：按住说话 / 松手后用英语读给对方 | 大：¡Claro! Sin cilantro y con la salsa aparte.<br>小：同英文 | 同西语版 |

A7 特写里从上到下能看到三行：Sam 的回答、Lin 那句（带喇叭和全屏按钮）、Sam 的问候。一屏就是一段完整的对话。

### 2.4 画面上的字（左上角；章节标签是字上面的小标签）

| 编号 | 什么时候 | 中文 | English | Español（草稿，待母语者看） |
|---|---|---|---|---|
| 章 1 | A1–A3 | 字幕 · 听别人说 | Captions · Listen to others | Subtítulos · Escuchar a otros |
| T1 | A1 | 英文会议，手机立在屏幕前。 | In an English meeting, stand your iPhone in front of the screen. | En una reunión en inglés, pon tu iPhone delante de la pantalla. |
| T2（改） | 开始推 → M3 开口 | 对方说的每一句，都变成字幕，翻成你的语言。 | What she says shows up as captions, translated into your language. | Lo que dice aparece como subtítulos, traducido a tu idioma. |
| T3（改） | M2 译文落定 → M3 说到一半 | 译文是大字，原文是下面的小字。 | The translation in large text, the original in small text underneath. | La traducción en letra grande, el original en pequeño debajo. |
| T4 | M3 说完 → 开始拉 | 问到你了。你看懂了。 | Your turn. You caught the question. | Te toca. Entendiste la pregunta. |
| T8（改） | A3 | 手机不出声。回答，你自己来。 | The phone stays silent. You answer yourself. | El teléfono no emite sonido. Respondes tú. |
| 章 2 | A4–A8 | 面对面 · 和面前的人对话 | Face to Face · Talk with someone in front of you | Cara a cara · Hablar con alguien frente a ti |
| T5（改） | A4 到点完「面对面」 | 和说别的语言的人对话？在顶部切到面对面。 | Talking with someone in another language? Switch to Face to Face at the top. | ¿Vas a hablar con alguien en otro idioma? Cambia a Cara a cara arriba. |
| T6（改） | R1 译文落定 → 按住 | 各说各的语言。对方直接说，你看字幕。 | Each of you speaks your own language. They just talk; you read. | Cada uno habla su idioma. La otra persona solo habla; tú lees. |
| T7（改） | 按住 → A5 结束 | 按住说话条，说完松手。 | Hold the bar, speak and let go. | Mantén pulsada la barra, habla y suelta. |
| T9（新） | A6 | iPhone 用对方的语言读出来。 | Your iPhone says it in their language. | Tu iPhone lo dice en su idioma. |
| T10（新） | A7 | 对方的回答，显示成你的字幕。 | Their reply appears as captions in yours. | Su respuesta aparece como subtítulos en el tuyo. |
| 气泡 L1 | A3，指向 Lin 的嘴 | `Yes, understood. We'll finish by Monday.`（所有版本英文） | 同 | 同 |
| **手机气泡 P1（新）** | A6，尖角指向手机，带一个小喇叭图标 | `Fish tacos, no cilantro, and sauce on the side.`（所有版本英文） | 同 | 同 |

- T5、T7、T9、T10 是首页那句「在顶部切到面对面，按住说话条，说完松手，iPhone 就用对方的语言读出来」拆成四步；T6 是首页第 4 张卡片。
- 去掉的：第四版 T2「她说得很快，字幕跟着到」（占位阶段不说速度）、T3「翻译紧跟在每一句下面」（App 已改成译文在上）、餐厅的 T7「开口的还是你」、时间条（它是量速度的尺子，占位阶段不出；真机实录接上后再定要不要恢复）、角标 K。
- 手机气泡的样子要和 Lin 的气泡不同（方一点、灰底、带喇叭图标），观众不会以为是 Lin 自己说了英语。

### 2.5 B 版（带声音，估 56 秒，不超过 60）

B 版 = A 版加声音，再加三样，不另排镜头：

| 加什么 | 秒数 | 内容 |
|---|---|---|
| B0 开头：「你想做什么？」卡片 | +3.0 | 手机特写，卡片上两行：「听别人说 / 会议、课堂、视频、通话。只显示字幕和翻译，手机不出声。〔字幕〕」「和面前的人对话 / 你们各说各的语言。按住说话，手机替你读给对方听。〔面对面〕」。手指点第一行，切到 A1。旁白 N1 |
| A4 放长 | +2.0 | 旁白 N2 |
| A8 放长：Sam 写完合上本子，Lin 说「Thank you!」（Jasmine，自己说，手机没动） | +2.0 | 旁白 N3 |
| 「60 种语言」卡片（同第四版 B8，加一行「不用先选，自动认出来」） | +3.0 | 旁白 N4 |
| 长片尾 | +2.0 | 旁白 N5 |

| 旁白 | 中文 | English | Español（草稿） |
|---|---|---|---|
| N1 | 打开 CatchLine，先选你想做什么。 | Open CatchLine and pick what you want to do. | Abre CatchLine y elige qué quieres hacer. |
| N2 | 要和面前的人对话，切到面对面。 | To talk with someone in front of you, switch to Face to Face. | Para hablar con alguien frente a ti, cambia a Cara a cara. |
| N3 | 各说各的语言。对方不用碰你的手机。 | Each of you speaks your own language. They never touch your phone. | Cada uno habla su idioma. La otra persona no toca tu teléfono. |
| N4 | 60 种语言，不用先选。 | 60 languages. No need to pick first. | 60 idiomas, sin elegir antes. |
| N5 | CatchLine。每一句，都跟得上。 | CatchLine. Catch every line. | CatchLine. Catch every line. |

开会、餐厅的对话期间不压旁白（P1 那一段尤其要干净，观众要听到手机在说话）。

### 2.6 事实对照

| 片子里演的 | 出处 |
|---|---|
| 顶部切换「字幕｜面对面」，一点即换 | F2F-01 |
| 面对面没有「开始」；点一下说话条只开始听 | F2F-01（2026-12-07） |
| 对方直接说、不碰手机；回答译文大字、原文小字 | F2F-03，需求第 3 节 |
| 语言栏从「自动」变成「自动 · 英语」 | F2F-02（一句 ≥ 12 字母） |
| 按住 → 「正在听…」；松手 → 「正在准备…」→「正在读出…」；外放 | F2F-04、F2F-07，文案照 `Localizable.xcstrings` |
| 她那句旁边有喇叭和全屏按钮 | F2F-05、F2F-06（片子里不点） |
| 手机读的时候 Sam 不说话，读完才答 | F2F-07（读的时候不收音） |
| 字幕模式手机不出声、不提示答案 | 首页 FAQ |

不演的：重播、全屏大字、滑出取消、AirPods、离线。不说：多快、多准、「像真人口译」。

---

## 3. 片尾卡和 AI 配音声明

版式照第四版（图标、`CatchLine`、标语、App Store 徽章、小字），多一行功能行。

| 行 | 中文 | English | Español |
|---|---|---|---|
| 标语 | 每一句，都跟得上。 | Catch every line. | Catch every line. |
| 功能行（新） | iPhone 实时翻译和字幕 · 面对面双向翻译 | Live translation and captions on iPhone · Face to Face, both ways | Traducción y subtítulos en vivo en iPhone · Cara a cara, en los dos sentidos |
| 小字 1 | 每天免费 3 分钟 · 不用注册 · 需要 iOS 18 或更高版本 | Free 3 minutes a day · No account · Requires iOS 18 or later | 3 minutos gratis al día · Sin cuenta · Requiere iOS 18 o posterior |
| 小字 2（有声版才出） | 片中人声均为 AI 合成配音。手机读出的声音为示意，App 里用的是 iPhone 自带的系统语音。 | All voices in this film are AI-generated. The phone's voice is illustrative; the app uses the iPhone's built-in system voice. | Todas las voces de este video están generadas con IA. La voz del teléfono es ilustrativa; la app usa la voz del sistema del iPhone. |

- 小字 2 从「英语配音为 AI 合成」改成「片中人声均为…」：Lin 现在还说中文、西语。
- 首页放片处，声音按钮旁照旧写「AI 配音」；视频说明里把小字 2 再写一遍；国内平台勾「AI 生成内容」。
- 占位阶段全片照旧压「占位」标记，不能发布。真机实录接上后，小字 2 前面再加「手机画面为真机实录」。

---

## 4. 对三维制作的影响

**原样复用**：Lin、Priya、Sam 三个人物；书桌、电脑、会议窗口；餐厅卡座、桌牌、菜单；`m_open`、`m_turn`、`r_open`、`call_bust`；全部机位；片尾页；`cut.py`、`overlay.html`、`preview.sh` 的流程。**没有新人物、新场景。**

**要改的**

| 文件 | 改什么 |
|---|---|
| `tools/tts.py` | `M` = M2 M3 L1。新 `F-zh`、`F-es`：R1、LF、R2，按绝对时刻摆（R1 1.9；LF 固定格 6.0–9.0；R2 14.4），LF 超过 3.0 秒就报错。Lin 多两个声音（`LIN_NATIVE = {'zh': …, 'es': …}`）。json 里写上 `hold_down`、`hold_up`、`tap_mode`、`tap_listen` 四个时刻。另出 `voice/P1.wav`（不加速，只给成片音轨用，不在录制日放） |
| `bl/meet.py`、`shots/m_talk.py` | 去掉 M1 后时刻重算（`PUSH = s(M2)+1.0`，`PULL = d(M3)+0.6`） |
| `bl/dine.py` | 餐厅的钟改成上面那套；Lin 的动作：伸手、点、点、按住、松手、抬头看 Sam、读完后低头看手机、抬头笑点头。Sam：R1 嘴动；P1 期间前倾侧耳、读完点头；R2 嘴动加手势；写字 |
| `shots/r_talk.py` | 开头直接是「看手机」（不再从越肩推进来）；10.5 处让给 `r_say`；14.4 从越肩回来推、拉。看手机时画面下沿要有 Lin 的手 |
| `shots/r_say.py`（新） | 侧面双人机位，P1 期间 |
| `shots/r_reply.py` | 只剩结尾 1.2 秒（B 版放长到 3.2 秒，Lin 说「Thank you!」） |
| `tools/timeline.py`、`timeline.json` | 餐厅加 `speak_start`、`speak_end`（手机开始读、读完）、`d(R2)`；`PULL = d(R2)+0.6` |

**要新做的**

| 新东西 | 说明 |
|---|---|
| **Lin 的一只「按屏幕」的手** | 现在有「手指点菜单」的姿势，要加：食指伸到手机屏幕上，点（两次）、按住 3.4 秒、抬起。特写里只露手和一截袖子。按住时指尖要落在说话条中间，不挡字幕区 |
| **手机屏幕占位画面（工作量最大）** `kit/phone.js` | ① 两种模式共用的新版式：切换条、语言栏、译文大 / 原文小、「…」；② 面对面：空白说明区、说话条的 6 种状态、自己那行的喇叭和全屏按钮、语言栏变化；③ 界面文字三种语言（`APPUI` 加 `es`，全部从 `Localizable.xcstrings` 抄，不自己翻）；④ B 版的「你想做什么？」卡片。占位重放（`sample_take.py`）要能放「点、按住、松手、读」这些事件 |
| 二维叠加层 | 章节标签；手机气泡 P1（跟 `speak_start`–`speak_end` 逐词出）；三道声波弧；T 字改文案。去掉时间条和 K 的调用 |
| 手机在说话的小提示（三维里） | A6 里手机屏幕亮一点、轻微一颤即可，主要靠二维的气泡和弧 |

**每种语言重渲的镜头**：`m_talk`、`r_talk`（手机上的字看得清）共约 26 秒；西语版和英语字版因为界面语言不同，各渲一次（第四版是共用）。Lin 的嘴只在 A3、B 版结尾出现，说的都是英语，所以**脸的镜头所有语言共用**（LF 时镜头在手机上，这是特意这么排的）。

**录制日要多录的**（改 `recording-day.md`）

| 段 | 放什么 | 界面 / 我的语言 | 条数 |
|---|---|---|---|
| M-zh、M-es、M-en | `M.wav`（短了） | 中文 / 中文；西语 / 西语；英文 / 西语 | 各 5 |
| **F-zh** | `F-zh.wav` | 中文 / 中文 | 5 |
| **F-es、F-en** | `F-es.wav` | 西语 / 西语；英文 / 西语 | 各 5 |
| B0 | 不放声音：删了重装或在调试设置里重置卡片，录「你想做什么？」出现、点第一行 | 三种界面各 1 | 3 |

- 两场都把「对方说的语言」留在**自动**（第四版是选定 English）。试录时如果自动比选定英语认错得多，开会一场退回选定英语，语言栏照实显示「英语 → 中文」，片子别的不用改。
- **面对面要负责人动手**：点「面对面」、点一下说话条、在 LF 那 3 秒按住再松手。新写一个小脚本 `tools/cue.py`：放 WAV 的同时在终端倒数并大字显示「点面对面 / 点一下 / 按住 / 松手」，时刻读自 `F-xx.json`。按早按晚 0.2 秒以内都行（App 会往前多取 0.3 秒）。
- 手机会**真的出声**（系统语音，外放）。Mac 上的 QuickTime 只录屏，不用它的声音。
- 需要知道手机几时开始读、几时读完：先看会话文件 `session.jsonl` 里有没有记播放起止；没有就在调试版里加两行记录（否则只能从录屏里「正在读出…」逐帧找）。
- 选条照旧取居中的那条，按 R1、R2 的译文落定和「松手到开始读」三个数一起排。
- 开录前提不变：录制用的是 2.0.1（已有最新在上、面对面）。

---

## 5. 负责人拍板（2026-12-08：三条都按推荐）

| # | 问题 | 推荐（已采纳） |
|---|---|---|
| 1 | **餐厅整场改成面对面**，第四版里 Lin 自己用英语点菜的那句（「The risotto, please. With salad.」）和「开口的还是你」就没有了；「自己答」只留在开会一场。行不行？另一个做法是餐厅不动、加第三场（街头问路），约 55 秒，要新场景和一个新人物 | **改餐厅。** 首页循环要短；新场景和新人物至少多一周；两场戏对两个模式，讲得最清楚。街头问路留给以后单独的面对面短片 |
| 2 | **有声版里两种新声音用什么。** ① 手机读出来的那句（P1）：App 里是 iPhone 系统语音，片子里不能直接用（Mac 系统语音已禁；iPhone 系统语音的商用条款没核过）。② Lin 说中文、西语的声音：和她说英语的 Jasmine 不是同一个声音，而且中文的 Zhiyu 可能没有 generative 引擎 | ① 用 Polly 的 **Matthew**（男声，和三位女声明显分开，一听就是机器在读），加一点手机喇叭的音色，片尾写明「手机读出的声音为示意」；② 中文 Zhiyu、西语 Lupe，没有 generative 就用 neural（仍是 Polly、同样的商用条款）。各合成一句给你听了再定。首页静音版不受这条影响，可以先出 |
| 3 | **开会去掉第一句 M1**（「Okay, quick update on Atlas…」），A 版约 41 秒；「你想做什么？」卡片只在 B 版出现 | **去掉。** 留着 M1 是约 44 秒，没有余量，真机一慢就过 45。卡片的两行标题已经用作两场戏的章节标签 |

## 6. 2026-12-10 新旁白（8 句）和中文旁白的声音

- 稿子在 `assets/video/narration.json`，拼片用 `assets/video/3d/tools/film.py zh|en`，字幕用 `3d/tools/srt.py`。旁白和画面大字一字不差，不提免费额度和价格。
- Polly 的普通话只有 Zhiyu（Lin 在用），所以中文旁白换 Soniox 语音合成（模型 `tts-rt-v2`）。负责人 2026-12-10：「可以，先听样音」。候选：A Wei、B Haoran、C Zihan、D Meilin；负责人 2026-12-10 听样音后选 A（Wei）。
- 条款核对（2026-12-10）：https://soniox.com/policies/terms-of-service ，页面写 Last updated: June 29, 2026。第 3 节允许把生成的音频用在自己的应用、产品和流程里，第 4 节写生成的音频归客户；没有单独提广告或 YouTube，也没有禁止。https://soniox.com/text-to-speech/chinese 把营销视频的中文配音列为用途。要守的：依法需要时标明是 AI 声音（片尾已有声明）、声音不独家、不拿去训练模型。
- 豆包没用：专用条款只授权在中国大陆使用服务，预置声音能否商用没查到。
- 对外的文字不写配音是哪家的（负责人经推广会话转达）。
