# CatchLine 自测（self-test）

一条命令在模拟器上把 App 从头到尾跑一遍：用合成语音当「麦克风」，模拟第一次使用、字幕模式、面对面模式、切换模式、语言、中国区同意框、付费墙；每一步截图、检查屏幕上的内容，并记录响应速度。真机发布前先跑这个，人工只需看报告。

## 怎么跑

```sh
tools/selftest/run.sh            # 快速：iPhone 16 模拟器、中文界面、全部场景，约 10 分钟
tools/selftest/run.sh --full     # 另加截图集：iPhone SE、iPhone 18 Pro Max、英文界面、深色、大字号
tools/selftest/run.sh --only FaceToFaceTests/testHoldSpeakRelease   # 只跑一个（可重复 --only）
```

它会自己：

1. 没有语音片段（或 `sentences.json` 改过）就生成（`make_clips.py`，macOS `say` → 16 kHz WAV，放在 `/Volumes/zheli/devtools/selftest/clips`，不进 git）。
2. 启动两个本地 mock（`web/vite.config.ts`，用仓库根目录 `.env` 里的 Soniox key 铸临时 key）：`127.0.0.1:5180` 额度很大，`127.0.0.1:5181` 额度已用完（付费墙场景）。不碰别人在用的 5173。跑完关掉它自己启动的 mock（`--keep-mocks` 保留）。
3. 准备自己命名的模拟器（「CatchLine Selftest」= iPhone 16；`--full` 另加「CatchLine Selftest SE」「CatchLine Selftest Max」），开机、授予麦克风权限、状态栏固定 9:41。
4. `xcodegen` + 一次 `build-for-testing`（Debug，派生数据在 `/Volumes/zheli/devtools/ios-derived-selftest`）。
5. 跑 `CatchlineSelfTest` scheme 里的 UI 测试，结果包、截图、指标导出到
   `/Volumes/zheli/devtools/selftest-reports/<版本>-<build>-<时间>/`：
   - `report.md`：每个场景通过 / 失败 / 已知问题，速度表（对比阈值和上一次），每段语音的延迟，卡顿。
   - `index.html`：同样的内容加截图墙，按设备和场景分组。
   - `variants/<设备>/metrics/*.jsonl`：App 埋点原始数据；`result.xcresult`：Xcode 结果包。
6. 关键数字追加一行到 `docs/selftest/history.csv`（进 git，很小）。`--only` 的局部运行不写。

退出码 0 = 没有意外失败（已知问题不算）。

费用：Soniox 按分钟计费，快速运行发给 Soniox 的音频约 4 分钟（报告里有「audio sent to Soniox」总数）；`--full` 再加约 2 分钟。

## 原理

### App 里的测试钩子（只在 Debug 包里，`#if DEBUG`；Release 包里没有）

`ios/Catchline/Debug/SelfTest.swift`，靠启动参数打开，没有参数时什么都不做：

| 启动参数 | 作用 |
|---|---|
| `-CatchlineSelfTestLabel <名字>` | 打开埋点；日志文件名 |
| `-CatchlineSelfTestDir <路径>` | 日志目录（默认 App 的 Documents/SelfTest；模拟器里可以是 Mac 上的路径） |
| `-CatchlineScenario <json>` | 剧本音频（见下） |
| `-CatchlineResetState YES` | 先清空 App 的设置（真正的第一次启动） |
| `-CatchlineSeed <json>` | 再写入这些设置（如 `onboarded`、`captionMode`、`sourceLang`） |
| `-CatchlineMockURL <url>` | mock 地址（默认 `http://localhost:5173`） |

- **埋点**（`SelfTest.mark`）：每个事件一行 JSON，`t` 是 Mac 的单调时钟（毫秒；模拟器里所有进程同一个时钟，测试进程和 App 的时间能对上）。事件：`app.launch`（含进程启动时刻）、`screen.appear`、`bar.down/up`、`f2f.press/release`、`captions.start_tap/start_requested/stop_requested/stopped`（含发给 Soniox 的音频秒数）、`lease.ok`、`ws.open/closed`、`audio.first_sent`、`tokens`（每条服务器消息：最终原文 `fs`、最终译文 `ft`、实时原文 `ls`、实时译文 `lt`、语言）、`finalize.sent/ack`、`speech.requested/start/first_sound/end`、`player.stop`（主线程停播放花了多久）、`mode.switch/switch_done`、`ui.sheet`（哪个弹窗 / 全屏出现或消失）、`ui.tip`、`status`、`quota.exhausted`。
- **主线程卡顿监测**：后台线程每 50 ms 去主线程打个点，超过 250 ms 没回应记一条 `hang`（时长）。
- **剧本音频**（`ScenarioFeed` + `ScenarioAudioSource`）：代替麦克风。平时是很轻的底噪（约 -66 dBFS，像安静的房间），某个事件发生后 N 秒播放某段语音：
  `{"on": "bar.down", "n": 1, "delay": 0.4, "clip": ".../me_zh_station.wav"}` = 第一次按住说话条 0.4 秒后开始说；`"on": "speech.end"` = 手机读完后对方回话；`"on": "audio.start"` = 开始听之后放一段讲座。`on` 可以是任何埋点事件。每段语音真正开口、说完的时刻（`clip.onset` / `clip.end`）按音频时间轴精确记录，所以延迟从「人真正说完」开始算，不是从测试脚本的动作算。开口时麦克风还没开好，会记 `lost_ms`（开头丢了多少），和真实情况一样。100 ms 一块、每块在结束时送出，跟真麦克风的节奏一样。`-CatchlineAudioFile` 照旧可用。
