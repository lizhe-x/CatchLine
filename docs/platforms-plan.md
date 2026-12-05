# CatchLine 多平台计划：Mac、Vision Pro、安卓、Windows

调研日期：2026-12-05。本文只做调研，没改代码、没编译、没动 App Store Connect。所有链接都在这一天核对过，下文里「核对 2026-12-05」不再逐条重复。论坛帖子页面只显示月份，日期按页面写。

## 结论先说

1. **现在的 iPhone App 在 Mac 上能不能用：分系统版本看。**
   - **macOS 15、macOS 26：很可能不能用（把握大）。** Apple 官方文档原话是 Mac 上读 `isSupported` 一律为 false，「为 iPad/iPhone 设计」的 App 也算在内。我们的 `register()` 一碰到 false 就报「This device doesn’t support App Attest, which CatchLine requires」，用户点「开始」就会看到这条错误，字幕出不来。
   - **macOS 27：很可能能用，但没亲手验证过（中等把握）。** WWDC26 讲 App Attest 的场次说 macOS 27 起支持；论坛里 Apple 工程师明确回答「iPad App 在 macOS 27 上应和 iOS 27 的 iPad 一样工作」。但官方 `isSupported` 文档那段「Mac 上一律 false」到今天还没删，两边说法打架。负责人用自己的 macOS 27.0.1 试 1 分钟就能定（步骤见第 1.3 节）。
   - **Vision Pro（兼容模式跑 iPhone App）：说不准。** 没找到任何 Apple 文档或论坛帖子正面回答这个问题。
   - **App Store 目前对 macOS 15 起的 Mac 都上架**，所以现在用 macOS 15 / 26 的 Mac 用户下载后大概率用不了。**建议马上做**：在 App Store Connect 里把 Mac 版的最低 macOS 改成 27（如果负责人验证 27 上能用），或者先整个关掉 Mac 上架；Vision Pro 先关掉。位置见第 1.4 节。
2. **Mac 版推荐走 B：做原生 Mac App（SwiftUI 多平台，和 iPhone 共用一个 App 记录和订阅）。** 原生才能做负责人最想要的两件事：直接抓会议软件的声音（戴耳机也能出字幕），以及浮在会议窗口上的字幕小窗。原生 macOS 的 App Attest 在 macOS 27 起官方支持，所以最低系统定 macOS 27 就不用改安全模型。大致 2–4 周（一个人全职），其中「沙盒里能不能用 Core Audio 进程截取」需要先花 1–2 天做个小样确认，**没把握**。
3. **安卓和 Windows：现有网页版不能直接打包成 PWA 上架 Microsoft Store**，因为它现在要管理员开账号才能登录（自助注册关着），没有额度限制，也没有付费。不管先做哪个，都得先补「账号 + 计费」这块。建议顺序：**Mac 原生版 → 安卓原生版 → Windows**。理由是安卓手机用户多、用法和 iPhone 一样（手机放电脑边），而 Windows 上真正有用的是「抓电脑声音」，PWA 做不到。详见第 3 节。

---

## 1. 现在这个 iPhone App 在 Mac 上能不能用？

### 1.1 代码现状

- `ios/Catchline/Backend/APIClient.swift` 的 `register()` 第一行是 `guard attest.isSupported else { throw APIError.attestationUnsupported }`。所有计费接口（`api/session/status`、`api/session`、`api/session/end`）都先要拿到 App Attest key，所以 `isSupported` 为 false 时，**连免费额度都用不了**，没有任何备用路线。
- 后端 `backend/src/appAttest.ts` 只认 `apple-appattest` 格式、`appattest` / `appattestdevelop` 两种 AAGUID，按 OID 找 nonce 扩展。macOS 27 的证书里会多一个「ACL Blob」扩展（见下），我们的解析是按 OID 查找，多出来的扩展不会让它失败。这点是读代码推断，**没实测**。

### 1.2 各平台情况和出处

