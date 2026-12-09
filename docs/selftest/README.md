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
| `FaceToFaceTests.testHoldSpeakRelease` | 对方西班牙语：按住说中文（这一下同时开始会话）→ 松手 → 读出西班牙语（系统语音）；我的行译文大字、原文小字；对方回话有字幕、中文大字、不读出；第二句；行上的喇叭：点了变「停止」，点另一行就切过去（只有一行在播、重播走缓存），再点停止；双击句子 → 全屏，点一下关闭；停止后点喇叭仍能重播到底、不会重新开始听、读完把音频交还系统；再点一下说话条能正常开始 |
| `FaceToFaceTests.testFirstPressAtTheBarsEdgeCounts` | 第一次按在说话条最右端：「停止」按钮出现把条挤窄，手指没动不算滑出，照样读出来 |
| `FaceToFaceTests.testTapListensAndTheirReplyAndSlideOff` | 对方「自动」：点一下说话条只开始听、不读；对方说西班牙语 → 有字幕、认出语言、顶部「自动 · 西班牙语」；面对面的语言页（标题、两个分区、面对面脚注）；按住后滑出说话条松手 = 取消、不读 |
| `FaceToFaceTests.testAutoAsksWhichLanguage` | 对方「自动」时自己先说：松手弹出「把这句话读成…」→ 选西班牙语 → 直接读出、不用重说；那句只出现一次；顶部记住西班牙语 |
| `FaceToFaceTests.testFullScreenTipAtMostThreeTimes` | 全屏提示已出现过 2 次：这次出现（第 3 次）；重开 App 再说一句，不再出现 |
| `AppFlowTests.testSwitchingModesStopsListening` | 字幕收听中切到面对面：立刻停止（状态「未开始」、没有停止按钮）、不会自己开始听、字幕还在；切回字幕也没在听 |
| `AppFlowTests.testStopWhileConnecting` | 网络慢、还显示「连接中…」时点停止（字幕和面对面各一次）：约 1 秒停下，之后连接好了也不会自己变成「实时」；再开始照常能用 |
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
| 停播放的主线程耗时 | `player.stop`（切换重播时主线程等了多久；2.0.2 起停播放在音频队列上做，应接近 0） |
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
- 模拟器自测不出声（播放音量设为 0；2.0.2 起，以前会从 Mac 放出手机读的话）：声音从哪里出来、多大声要在真机上听。
- 模拟器里的系统语音、音频引擎和真机不同；所有毫秒数是「Mac + 模拟器 + 家里网络」下的，用来看趋势和回退，不等于用户手上的数字。
- 导出按钮只检查出现，没有点开分享面板。

## 第二阶段：真机 + 真声音（`run.sh --device`）

同样的场景在真 iPhone 上跑：App 用自己的麦克风，Mac 的扬声器按剧本放同一份 `sentences.json` 的片段，声音走空气。

### 怎么跑

```sh
tools/selftest/run.sh --device 00008030-001444A91198802E --room-is-free   # iPhone 11 Pro Max，约 7 分钟（含构建）
tools/selftest/run.sh --device <udid> --room-is-free --only DeviceTests/testColdPressFirstWord   # 只跑一个（可重复 --only）
tools/selftest/run.sh --device <udid> --room-is-free --no-build           # 用上次的真机包
```

**先问负责人，再跑。** 它会用 Mac 的扬声器外放约 4 分钟语音，手机还会听到房间里的人说话，并送去识别。2026-12-09 有一次没先问，正好赶上开会：语音放进了会场，会上说的话也被识别、记进了日志（当场停掉，记录已清）。所以现在：

1. 不带 `--room-is-free` 不跑。这个参数的意思是「负责人刚刚说了现在可以出声」，不要写进脚本里默认带上。
2. 这台 Mac 上有 App 正在用麦克风（可能在通话），不跑。
3. 放任何声音之前，手机先量 8 秒房间有多响（`DeviceTests.testRoomIsQuiet`）：只量音量，不录音，不送识别。有人说话就停；量不出来（没权限、测试崩了）也停。
4. 编译完、要放声音之前，再查一次有没有 App 在用麦克风；到这时才调音量。
5. 中途识别出一大段别的话（30 个字母或汉字以上，和放的片段错误率 > 90%），就当成有人在说话：后面的场景全部跳过，这一轮的记录在 Mac 和手机上都删掉，不写 `history.csv`。片段听错了、或者完全没听到，不算，照常留记录。
6. 跑的时候有人调了音量，结束后就不再改回去。