- 界面元素加了 accessibility identifier（`talkbar`、`start`、`stop`、`export`、`languages`、`modePicker`、`chooser.captions` / `chooser.faceToFace`、`emptyState.<模式>`、`jumpToLatest`、`quickPicker`、`fullscreen`、`fullscreenTip`、`paywall`、`onboarding.continue`、`status`、`notice`）；字幕行用 build 9 的 `caption.big` / `caption.small` / `caption.placeholder`。identifier 不改变外观和行为。

### 测试（`ios/CatchlineUITests`，scheme `CatchlineSelfTest`）

默认的 `Catchline` scheme 只跑单元测试，不受影响。界面语言用启动参数 `-AppleLanguages`，测试里的文案从 App 自己的 `Localizable.xcstrings` 查（同一份文件也打进测试包），所以中英文界面都能断言。

| 场景 | 检查什么 |
|---|---|
| `FirstUseTests.testFirstUse` | 新装：选语言 → 「你想做什么？」卡片 → 选面对面 → 面对面的空白说明；第一次按住说话条 → 系统麦克风弹窗（真的弹窗，点允许）→ 开始收听、这次不读；重开 App 卡片不再出现、模式记住 |
| `CaptionsTests.testSpanishIntoChinese` | 西班牙语讲话 → 中文：译文是大字、原文小字；先出 "…" 再出译文；任何时刻西班牙语原文都没当过大字（不跳）；停止后没有残留 "…"；有导出按钮 |
| `CaptionsTests.testChineseSpeech` | 中文讲话译成中文：原文大字、没有小字行；中英混说一句（截图） |
| `CaptionsTests.testLecture` | 43 秒英文讲座：最新在上（按讲稿顺序倒序）；往下翻旧内容出现「回到最新」，点了消失；停止后没有残留 "…" |
| `FaceToFaceTests.testHoldSpeakRelease` | 对方西班牙语：按住说中文（这一下同时开始会话）→ 松手 → 读出西班牙语（系统语音）；我的行译文大字、原文小字；对方回话有字幕、中文大字、不读出；第二句；行上的喇叭：点了变「停止」，点另一行就切过去（只有一行在播、重播走缓存），再点停止；双击句子 → 全屏，点一下关闭 |
| `FaceToFaceTests.testTapListensAndTheirReplyAndSlideOff` | 对方「自动」：点一下说话条只开始听、不读；对方说西班牙语 → 有字幕、认出语言、顶部「自动 · 西班牙语」；面对面的语言页（标题、两个分区、面对面脚注）；按住后滑出说话条松手 = 取消、不读 |
| `FaceToFaceTests.testAutoAsksWhichLanguage` | 对方「自动」时自己先说：松手弹出「把这句话读成…」→ 选西班牙语 → 直接读出、不用重说；那句只出现一次；顶部记住西班牙语 |
| `FaceToFaceTests.testFullScreenTipAtMostThreeTimes` | 全屏提示已出现过 2 次：这次出现（第 3 次）；重开 App 再说一句，不再出现 |
| `AppFlowTests.testSwitchingModesStopsListening` | 字幕收听中切到面对面：立刻停止（状态「未开始」、没有停止按钮）、不会自己开始听、字幕还在；切回字幕也没在听 |
| `AppFlowTests.testLanguageSheetCaptions` | 字幕模式顶部先显示对方语言；语言页标题和两个分区 |
| `AppFlowTests.testChinaConsentBeforeAnythingIsSent` | 中国区：字幕点开始、面对面按住说话条，都先弹「音频将在美国处理」；点「暂不」后没有任何请求（没有租约、没有连接、没有音频发出） |
| `AppFlowTests.testQuotaRunOutShowsPaywall` | 额度用完：点开始 → 付费墙，没有打开 Soniox 连接 |
| `GalleryTests.testScreens`（只在 `--full`） | 各设备 / 语言 / 深色 / 大字号下的主要界面截图 |

已知的 App 问题不改 App：测试里用 `knownIssue { }` 包住那条检查（照样执行，失败记为「已知问题」，不算失败），原因写在测试里和 `tools/selftest/known_issues.json`。

### 速度指标（报告「Speed」表）