| 平台 | `isSupported` | 出处 | 把握 |
| --- | --- | --- | --- |
| macOS 15 / 26，「为 iPhone/iPad 设计」的 App | false | 官方文档：Mac 上读 `isSupported` 一律 false，包括 Mac Catalyst 和 Apple 芯片上跑的 iOS/iPadOS App。[isSupported 文档](https://developer.apple.com/documentation/devicecheck/dcappattestservice/issupported)；论坛 [thread/682488](https://developer.apple.com/forums/thread/682488) 里 DTS 工程师 2026 年 5 月还确认「Correct」（指 Mac 不支持） | 大 |
| macOS 27，「为 iPhone/iPad 设计」的 App | 很可能 true | WWDC26 第 201 场「Secure your apps with App Attest」（4:04 处）：App Attest 在所有 Apple 平台都支持，包括 macOS 27 及以上，以前不支持。[视频](https://developer.apple.com/videos/play/wwdc2026/201/)。论坛 [thread/831560](https://developer.apple.com/forums/thread/831560)（2026 年 6 月，Apple 工程师，被标为推荐答案）：提问者正是「Designed for iPad」App，回答说 iPad App 在 macOS 27 上应和 iOS 27 的 iPad 一样工作 | 中 |
| macOS 27，原生 Mac App | true（仅主 App 进程） | 同上 WWDC26；论坛 [thread/831492](https://developer.apple.com/forums/thread/831492)（2026 年 6 月，Apple 工程师）：macOS 上只能在主 App 里生成、证明、断言 key，扩展不支持；[thread/836329](https://developer.apple.com/forums/thread/836329)（2026 年 6 月，Apple 工程师）：macOS 27 上只支持在用户会话里运行的完整 Mac App，守护进程、系统扩展不行 | 中偏大 |
| Mac Catalyst（macOS 27） | 没把握 | 没找到正面说法。WWDC26 的「所有平台」大概率包括它，但官方文档旧段落仍写 false | 没把握 |
| Vision Pro，兼容模式跑 iPhone App | 说不准 | `isSupported` 文档列了 visionOS 1.0 起可用，但这指原生 visionOS App。兼容模式没找到任何说法。论坛 [thread/802590](https://developer.apple.com/forums/thread/802590)（2025 年 9 月）有人报 iPhone App 有 0.23% 设备 `isSupported` 为 false，有人猜是 Mac 上跑的，没定论，也没提 Vision Pro | 没把握 |

**矛盾点照实写**：`isSupported` 文档那段「Mac 上一律 false」到 2026-12-05 仍在页面上，而 WWDC26 和 Apple 工程师都说 macOS 27 起能用。最可能的解释是文档没更新，旧段落描述的是 macOS 26 及以前。另外 [thread/836329](https://developer.apple.com/forums/thread/836329) 的提问者在 macOS 27.0 上 `isSupported` 一直 false，但他是在系统扩展、守护进程和 Developer ID 签名的 App 里试的，Apple 的回答是这些场景本来就不支持，不能说明 App Store 里的普通 App 不行。

WWDC26 还提到两点和我们相关：

- macOS 27 起，证书里多一个 key 访问控制属性（ACL Blob OID），记录生成 key 时 SIP、完整安全模式是否开着；macOS 上生成的 key 要求完整安全模式和 SIP。后端可以检查，不检查也不会坏。
- 「平台支持但 `isSupported` 返回 false」应视为可能被篡改的信号，由我们决定放不放行。

### 1.3 负责人 1 分钟亲手验证（Apple 芯片、macOS 27.0.1）

1. 打开 Mac App Store，搜「CatchLine」。如果搜不到，点左下角头像，在「iPhone 与 iPad App」标签下找。
2. 点「获取」安装，打开。
3. 第一次会弹麦克风权限，点「允许」。
4. 点「开始」。
   - **出现字幕或「等待说话」**：macOS 27 上能用，结论改为「macOS 27 能用」。顺手在设置里看看免费额度显示是否正常。
   - **弹出「This device doesn’t support App Attest…」**（中文界面是「此设备不支持安全校验（App Attest），无法使用」）：macOS 27 上也不能用。
   - **别的报错**（比如「Server error (401 …)」）：说明 Attest 本身支持，但后端验证没过，可能是 macOS 证书格式差异，记下报错原文交给开发看。

如果手边有 macOS 15 或 26 的 Mac，也照样试一次，预计会看到 App Attest 报错。

### 1.4 如果不能用：现在的用户会遇到什么、怎么处理

**用户会遇到什么**：在 Mac App Store 能搜到、能下载，打开后界面正常，点「开始」就弹「此设备不支持 App Attest」，什么都做不了。付费墙可能还能弹出来，但就算付了钱也用不了，因为后端每个请求都要求 App Attest 签名。容易招来差评和退款。

**建议处理**（负责人在 App Store Connect 里操作，需要 Account Holder、Admin 或 App Manager 角色）：

- **Mac：改最低版本或整个关掉。** App → 侧栏「价格与销售范围」(Pricing and Availability) → 往下拉到「Apple 芯片 Mac 上的 iPhone 和 iPad App」(iPhone and iPad Apps on Apple Silicon Mac)。
  - 如果第 1.3 节验证 macOS 27 能用：在这里把最低 macOS 版本从菜单里改成 27。
  - 如果不能用，或者还没验证：取消勾选「使这个 App 可用」(Make this app available)，点右上角「存储」。
  - 出处：[Manage availability of iPhone and iPad apps on Macs with Apple silicon](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-of-iphone-and-ipad-apps-on-macs-with-apple-silicon/)（文档说这个设置对所有版本生效，最低版本可以手动调高）。
- **Vision Pro：先关掉。** 同一页的「Apple Vision Pro 上的 iPhone 和 iPad App」(iPhone and iPad Apps on Apple Vision Pro) → 取消勾选「使这个 App 在 Apple Vision Pro 上可用」→ 存储。等有 Vision Pro 的人实测过再开。出处：[Manage availability of iPhone and iPad apps on Apple Vision Pro](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-of-iphone-and-ipad-apps-on-apple-vision-pro)。
- **已经装了的用户**：两篇文档都没说下架后已安装的用户会怎样，**没把握**。一般理解是已安装的继续留着、只是不再提供，但无法确认。可以在支持页 `web/public/support.html` 里加一句「Mac 需 macOS 27 起」。
- **代码层面（以后再做）**：`isSupported` 为 false 时，与其报一句技术错误，不如告诉用户「这台设备暂不支持，请在 iPhone 上使用」。

---

## 2. 做 Mac 版有哪几条路

### A. 继续用「为 iPhone 设计」在 Mac 上跑，加一个 App Attest 用不了时的备用办法

**用户能得到什么**：和手机上一模一样的竖屏窗口，只能用 Mac 的麦克风听外放的声音。戴耳机开会时 Mac 麦克风听不到对方，**这个模式抓不到会议软件的声音**，也做不了浮窗。基本等于「把手机搬到屏幕上」。

**工作量**：如果只支持 macOS 27，几乎不用写代码，验证 + 改 App Store Connect 设置半天。如果要支持 macOS 15 / 26，就得做下面的备用办法，约 1 周（App + 后端 + 测试）。

**备用办法有哪些**（都是给 `isSupported` 为 false 的设备用的）：

1. **只给付费用户开放，凭 StoreKit 的购买凭证放行。** 后端已经会验证 StoreKit 2 的 `Transaction` JWS，并且检查它的 `appAccountToken` 等于用户 ID（`backend/src/appHandler.ts`、`entitlement.ts`）。没有 App Attest 时：没有有效付费凭证就不给 Soniox key。
   - 安全代价：凭证是 Apple 签名的，伪造不了，但能被复制。一个付费用户可以把自己的 JWS 和用户 ID 给别人用、或写脚本绕过 App 直接调接口。好在额度是按用户 ID 记的，共用的人消耗的是同一份额度，损失有上限。
   - 我认为这是最划算的备用办法。
2. **用 `AppTransaction` 证明「这是从 App Store 下载的 App」。** StoreKit 2 的 `AppTransaction` 也是 Apple 签名的 JWS，里面有和设备相关的校验字段，可以在后端验证。
   - 安全代价：它证明的是「这个 Apple 账号下载过这个 App」，不证明请求来自真 App。凭证可以被提取出来重复用，脚本照样能刷免费额度。免费额度要压得很低才行。
   - `AppTransaction` 在 Mac 上跑 iPhone App 时的具体行为**没把握**。
3. **要求登录（Sign in with Apple 或者我们的 Cognito）。** 有了账号就可以按账号限额。
   - 代价：违背「不用登录」的卖点，要写一套账号系统和审核需要的「删除账号」功能，至少 1–2 周。
4. **只靠后端限流（按 IP、按用户 ID）。** 最简单，但用户 ID 是 App 自己随机生成的 UUID，脚本可以无限换 ID 刷免费额度，等于把 Soniox 的钱敞开给人刷。**不建议**。

**风险**：备用办法本质上是在安全模型上开一道口子；而且 A 路线做完了用户体验仍然不好（没有抓系统声音），所以花 1 周去支持 macOS 15 / 26 不值。

### B. 原生 Mac App（SwiftUI 多平台，和 iPhone 共用核心代码）——推荐

**用户能得到什么**：

- 直接抓会议软件（Zoom、Teams、腾讯会议、浏览器里的 Google Meet）的声音，戴耳机也能出字幕；也可以选「麦克风 + 会议声音」一起听。
- 一个浮在会议窗口上面的字幕小窗，可以调透明度、拖到屏幕底部。
- 和 iPhone 共用一份订阅：在 iPhone 上买了，Mac 上直接能用（同一个 Apple 账号）。

**大致工作量**（一个人全职）：

| 步骤 | 时间 |
| --- | --- |
| 小样：沙盒里 Core Audio 进程截取能不能弹权限、能不能抓到 Zoom/浏览器的声音 | 1–2 天 |
| `project.yml` 加 macOS target，共用 `Backend/`、`Captioning/`（除音频输入）、`Transcript`；把 `UIApplication`、`AVAudioSession`、`UIKit` 用到的几处隔离开 | 2–3 天 |
| Mac 音频源：麦克风（AVAudioEngine，不用 AVAudioSession）+ 进程截取，转成和现在一样的 16 kHz Int16 PCM | 3–5 天 |
| 浮窗字幕 + 主窗口 + 菜单栏入口 | 3–5 天 |
| App Store Connect 加 macOS 平台、订阅共用、截图、审核 | 2–3 天，加上审核等待 |
| 合计 | 约 2–4 周 |

现有代码不大（iOS 端 Swift 文件 14 个），而且用到 UIKit 的地方只有几处（`Captioner.swift` 的防锁屏、`SettingsSheet.swift` 的管理订阅、`Languages.swift`），移植难度不高。

**逐项说明**：

1. **抓会议软件的声音**
   - **Core Audio 进程截取（process tap）**：用 `CATapDescription` 指定要截哪些进程（比如 Zoom），用 `AudioHardwareCreateProcessTap` 创建，挂到一个聚合设备上当输入读。Apple 示例代码要求 macOS 14.2 起（负责人记的是 14.4，官方示例页写 14.2；我们反正定 macOS 27 起，不影响）。Info.plist 要加 `NSAudioCaptureUsageDescription`，第一次开始录制时系统弹「系统音频录制」权限。出处：[Capturing system audio with Core Audio taps](https://developer.apple.com/documentation/coreaudio/capturing-system-audio-with-core-audio-taps)。
     - **没把握的地方**：Mac App Store 要求 App 开沙盒，网上有开发者反映沙盒里权限弹窗不出来（只有 Reddit 帖子，非官方），也没找到 Apple 说「沙盒里能用 / 审核允许」的文字。**所以第一步先做小样验证**。
   - **ScreenCaptureKit 的音频**：能抓系统或某个 App 的声音，但必须同时抓屏幕（可以丢掉画面）；权限是「屏幕录制」，macOS 15 起会定期重新询问（媒体报道是每月一次）。出处：[论坛 thread/718279](https://developer.apple.com/forums/thread/718279)、[TidBITS 2024-08-19](https://tidbits.com/2024/08/19/apple-reduces-excessive-sequoia-permission-requests-shifts-to-monthly)。弹「录屏」权限对字幕 App 来说用户会觉得吓人，**只作为 Core Audio 方案不行时的备选**。
2. **浮在会议窗口上的字幕小窗**：SwiftUI 的 `.windowLevel(.floating)` 场景修饰符，macOS 15 起。要盖在全屏的会议窗口上、跟着切换桌面空间，需要用 AppKit 的 `NSPanel` 设 `collectionBehavior`。出处：[windowLevel(_:)](https://developer.apple.com/documentation/swiftui/scene/windowlevel(_:))、[论坛 thread/826308](https://developer.apple.com/forums/thread/826308)。多显示器时浮窗会出现在每块屏幕上，有人报过（[thread/769040](https://developer.apple.com/forums/thread/769040)），要测。
3. **原生 macOS 上的 App Attest**：macOS 27 起支持，只能在主 App 进程里用，不能在扩展里用；生成 key 时要求开着 SIP 和完整安全模式。出处见第 1.2 节。**因此原生 Mac 版最低系统定 macOS 27**，安全模型和 iPhone 完全一样，后端基本不用改（可选：检查新的 ACL Blob 扩展）。另一个帖子 [thread/850096](https://developer.apple.com/forums/thread/850096) 标题是「原生 macOS 的 App Attest 在开发签名下给出了生产环境的证明」，内容没打开（被限流），开发时注意后端的 AAGUID 环境判断，**没把握**。
4. **和 iPhone 共用一份订阅（universal purchase）的条件**：
   - 在**同一个 App 记录**（App Store id 6821463028）里加 macOS 平台，**bundle id 必须一样**（`com.deskfox.catchline`），macOS 版用单独的 Xcode target 上传，版本号可以和 iOS 不同。出处：[Add platforms](https://developer.apple.com/help/app-store-connect/create-an-app-record/add-platforms)。
   - 订阅商品挂在 App 上，所有平台版本共用，不能跨 App 共享。出处：[In-App Purchase 配置总览](https://developer.apple.com/help/app-store-connect/configure-in-app-purchase-settings/overview-for-configuring-in-app-purchases)。
   - 一旦两个平台都审核通过，就**永远是 universal purchase，不能再把某个平台去掉**。
   - 发布 macOS 版后，会**替换掉** Mac App Store 上的「iPhone 版」；韩文版帮助页说已装 iPhone 版的用户会被更新到 Mac 版，英文页没写，**没把握**。出处：[Mac 上 iPhone/iPad App 可用性](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-of-iphone-and-ipad-apps-on-macs-with-apple-silicon/)。
   - 用户 ID 走 iCloud 钥匙串同步（`Identity.swift`），Mac 上要确认这个同步钥匙串项能读到（macOS 上可能要加 `kSecUseDataProtectionKeychain`），**没把握，开发时测**。这一点决定 iPhone 和 Mac 是否算同一个用户、共用免费额度。
5. **权限弹窗**：
   - 麦克风（`NSMicrophoneUsageDescription` + 沙盒 `com.apple.security.device.audio-input`）；
   - 系统音频录制（`NSAudioCaptureUsageDescription`，进程截取用）；
   - 只有走 ScreenCaptureKit 才需要「屏幕录制」，推荐方案不需要；
   - 网络出站（沙盒 `com.apple.security.network.client`）。
6. **上架审核注意**：
   - 必须开沙盒（[审核指南 2.4.5](https://developer.apple.com/app-store/review/guidelines/#2.4.5)）。
   - 每个权限说明要写清楚「为什么要听系统声音」，截图要展示浮窗字幕。
   - 不能在后台偷偷录音，界面上要一直看得出「正在听」（菜单栏图标或浮窗状态）。
   - 审核员没有会议可开，审核备注里写清怎么测（比如放一段 YouTube 视频）。
   - 隐私说明里写清楚音频发到 Soniox，这条和 iOS 一致。

**风险**：

- 沙盒里的 Core Audio 进程截取能不能过，**没把握**，需要小样验证。不行就退到 ScreenCaptureKit（体验差一些）。
- 只支持 macOS 27，用 macOS 15 / 26 的人用不了。
- universal purchase 不可逆。

### C. Mac Catalyst

**用户能得到什么**：比 A 像 Mac App 一点（可调窗口大小、菜单栏），但底层还是 UIKit。能不能用 Core Audio 进程截取、浮窗，**没把握**，要用 AppKit 桥接插件才能做，反而比纯 SwiftUI 原生绕。

**工作量**：起步快（勾选一下就能编出来），1–2 周；但做到抓系统声音、浮窗，工作量和 B 差不多，还多一层桥接。

**风险**：Catalyst 上 App Attest 在 macOS 27 是否支持，没有正面说法，**没把握**。我们的界面本来就是 SwiftUI，用 Catalyst 没有明显好处。**不推荐**。

### 推荐：B，大致步骤

1. **现在**：负责人按第 1.3 节验证；按第 1.4 节把 Mac 最低版本改成 27（或关掉），关掉 Vision Pro。
2. **小样（1–2 天）**：一个沙盒开着、签名正常的最小 macOS 27 App，测三件事：Core Audio 进程截取能否弹权限并抓到 Zoom / 浏览器声音；原生 App Attest 能否在我们的后端注册成功；iCloud 钥匙串里的用户 ID 能否读到 iPhone 写的值。三样都过再往下做。
3. **工程（约 1 周）**：`project.yml` 加 macOS target（同 bundle id），共享代码抽出来，iOS 独有部分用 `#if os(iOS)` 隔开。
4. **Mac 专属功能（约 1–2 周）**：音频源选择（麦克风 / 会议软件 / 两者混合）、浮窗字幕、菜单栏入口。
5. **上架（几天 + 审核）**：App Store Connect 里同一个 App 记录加 macOS 平台，同一套订阅商品，提交审核。审核通过即替换 Mac 上的 iPhone 版。

---

## 3. 安卓版和 Windows 应用商店

### 3.1 网页版现在能做什么（读 `web/src` 的结果）

- 能做：麦克风实时字幕和翻译（`mic.ts`、`captioner.ts`，和 iOS 一样用 16 kHz PCM 直连 Soniox），选语言、术语表、字号、导出文字记录、防息屏（`wakeLock.ts`）。
- 要登录：Cognito 账号登录（`auth.ts`，OAuth 授权码 + PKCE）。`infra/cdk.json` 里 `catchline:selfSignUp` 为 `false`，**只有管理员手动开的账号能用**，外人注册不了。
- 没有付费，也没有额度：后端 `backend/src/handler.ts` 对登录用户直接签发 Soniox 临时 key，不记用量、不限额。
- 有 PWA manifest（`web/public/manifest.webmanifest`），但没看到 Service Worker。
- 只能听麦克风，浏览器里抓不到别的 App 的声音（只能靠「共享标签页音频」之类，体验差，没深查）。

结论：网页版现在是「自己用的工具」，**直接上架任何商店都不行**，得先补「开放注册 + 额度 + 付费」。

### 3.2 几种做法

| 做法 | 用户得到什么 | 大致工作量 | 风险 / 备注 |
| --- | --- | --- | --- |
| **原生安卓（Kotlin + Jetpack Compose）** | 和 iPhone 一样：手机放电脑边看字幕 | 4–6 周（界面、音频、Google Play Billing、后端加安卓验证和计费） | 要用 Play Integrity 替代 App Attest，后端加一套验证；Google Play 订阅和 Apple 订阅不通，用户 ID 也不通（没有 iCloud 钥匙串）。具体额度和条款**没核对** |
| **安卓用网页版包一层（TWA）上架 Google Play** | 体验接近网页版 | 2–3 周（主要是补注册和付费） | Google Play 对数字内容一般要求用 Play 结算，网页里接 Stripe 可能过不了审，**没核对** |
| **网页版做成 PWA 上架 Microsoft Store**（用 PWABuilder 打包） | Windows 上一个独立窗口，只能听麦克风 | 补 Service Worker + 开放注册 + 额度 + 付费（Stripe 之类）：2–4 周 | Microsoft Store 对非游戏 App 允许用第三方支付（[政策 10.8](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies)，具体条款**没逐条核对**）。最大问题：抓不到 Teams/Zoom 的声音，戴耳机就没用 |
| **原生 Windows（WinUI / .NET，WASAPI loopback 抓系统声音）** | 和 Mac 原生版一样：抓会议声音 + 浮窗 | 4–8 周 | 要单独的账号和付费体系，和 Apple 不通。**没深查** |

### 3.3 建议

- **先做 Mac 原生版**（第 2 节 B），它直接解决负责人自己的主要用法，而且能和 iPhone 共用订阅。
- **其次原生安卓**。安卓用户的用法和 iPhone 一样，产品不用重新设计；但要先定好跨平台账号怎么办（例如安卓也用「匿名 ID + Play Integrity + Play 订阅」，和 iOS 不通也可以接受）。
- **Windows 往后放**。PWA 便宜但只能听麦克风，跟「放个手机在旁边」相比优势不大；真正有价值的是抓系统声音，那得做原生 Windows。不管哪种，都要先把网页版的「开放注册 + 额度 + 付费」补上。

---

## 出处汇总（均核对于 2026-12-05）

- Apple，[DCAppAttestService.isSupported 文档](https://developer.apple.com/documentation/devicecheck/dcappattestservice/issupported)：Mac 上一律 false（含 Catalyst 和 Apple 芯片上的 iOS App）。
- Apple，[WWDC26 第 201 场 Secure your apps with App Attest](https://developer.apple.com/videos/play/wwdc2026/201/)：macOS 27 起支持；macOS 证书新增 ACL Blob。
- Apple 开发者论坛，[thread/831560](https://developer.apple.com/forums/thread/831560)（2026 年 6 月）：iPad App 在 macOS 27 上应和 iOS 27 一样。
- Apple 开发者论坛，[thread/831492](https://developer.apple.com/forums/thread/831492)（2026 年 6 月）：macOS 上只能在主 App 里用，扩展不行。
- Apple 开发者论坛，[thread/836329](https://developer.apple.com/forums/thread/836329)（2026 年 6 月）：macOS 27 只支持用户会话里的完整 Mac App。
- Apple 开发者论坛，[thread/682488](https://developer.apple.com/forums/thread/682488)（2021 年 6 月到 2026 年 6 月）：Mac 长期不支持，2026 年 6 月有人指向 WWDC26。
- Apple 开发者论坛，[thread/802590](https://developer.apple.com/forums/thread/802590)（2025 年 9–10 月）：iPhone 上约 0.23% 设备 `isSupported` 为 false。
- Apple，[Mac 上 iPhone/iPad App 可用性](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-of-iphone-and-ipad-apps-on-macs-with-apple-silicon/)、[Vision Pro 上 iPhone/iPad App 可用性](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/manage-availability-of-iphone-and-ipad-apps-on-apple-vision-pro)。
- Apple，[Add platforms（universal purchase）](https://developer.apple.com/help/app-store-connect/create-an-app-record/add-platforms)、[In-App Purchase 配置总览](https://developer.apple.com/help/app-store-connect/configure-in-app-purchase-settings/overview-for-configuring-in-app-purchases)。
- Apple，[Capturing system audio with Core Audio taps](https://developer.apple.com/documentation/coreaudio/capturing-system-audio-with-core-audio-taps)。
- Apple，[SwiftUI windowLevel(_:)](https://developer.apple.com/documentation/swiftui/scene/windowlevel(_:))。
- Apple，[App Review Guidelines 2.4.5](https://developer.apple.com/app-store/review/guidelines/#2.4.5)。
- Apple 开发者论坛，[thread/718279（ScreenCaptureKit 只抓音频）](https://developer.apple.com/forums/thread/718279)；TidBITS，[2024-08-19 录屏权限改为每月询问](https://tidbits.com/2024/08/19/apple-reduces-excessive-sequoia-permission-requests-shifts-to-monthly)。
- Microsoft，[Microsoft Store Policies](https://learn.microsoft.com/en-us/windows/apps/publish/store-policies)。