前提（做不到就停下来报给人，不绕过）：

- iPhone 用 USB 连着这台 Mac、已解锁、开着开发者模式；平放在 Mac mini 旁边（报告假设 0.5 m 以内，没有实测距离）。
- 签名：Debug 包用自动签名，`xcodebuild -allowProvisioningUpdates` 用 Xcode 里登录的账号（团队 GZ4LT9W9H9）更新「iOS Team Provisioning Profile」。新手机要先在开发者账号里注册（这台 iPhone 11 已注册，2026-12-08 第一次构建时 Xcode 自动把它加进了描述文件）。
- 网络：Mac 和手机之间只走本机网络，不经过互联网。hub 同时监听 Mac 的 Wi‑Fi 地址和「互联网共享」给 USB 设备的网桥地址（bridge100，192.168.234.x），App 哪个通用哪个。这台 iPhone 是国行设置，Debug 版 CatchLine 的「无线数据」是关的（`wifiDenied`），所以实际走 USB；想走 Wi‑Fi 要人在手机「设置 → CatchLine → 无线数据」里选「WLAN 与蜂窝网络」。
- 第一次在一台手机上跑：App 第一次连 Mac 时 iOS 问「查找并连接本地网络上的设备」，测试自己点「允许」（和麦克风弹窗一样，是被测 App 的权限）。

它会自己：

1. 检查手机（连着、没锁、开发者模式），找出 Mac 的本机地址，生成这次运行的随机 token。
2. 编译 `tools/selftest/speaker.swift`（`/Volumes/zheli/devtools/selftest/bin/selftest-speaker`）：指定输出设备（默认「Mac mini Speakers」，不改系统的默认输出），按 Mac 单调时钟的精确时刻播放片段。
3. 音量：先记下 AppleScript 的 `output volume` / `output muted` 和这个设备自己的音量；静音或低于 0.3 就调到 0.5（`--volume`），跑完恢复原样。
4. 启动 mock（`web/vite.config.ts`，只听 127.0.0.1:5192，用 `.env` 的 key 铸临时 key）和 hub（`tools/selftest/device_hub.py`，:5190，只认这次的 token，只放片段目录里的文件，跑完就关）。
5. `build-for-testing`（Debug，真机，派生数据 `/Volumes/zheli/devtools/ios-derived-selftest-device`），然后跑两次 `xcodebuild test-without-building`：先 `FirstUseTests`（它点掉真的麦克风弹窗，后面的场景要用麦克风），再跑其余场景。
6. 用 `devicectl device copy from` 把 App 容器里的 `Documents/SelfTest/<运行 id>/` 拷回来（hub 收到的实时副本只作后备），写报告到 `/Volumes/zheli/devtools/selftest-reports/<版本>-<build>-device-<时间>/`，`history.csv` 加一行，`mode` 是 `device`（只和以前的 `device` 行比）。报告里「Simulator」一列是最近一次完整跑完的模拟器结果（要指定就 `report.py <运行目录> --no-history --simulator <模拟器运行目录>` 重出报告）。报告头上记着 Mac 的负载（`uptime`，开始 / 结束）、扬声器音量、App 走的是 Wi‑Fi 还是 USB。

### 原理

```
Mac                                         iPhone（USB + 同一 Wi‑Fi）
 hub  device_hub.py  ←── HTTP（本机网络）──  App（Debug）：埋点、时钟同步、按剧本请求放音
  ├ /api → mock（127.0.0.1）                  ↑ 127.0.0.1:5199（只在手机内部）
  ├ /clock、/play、/events                    UI 测试 runner（XCUITest，在手机上跑）
  └ speaker.swift → Mac mini 扬声器 ──空气──→ 手机麦克风
```