| 指标 | 怎么算 |
|---|---|
| 冷启动 | 进程启动 → 主界面出现（`screen.appear`） |
| 点开始 / 按说话条 → 在听 | `captions.start_tap` 或 `bar.down` → `ws.open`（第一条 Soniox 连接打开） |
| 开口 → 第一个字幕 | 语音开口 → 第一条带原文（实时或最终）的服务器消息 |
| 说完 → 字幕定稿 | 语音结束 → 这段语音窗口里最后一条最终原文 |
| 开口 → 第一个译文 | 语音开口 → 第一条带译文的消息 |
| 说完 → 译文完成 | 语音结束 → 这段语音窗口里最后一条最终译文 |
| 松手 → 出声 | `FaceToFace` 自己量的松手 → 第一块声音交给播放器（`speech.first_sound`），分「已在听」和「这一下开始的会话」 |
| 切换模式 → 已停止 | `mode.switch` → `captions.stopped` |
| 停播放的主线程耗时 | `player.stop`（切换重播时主线程在 `AVAudioPlayerNode.stop()` 里等了多久） |
| 卡顿 | 启动后主线程 > 250 ms 的次数和最长；启动期间的单独列 |

前四个字幕指标只算「别人说的话」（字幕模式和对方回话），自己按住说的话看「松手 → 出声」。字幕延迟是 App 收到服务器消息的时刻，不含 SwiftUI 画到屏幕上的那一下（通常一帧）。

阈值在 `tools/selftest/thresholds.json`（取首次基线的数值再留余量，写在文件里）；报告对每项标出：超过阈值，或比上一次慢 20% 以上且多 50 ms 以上。上一次 = `history.csv` 里同模式的最后一行。

## 没覆盖的（还得真机 / 人工）

- 真实麦克风和房间声音：噪音、距离、回声；iPhone 麦克风启动要多久（模拟器的「麦克风」是剧本音频，立刻就有）。
- 声音从哪里出来：外放 / 听筒、AirPods、有线耳机（F2F-07 的路由）；音量；手机自己读的话会不会被自己的麦克风听进去（回声屏蔽只在逻辑上测过）。
- 触感反馈（haptics）。
- App Attest、StoreKit 购买 / 恢复 / 试用、正式后端（这里用本地 mock，没有 App Attest 签名、额度在内存里）。
- 真实网络：蜂窝、弱网、断网重连、Wi‑Fi ↔ 蜂窝切换；锁屏 / 后台 / 来电打断。
- Soniox TTS 语音（2.0.1 默认系统语音；mock 没有 `/api/tts-key`）。
- 模拟器里的系统语音、音频引擎和真机不同；所有毫秒数是「Mac + 模拟器 + 家里网络」下的，用来看趋势和回退，不等于用户手上的数字。
- 导出按钮只检查出现，没有点开分享面板。

## 第二阶段（还没做）：真机 + 真声音

目标：同样的场景在真 iPhone 上跑，声音走空气。

- iPhone 放在 Mac 旁边。Mac 扬声器按剧本播放片段（同一份 `sentences.json`），iPhone 自己的麦克风听到；Debug 包里一个 `-CatchlineSelfTestRemote` 开关让 App 把埋点事件通过本地网络（或 USB 上的 `devicectl` 读文件）交给 Mac，Mac 按事件触发下一段（按下说话条 → 放「我」的话；读完 → 放「对方」的话）。
- Mac 的麦克风同时录音：录到手机读出的声音，就能量出「松手 → 真正听得见」（含蓝牙 / 扬声器延迟），以及手机自己的声音有没有被识别成新的字幕行（应该没有）。
- 说话条的按住 / 松手用 XCUITest 在真机上驱动（`xcodebuild test -destination id=<iPhone>`），或由测试人员按 Mac 屏幕提示操作。
- 再加：AirPods 连着时声音仍走外放、锁屏后继续出字幕、弱网（Network Link Conditioner）下的延迟和重连。
- 报告格式、`history.csv` 和阈值沿用，新增「真机」一列。

## 文件

- `tools/selftest/run.sh`：一条命令。
- `tools/selftest/sentences.json` / `make_clips.py`：语音片段。
- `tools/selftest/xctestrun.py`：给每次运行准备 `.xctestrun`（传参数；关掉 Xcode 的 Thread Performance Checker，见下）。
- `tools/selftest/report.py`：报告、截图墙、`history.csv`。
- `tools/selftest/thresholds.json`、`known_issues.json`。
- `ios/Catchline/Debug/SelfTest.swift`：App 里的钩子。
- `ios/CatchlineUITests/`：场景。

### 为什么关掉 Thread Performance Checker

Xcode 跑 UI 测试时默认往 App 里注入 `libRPAC.dylib`（Thread Performance Checker）。它每发现一次主线程等低优先级线程，就当场生成带符号的调用栈，这一下要好几秒：切换重播时主线程在 `AVAudioPlayerNode.stop()` 里本来只等 4～13 ms，开着检查器量出来是 4.9～7.4 秒。所以自测关掉它，量的是 App 本身；检查器发现的问题记在报告的「App 问题」里（见 `history.csv` 旁的最新报告）。