- **时间都在手机的时钟上**。App 每 10 秒和 hub 往返几次 `/clock`，取最快的一次算出「Mac 时钟 − 手机时钟」（USB 上往返约 2 ms，误差不超过一半）。剧本事件（按下说话条、读完、开始听）发生时，App 请 hub「让这段在手机时间 T 被听到」；speaker 按 Mac 时间排好、扣掉扬声器自己的延迟，回答实际的开始时刻；App 换回手机时钟记 `clip.scheduled`、`clip.onset`、`clip.end`。所以延迟和模拟器一样从「人真正开口 / 说完」算，不受两台机器时钟的影响。
- **核对**：`DeviceTests.testClockCalibration` 让 Mac 放 5 声 60 ms 的 1 kHz 短音，手机麦克风听到的时刻减去排期，就是整条链（时钟同步、Mac 扬声器延迟、手机输入、20 ms 的电平窗口）的误差；2026-12-08 是 −11～+8 ms，中位数 1 ms。每段语音附近手机最先听到的声音也记下来（`clip.heard`，报告里「First sound Δ」），但语音开头轻、或者刚开麦克风（它自己的启动声）时会偏早，只作粗看。
- **麦克风探针**（`MicProbe`，只包真麦克风）：`mic.started`（开麦克风花了多久，`main` 记着是不是在主线程上；2.0.2 起在音频队列上，不再卡界面）、`mic.first_chunk` / `audio.start`（第一块真声音的采样时刻，剧本的 `audio.start` 就等它）、`mic.sound_on` / `mic.sound_off`（声音起落、峰值、底噪）。开口时麦克风还没开，就记 `lost_ms`。
- **runner 读不到 App 的文件**（真机上是两个沙盒），所以 App 在 127.0.0.1:5199 开一个只读的小接口给它查事件、写测试笔记；种子设置和剧本用 base64url 启动参数直接交给 App。真机启动参数和环境变量里的 `//` 会变成 `/`（`http://…` 到手机上成了 `http:/…`），所以 URL 不能原样传。
- 主线程卡顿：真机上额外记 100～250 ms 的 `stall`；> 250 ms 仍是 `hang`。
- 这些都在 `#if DEBUG` 里（`ios/Catchline/Debug/SelfTestDevice.swift`，`Captioner.makeSource` 的 Debug 分支多包一层 `MicProbe`），Release 包里没有。

### 真机场景（每次约 3 分钟音频发给 Soniox）

| 场景 | 真机上多看什么 |
|---|---|
| `FirstUseTests.testFirstUse` | 真的麦克风弹窗；本地网络弹窗（第一次）；开麦克风要多久 |
| `CaptionsTests.testSpanishIntoChinese`、`testLecture` | 隔空的西班牙语 / 43 秒英文讲座：开口 → 字幕 / 译文、识别准确率（CER） |
| `FaceToFaceTests.testHoldSpeakRelease` | 冷按（这一下开始会话）→ 说中文 → 松手 → 手机外放西语；Mac 放对方回话 |
| `FaceToFaceTests.testTapListensAndTheirReplyAndSlideOff` | 点一下只听、自动识别语言、滑出取消 |
| `DeviceTests.testRoomIsQuiet` | 最先跑：只量房间有多响，有人说话就不开始（见上） |
| `DeviceTests.testClockCalibration` | 计时链的误差（见上） |
| `DeviceTests.testColdPressFirstWord` | 6 次冷按（每次重新启动 App）：开口在按下时、按下后 0.3 秒、麦克风一出声后 0～0.4 秒，看麦克风多久才真有声音、开口离麦克风多远、第一个词「你好」还在不在（这一条断言），整句 CER 进报告的冷按表 |
| `DeviceTests.testOpeningTheAppLeavesMusicAlone` | 别的 App 正在放声音（Safari 打开 Mac 上的一页）：打开 CatchLine（直接进面对面、声音在预热）不能打断它；开始听时它停；点停止后它自己接着放。2.0.1 一打开就会打断 |
| `DeviceTests.testOwnVoiceIsNotCaptioned` | 手机自己读出的话不能变成新的字幕行（没有别人说话，读完 6 秒内不能有新识别出的话） |

报告的「Only on the iPhone」表：按下 → 界面有反应、点停止 → 界面有反应、点停止 → 麦克风关掉、句子就绪 → 出声、开麦克风是否在主线程上（2.0.2 起应该没有）、按下 → 麦克风真有声音、松手 → 手机自己的声音在它自己麦克风里听得见（`speech.audible`）、读完后声音还拖多久（`speech.tail`，麦克风在读完 300 ms 后才重新收音）、主线程 100～250 ms 停顿、计时校准、时钟同步往返、手机处的语音峰值和开口前的底噪；还有冷按表、「手机自己的声音」一节，以及每次 > 250 ms 卡顿发生在什么事件上（比如「at captions.stop_requested」）。

识别准确率（CER）在真机上**只报告、不断言**：同一句合成中文经 Mac mini 小扬声器隔空传过去，几次运行在 0～64 % 之间跳（有一次冷按还冒出没人说过的西语），模拟器的干净输入是 0～9 %，所以真机上 25 % 的门槛测的是房间，不是 App。模拟器那条 ≤ 25 % 的检查照旧。

### 还量不了的

- 用户耳朵听到的时刻：「松手 → 听得见」用的是手机自己的麦克风，手机扬声器到自己麦克风只有几厘米；人站在一米外再晚约 3 ms。这台 Mac mini 没有麦克风（只有一个 USB 耳机），所以 Mac 端不录音。
- 网络：这台手机的 App 走 USB（Mac 的互联网共享）出去，不是手机自己的 Wi‑Fi；蜂窝、弱网、断网重连、Wi‑Fi ↔ 蜂窝切换都没测（没 SIM 卡）。
- 距离、房间：一台 Mac mini 扬声器、一个固定位置、家里的安静房间；嘈杂环境、对方离得远、两个人同时说话都没测。
- AirPods / 有线耳机时声音仍走外放（F2F-07）、锁屏后继续出字幕、来电打断、触感反馈、App Attest、StoreKit：同第一阶段，还没做。
- 只有一台 iPhone 11 Pro Max（iOS 27.2.1），更新的机型（麦克风启动可能更快）没测。
- 声音是 macOS `say` 的合成语音从 Mac mini 内置小扬声器放出来的：中文句子隔空的识别比真人差、波动大（见上）；真人、真房间的准确率要人工试。
- 房间里别的声音（别人说话、电视）会进手机麦克风；报告里有底噪一栏，但测不出是谁的声音。

## 文件

- `tools/selftest/run.sh`：一条命令。
- `tools/selftest/sentences.json` / `make_clips.py`：语音片段。
- `tools/selftest/xctestrun.py`：给每次运行准备 `.xctestrun`（传参数；关掉 Xcode 的 Thread Performance Checker，见下）。
- `tools/selftest/report.py`：报告、截图墙、`history.csv`（真机运行另有一节）。
- `tools/selftest/thresholds.json`、`known_issues.json`（真机发现的问题也记在这里）。
- `tools/selftest/run_device.sh`（`run.sh --device`）、`device_hub.py`（Mac 上的 hub）、`speaker.swift`（按时刻放音）：第二阶段。
- `ios/Catchline/Debug/SelfTest.swift`：App 里的钩子；`SelfTestDevice.swift`：真机模式。
- `ios/CatchlineUITests/`：场景；`DeviceTests.swift` 只在真机上跑。

### 为什么关掉 Thread Performance Checker

Xcode 跑 UI 测试时默认往 App 里注入 `libRPAC.dylib`（Thread Performance Checker）。它每发现一次主线程等低优先级线程，就当场生成带符号的调用栈，这一下要好几秒：切换重播时主线程在 `AVAudioPlayerNode.stop()` 里本来只等 4～13 ms，开着检查器量出来是 4.9～7.4 秒。所以自测关掉它，量的是 App 本身；检查器发现的问题记在报告的「App 问题」里（见 `history.csv` 旁的最新报告）。
