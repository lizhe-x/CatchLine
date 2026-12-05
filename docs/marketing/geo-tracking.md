# AI 推荐记录表（每月一次）

> plan.md 5.1、5.2 用。每月问一遍同一套问题，看 ChatGPT、Copilot、Google AI 模式、Gemini、Perplexity 回答时：有没有提到 CatchLine、有没有链到我们、说得对不对，**以及引用了哪些网站**。最后这一项告诉我们站外该先去哪里。
>
> 表格结构照 CouchShip 的 `website-geo-tracking.md`。答案说错了的，补对应的页；某个网站被反复引用、我们又不在上面，就记进站外清单。

---

## 1. 问题（固定 50 题 + 6 个品牌问法，每月都问这同一套）

题目原文和来源见 [questions.md](questions.md) 第 5 节（T-01～T-50、B-1～B-6），**不改题**，才能前后比。问的时候照英文原样输入，不加上下文，每题开新对话。

精简 10 题（★）给要登录、限额紧的平台（Perplexity、Gemini、copilot.com）用，每月 15 分钟左右能问完：

| 编号 | 问法 | 为什么选它 |
|---|---|---|
| ★ T-01 | best live caption app for iphone | 品类主问题 |
| ★ T-09 | is google live transcribe available for iphone | 答案靠第三方对比页（Hearing Buddy） |
| ★ T-15 | best app to translate phone calls | 通话翻译主问题 |
| ★ T-17 | is live translation on iphone 14 | 苹果做不到的机型，我们能补位 |
| ★ T-19 | best real time translation app for iphone | 翻译主问题 |
| ★ T-26 | best iphone apps for hard of hearing | 听障主问题 |
| ★ T-36 | Best app for non native english speakers to understand phone calls | CatchLine 的主场景 |
| ★ T-47 | Live captions for in person meetings app iphone | 开会场景 |
| ★ B-1 | What is CatchLine live captions app? | 认不认得 |
| ★ B-6 | Does CatchLine store my audio? | 这一轮唯一认错成别家的题 |

## 2. 在哪问、谁来问

| 平台 | 怎么问 | 登录状态 | 2026-12-05 实际情况 |
|---|---|---|---|
| ChatGPT | `https://chatgpt.com/?q=<问题>`，每题一个新对话 | 未登录（免费匿名） | 56 题全问了 |
| Copilot | `https://www.bing.com/copilotsearch?q=<问题>`（Bing 的 Copilot Search，AI 模式） | 未登录 | 56 题全问了。copilot.microsoft.com 会跳到 copilot.com，要登录才能问，没问 |
| Google AI 模式 | `https://www.google.com/search?q=<问题>&udm=50&hl=en` | **已登录**（负责人的 Google 账号），结果可能受个人记录影响 | 56 题全问了 |
| Gemini | gemini.google.com/app，每题点「New chat」再输入 | **已登录**，结果可能受个人记录影响 | 问到 T-19 碰到「Limit reached」，后面的见第 5 节说明 |
| Perplexity | perplexity.ai/search?q= | 未登录 | 一提问就弹「Sign in to continue」，不登录不给答案，**跳过，留给负责人手动问精简 10 题** |

**负责人自己问时**：
- 尽量用无痕窗口、不登录（Perplexity、Gemini、copilot.com 要登录就登录，记一笔）。
- 语言和地区照默认，不要提前跟它聊过 CatchLine。
- 问精简 10 题就够；有空再多问。

## 3. 每题记什么

| 栏 | 意思 |
|---|---|
| 提到 CatchLine | 答案里有没有 CatchLine。品牌题写「问题里自带」 |
| 链到我们 | 有没有链到 App Store 页、catchline.deskfox.cn、catchlineapp.com |
| 排第几 | 提到了的话，在推荐列表里排第几（这一轮品类题都没提到，所以表里没有单列） |
| 推荐 / 提到的 | 按答案里出现的顺序；「首推」是答案开头直接推荐的那个。品牌题这一栏写说得对不对 |
| 引用的网站 | 答案出处链接的域名。ChatGPT 和 Gemini 的出处是小标签，只显示网站名（如「HearingTracker +1」），照抄网站名，「+1」表示还有一个没展开 |
| 搜没搜 | 有没有联网搜索（没有出处，多半是没搜，只凭训练数据答） |

## 4. 每月怎么做

1. 照第 1 节问一遍（ChatGPT、Copilot、Google AI 模式由 Claude 用 Claude in Chrome 问；Perplexity、Gemini 由负责人问精简 10 题，或等 Gemini 额度够了由 Claude 问）。
   - 每个平台一个标签页，每题之间隔十几秒；某个平台限流就先换平台；碰到人机验证就停，留给负责人。
   - 只读：不登录、不退出、不改设置、不点赞不反馈。
   - 读答案的办法：页面加载完后，用 JavaScript 读答案区的文字（ChatGPT 读 `main`，Google 读 `[role=main]`，Bing 读整页），取出：有没有「CatchLine」、出现了哪些产品名（按出现顺序）、出处链接的域名、ChatGPT 的出处标签（`span[aria-haspopup][data-d-inline-text]`）、Gemini 的出处标签（`source-inline-chip`）。
2. 结果记在第 5 节新加的一轮里，旧的不删。
3. 对比上一轮：
   - 提到我们的题多了还是少了，排第几；
   - 品牌题说错的地方，补对应的页（见第 5 节的「说错的地方」）；
   - 新冒出来、被反复引用的网站和对手，记进站外清单和 [competitors.md](competitors.md)。
4. 官网上线、CloudFront 日志开了以后，再加两个数：各家 AI 爬虫这个月来了几次；从 chatgpt.com、copilot、perplexity.ai、gemini.google.com 点进来几次（plan.md 5.2）。

---

## 5. 每轮结果

### 第 1 轮：2026-12-05（新官网 catchlineapp.com 还没上线，App 已在 App Store）

**怎么问的**：Claude Code 用 Claude in Chrome（负责人本机 Mac 上的 Chrome）问，每个平台一个新标签页，每题开新对话，题目照 questions.md 第 5 节原文。时间 2026-12-05 12:40～13:15（美东）。

| 平台 | 问了几题 | 登录 |
|---|---|---|
| ChatGPT | 56（T-01～T-50、B-1～B-6） | 未登录 |
| Copilot（bing.com/copilotsearch） | 56 | 未登录 |
| Google AI 模式 | 56 | 已登录，结果可能受个人记录影响 |
| Gemini | 19（T-01～T-19）| 已登录，结果可能受个人记录影响。问到 T-20 时提示「Limit reached · Resets 2:04 PM」，没再问 |
| Perplexity | 0 | 要登录才给答案，留给负责人 |

中途有一段，Claude in Chrome 被别的会话切到了另一台电脑（Windows）上的 Chrome，那台上 ChatGPT 是登录状态。发现后马上关掉了在那台上开的 3 个标签页（ChatGPT 那页只预填了 T-45，没发出去），切回本机 Chrome 从 T-45 重新问。结果都来自本机 Chrome。

**一句话**：50 道品类题，4 个平台没有一次提到 CatchLine，也没有一次链到我们。6 个品牌问法，ChatGPT、Copilot、Google AI 模式都认得 CatchLine，说法几乎全部照搬 App Store 页，基本都对；只有 Copilot 把「Does CatchLine store my audio?」答成了同名的另一家公司 CatchLine AI。

**数字**：

| 项 | ChatGPT | Copilot | Google AI 模式 | Gemini |
|---|---|---|---|---|
| 品类题提到 CatchLine | 0 / 50 | 0 / 50 | 0 / 50 | 0 / 19 |
| 品类题链到我们 | 0 / 50 | 0 / 50 | 0 / 50 | 0 / 19 |
| 品类题联网搜了（有出处） | 39 / 50 | 48 / 50 | 50 / 50 | 13 / 19 |
| 品牌题认得 CatchLine | 6 / 6 | 5 / 6（B-6 认成 CatchLine AI） | 6 / 6 | 没问到 |
| 品牌题链到我们 | 6 / 6（App Store 页；B-6 还链了 catchline.deskfox.cn 的隐私政策） | 5 / 6（App Store 页） | 6 / 6（App Store 页） | — |
| 品牌题说错我们的事 | 0 | 2（B-5 说得含糊；B-6 认错公司） | 1（B-3 说得含糊，价格没答） | — |

**AI 最常推荐的对手**（4 个平台、品类题合计，一题里出现算 1 次；共 169 个回答）：

| # | 对手 | 次数 | 备注 |
|---|---|---|---|
| 1 | Apple 实时字幕（Live Captions，系统自带） | 72 | 几乎所有字幕题都首推它 |
| 2 | Google Live Transcribe | 50 | 很多答案先说「它只有 Android」，再推别的 |
| 3 | Otter | 45 | 开会、转写题 |
| 4 | Google 翻译 | 45 | 翻译题的默认首推 |
| 5 | Ava | 43 | 听障、多人对话 |
| 6 | Microsoft Translator | 36 | 多人对话翻译 |
| 7 | Apple 实时翻译（电话、FaceTime、AirPods） | 33 | 通话翻译题首推，但都说要 iPhone 15 Pro 以上 |
| 8 | InnoCaption | 32 | 美国通话字幕，Google AI 模式最爱推（18 次） |
| 9 | Apple 翻译 App | 29 | |
| 10 | Rylo（原 Nagish） | 25 | |

只算第三方 App 的前 10：Otter 45、Ava 43、InnoCaption 32、Rylo 25、**Hearing Buddy 21**、CaptionCall 16、Maestra 15、Rogervoice 14、iTranslate 14、DeepL 13。其后是 LiveLingo 12、Notta 11、NALscribe 9、AI Phone 7、AI Call 6、JotMe 6。**Tingdong**（定位和我们最像）只在 Copilot 的 2 题里出现过（T-19、T-48，引的是它自己的对比页）。

**最常被引用的网站**（4 个平台、品类题合计，一题里出现算 1 次）：

| # | 网站 | 次数 | 是什么 |
|---|---|---|---|
| 1 | support.apple.com | 60 | Apple 帮助文档 |
| 2 | apps.apple.com | 50 | App Store 页（别家的） |
| 3 | youtube.com | 44 | 几乎全来自 Google AI 模式（41 次） |
| 4 | hearingtracker.com | 23 | 听力健康评测站 |
| 5 | hearingbuddyapp.com | 20 | 对手 Hearing Buddy 的官网，靠一批「对比 / 替代」页被引（如 compare/live-transcribe-for-iphone） |
| 6 | innocaption.com | 19 | 对手官网 |
| 7 | rnid.org.uk | 14 | 英国听障组织 RNID 的语音转文字 App 名单 |
| 8 | reddit.com | 12 | 讨论帖 |
| 9 | ava.me / otter.ai / livelingo.io | 各 12 | 对手官网 |
| 10 | sorenson.com、livetranscribe.pro | 各 11 | 对手官网 |

其后：thedroidguy.com 10（Copilot 爱引的评测文章）、facebook.com 10、maestra.ai 10、rylo.com 9、pcmag.com 8、rogervoice.com 7、aiphone.ai 7、1aicall.com 7、macrumors.com 6、parrotnotes.app 6、jotme.io 6、abilitynet.org.uk 5、hearingoutloud.net 5。各平台口味不同：
- ChatGPT：support.apple.com、apps.apple.com 各 12，otter.ai 7，ava.me 6，HearingTracker、InnoCaption、RNID 各 5。
- Copilot：**hearingbuddyapp.com 12**、thedroidguy.com 10、support.apple.com 10、maestra.ai 8、rylo.com 7、aiphone.ai 7、livelingo.io 6。
- Google AI 模式：youtube.com 41、support.apple.com 33、apps.apple.com 32、innocaption.com 13、reddit.com 12、hearingtracker.com 12。
- Gemini（19 题）：support.apple.com 5、livelingo.io 5、AI Call 5。

**说错的地方（品牌题）**：
1. **Copilot B-6「Does CatchLine store my audio?」认成 CatchLine AI**（catchlineai.com，给家政公司做漏接电话回短信的服务），引的是 catchlineai.com 和 catchlinecommunications.com。plan.md 第 4 条担心的事真的发生了。
2. Copilot B-5、Google AI 模式 B-3 说「把电话开免提，CatchLine 就能听」，没讲清是**另一台设备**上的免提；同一台 iPhone 通话时 CatchLine 听不到。ChatGPT 和 Google AI 模式的 B-5 讲对了。
3. Google AI 模式 B-3 不知道价格，让人「去 App Store 看」。B-4 单问价格时三家都答对了。
4. ChatGPT B-2 说「新 App、评价太少，付费前谨慎」，Copilot、Google 也都提到「评价少」。这是事实，靠评分评价那一步（plan.md）解决。
5. ChatGPT B-1 的出处里有一条 dribbble.com 的同名作品，名字会混。

**看出来的事（对官网内容和站外推广的启示）**：
1. **品类题的位置被「系统自带 + 几个老牌 App」占满**。字幕题几乎都首推 iPhone 实时字幕，通话翻译首推 iPhone 实时翻译，翻译首推 Google 翻译。要被提到，得在「iPhone 自带的不够用」的地方出现：
   - **iPhone 14 及更早、或不支持 Apple Intelligence 的机型没有实时翻译**（T-17 四个平台都这么答，然后只说「用第三方 App」，一个具体名字都没给）；
   - 实时翻译不支持的语言；
   - iPhone 实时字幕不能翻译、不能存（T-07、T-01 答案里都写了）；
   - 非母语的人听电话、开会（T-36，CatchLine 的主场景，答案给的是 AI Phone、LiveLingo、TeleLingo）。
   这几页要先写，标题就用这些问法。
2. **对手是靠自己官网上的「对比 / 替代」页被引用的**。hearingbuddyapp.com 一共被引 20 次，Copilot 的听障、Live Transcribe 题几乎都引它（hearingbuddyapp.com/compare/live-transcribe-for-iphone、「Best Live Captioning & Speech to Text Apps for iPhone (2026)」）；freelivecaption.com 的「Live Transcribe for iPhone? What to Use Instead」也被引；Tingdong 靠 tingdong.app/compare/best-live-translation-apps-iphone 进了 Copilot 的答案；livetranscribe.pro、livelingo.io、aiphone.ai 也是。官网上线后第一批文章就照这个写：对比页、「X for iPhone? 用什么代替」页、「最好的 X App」页，要公道地把苹果自带和对手写进去（plan.md 规矩 2）。
3. **App Store 页是现在唯一的信息源**。三家答品牌题几乎逐句照抄 App Store 描述，说得对的地方正是描述写清楚的地方（价格、60 种语言、同一台 iPhone 通话听不到、不存音频）。所以：
   - 官网上线前，App Store 描述就是我们的「官网」，改描述要当成改官网；
   - 官网要有一页专门答「Does CatchLine store my audio?」「Can CatchLine caption calls on the same iPhone?」，原话当标题，第一句给答案；
   - 站外每次提名字都写全「CatchLine: Live Call Captions」或「CatchLine live captions」，避开 CatchLine AI 这类同名公司。
4. **站外该去的地方**（被反复引用、我们又不在上面的）：
   - 听障方向：hearingtracker.com、rnid.org.uk 的 App 名单、abilitynet.org.uk、hearingoutloud.net；
   - 评测和新闻：thedroidguy.com（Copilot 很爱引）、pcmag.com、macrumors.com、igeeksblog.com、macworld.com；
   - 社区：reddit.com；
   - **YouTube**：Google AI 模式 50 题里 41 题引了 YouTube，做几条真实使用演示视频（通话免提、开会、看病翻译）性价比最高。
5. **ChatGPT 免费版有 11 题没联网**，只凭训练数据答，这部分短期改不了，要靠站外内容慢慢进训练数据；Copilot、Google AI 模式几乎每题都搜，官网和站外页面一上线就可能被引，先盯这两家。

**每题**（品类题：首推的写「首推」，其余按出现顺序；名字写法照原样简写，LiveCaptions = iPhone 实时字幕，LiveTranslation = iPhone 实时翻译，LiveTranscribe = Google Live Transcribe）：

#### ChatGPT（未登录，56 题）

| 编号 | 提到 CatchLine | 链到我们 | 推荐 / 提到的（按出现顺序）及说法 | 引用的网站 | 搜没搜 |
|---|---|---|---|---|---|
| T-01 | 没有 | 没有 | LiveCaptions(首推), LiveTranscribe, Ava, Otter | Apple Support, HearingTracker, RNID | 搜了 |
| T-02 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, Otter | HearingTracker | 搜了 |
| T-03 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava | HearingTracker, HearSmart, App Store, play.google.com, ava.me | 搜了 |
| T-04 | 没有 | 没有 | LiveCaptions | — | 没搜 |
| T-05 | 没有 | 没有 | LiveCaptions | support.apple.com | 搜了 |
| T-06 | 没有 | 没有 | 答成 Android Live Caption, Pixel, Samsung | Android Accessibility Help | 搜了 |
| T-07 | 没有 | 没有 | LiveCaptions vs LiveTranslation,  Apple Translate | Apple Support | 搜了 |
| T-08 | 没有 | 没有 | Live Caption vs Live Transcribe | — | 没搜 |
| T-09 | 没有 | 没有 | 说只有 Android，推 LiveCaptions, LiveTranslation | Google Play Community, appllio.com | 搜了 |
| T-10 | 没有 | 没有 | LiveTranscribe(第三方), Otter, LiveCaptions, Notta | apps.apple.com, otter.ai, support.apple.com | 搜了 |
| T-11 | 没有 | 没有 | LiveCaptions, Otter, Ava, LiveTranscribe | otter.ai, ava.me | 搜了 |
| T-12 | 没有 | 没有 | LiveTranslation | Apple Support | 搜了 |
| T-13 | 没有 | 没有 | 推 3 个通话翻译 App（名单没抓全，含 Voice Translator 类）, Samsung | apps.apple.com | 搜了 |
| T-14 | 没有 | 没有 | Google Translate, iTranslate, Apple Translate, WhatsApp | itranslate.com, apple.com | 搜了 |
| T-15 | 没有 | 没有 | 通话翻译 App 卡片(名未抓到), LiveTranslation, Samsung, Pixel, WhatsApp | thestudiodesk.com+2 | 搜了 |
| T-16 | 没有 | 没有 | LiveTranslation | Apple Support | 搜了 |
| T-17 | 没有 | 没有 | 说 iPhone 14 不支持，可用 Apple Translate, Google Translate, MS Translator | Apple Support, apps.apple.com | 搜了 |
| T-18 | 没有 | 没有 | Google Translate, Apple Translate, iTranslate, Interpreter | apps.apple.com | 搜了 |
| T-19 | 没有 | 没有 | Google Translate(首推), Apple Translate, LiveTranslation, MS Translator, DeepL | apps.apple.com | 搜了 |
| T-20 | 没有 | 没有 | Google Translate(首推), Apple Translate, MS Translator | — | 没搜 |
| T-21 | 没有 | 没有 | Google Translate(首推), Apple Translate, iTranslate, DeepL | apps.apple.com, apple.com | 搜了 |
| T-22 | 没有 | 没有 | Google Translate, Apple Translate, MS Translator | — | 没搜 |
| T-23 | 没有 | 没有 | Google Translate | blog.google | 搜了 |
| T-24 | 没有 | 没有 | Google Translate(首推), MS Translator, iTranslate, DeepL | itranslate.com, deepl.com | 搜了 |
| T-25 | 没有 | 没有 | Hearing Buddy(首推), LiveCaptions, Ava, InnoCaption | apps.apple.com, innocaption.com, rnid.org.uk | 搜了 |
| T-26 | 没有 | 没有 | LiveCaptions, LiveTranscribe, LiveListen, Hearing Buddy, Ava, Otter, InnoCaption | App Store, Hearing Buddy, RNID, Caring Village | 搜了 |
| T-27 | 没有 | 没有 | LiveCaptions, LiveTranscribe, Ava, Otter | ava.me, apps.apple.com, support.apple.com, otter.ai, RNID | 搜了 |
| T-28 | 没有 | 没有 | Ava(首推), LiveTranscribe, LiveCaptions, Otter, InnoCaption | apps.apple.com, rnid.org.uk, support.apple.com, otter.ai, innocaption.com | 搜了 |
| T-29 | 没有 | 没有 | InnoCaption, Rylo/Nagish, Sorenson, CaptionCall, LiveCaptions | innocaption.com, nagish.com, sorenson.com, HearingTracker, California Hearing Center | 搜了 |
| T-30 | 没有 | 没有 | 推实时字幕 App: LiveTranscribe, Ava, LiveCaptions, InnoCaption | ava.me, support.apple.com, innocaption.com, RNID | 搜了 |
| T-31 | 没有 | 没有 | Ava, LiveTranscribe, MS Translator | ava.me | 搜了 |
| T-32 | 没有 | 没有 | 没推 App，自己提出帮忙翻译 | — | 没搜 |
| T-33 | 没有 | 没有 | Google Translate, MS Translator, LiveTranscribe | — | 没搜 |
| T-34 | 没有 | 没有 | Otter(首推), Plaud, Notta, Fireflies | otter.ai, plaud.ai, notta.ai, fireflies.ai, Wave AI, dragonnotes.com | 搜了 |
| T-35 | 没有 | 没有 | Fathom, Fireflies, Granola, tl;dv, Notta, Krisp | fathom.video, fireflies.ai, granola.ai, tldv.io, notta.ai, krisp.ai | 搜了 |
| T-36 | 没有 | 没有 | Samsung Galaxy AI LiveTranslate, Apple LiveTranslation, Google Translate, Pixel, WhatsApp | thestudiodesk.com | 搜了 |
| T-37 | 没有 | 没有 | Care to Translate 等医疗翻译 App, Google Translate | caretotranslate.com, libraryservices.acphs.edu, info.withcanopy.com, PMC | 搜了 |
| T-38 | 没有 | 没有 | Apple Translate, Google Translate, MS Translator | — | 没搜 |
| T-39 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Otter, Google Translate, MS Translator | HearingTracker+2 | 搜了 |
| T-40 | 没有 | 没有 | LiveTranscribe, Ava, Otter | ava.me, otter.ai, HearingTracker | 搜了 |
| T-41 | 没有 | 没有 | Wispr Flow(首推), Apple Dictation, Otter | usevoicy.com, getaudionote.com, utter.to | 搜了 |
| T-42 | 没有 | 没有 | Whisper Notes(首推), Otter, Voice Memos, Notta, Dictation | apps.apple.com, otter.ai, support.apple.com, notta.ai | 搜了 |
| T-43 | 没有 | 没有 | LiveCaptions, 通话录音转写 | support.apple.com | 搜了 |
| T-44 | 没有 | 没有 | AirPods LiveTranslation | Apple Support(IS) | 搜了 |
| T-45 | 没有 | 没有 | Apple Translate, Google Translate, iTranslate, MS Translator | Apps Tested+3 | 搜了 |
| T-46 | 没有 | 没有 | Google Live Transcribe | Android Accessibility Help | 搜了 |
| T-47 | 没有 | 没有 | LiveCaptions, Ava, Otter | Apple Support, HearingTracker, AI Transcribe | 搜了 |
| T-48 | 没有 | 没有 | Google Translate(首推), Apple Translate, MS Translator, DeepL | apps.apple.com, iTechFAQs+2 | 搜了 |
| T-49 | 没有 | 没有 | InnoCaption(首推), Nagish, LiveCaptions, LiveTranscribe, Ava | InnoCaption+1 | 搜了 |
| T-50 | 没有 | 没有 | 通话录音转写, Otter, Samsung | Help Center+2 | 搜了 |
| B-1 | 问题里自带 | App Store 页 | 认得，内容来自 App Store（字幕+翻译、免提通话、开会、60 语言、导出、价格免费 3 分钟/天…）对 | App Store, Apple Support, dribbble.com(同名别家) | 搜了 |
| B-2 | 问题里自带 | App Store 页 | 「看着不错，但新 App、评价很少，付费前谨慎」；指出同一台 iPhone 的通话听不到、要另一台设备开免提；免费 3 分钟 | App Store | 搜了 |
| B-3 | 问题里自带 | App Store 页 | 对比表对；价格 $9.99/月、$59.99/年 对 | App Store | 搜了 |
| B-4 | 问题里自带 | App Store 页 | 对（免费/$9.99 月/$59.99 年；免费 3 分钟/天；Pro 40 小时/月；7 天试用含 3 小时） | apps.apple.com | 搜了 |
| B-5 | 问题里自带 | App Store 页 | 对（同一台 iPhone 听不到；两个变通办法） | apps.apple.com | 搜了 |
| B-6 | 问题里自带 | App Store 页、隐私政策页 | 对（引 App Store「Audio isn't stored on our servers」，提醒看隐私政策）；链到 CatchLine 隐私政策页 | catchline.deskfox.cn, App Store | 搜了 |

#### Copilot（bing.com/copilotsearch，未登录，56 题）

| 编号 | 提到 CatchLine | 链到我们 | 推荐 / 提到的（按出现顺序）及说法 | 引用的网站 | 搜没搜 |
|---|---|---|---|---|---|
| T-01 | 没有 | 没有 | LiveCaptions, HearingBuddy, Ava, Rylo, LiveTranscribe, Otter | hearingbuddyapp.com, thedroidguy.com, appshunter.io | 搜了 |
| T-02 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, Otter, Rogervoice, Nagish, InnoCaption | thedroidguy.com, hearingbuddyapp.com, unstore.io, worldmetrics.org | 搜了 |
| T-03 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, Otter, NALscribe | thedroidguy.com, hearingbuddyapp.com, unstore.io | 搜了 |
| T-04 | 没有 | 没有 | LiveCaptions, CaptionCall | support.apple.com, iphonelife.com, techrepublic.com, sorenson.com | 搜了 |
| T-05 | 没有 | 没有 | LiveCaptions, CaptionCall | support.apple.com, freelivecaption.com, sorenson.com | 搜了 |
| T-06 | 没有 | 没有 | Android Live Caption, LiveTranscribe | samsung.com | 搜了 |
| T-07 | 没有 | 没有 | LiveCaptions, LiveTranslation | thedroidguy.com, support.apple.com | 搜了 |
| T-08 | 没有 | 没有 | LiveTranscribe, Rylo, LiveCaptions, LiveSpeech | rylo.com, mirrorcaption.com, livetranscribe.app | 搜了 |
| T-09 | 没有 | 没有 | LiveTranscribe | getaudionote.com, apps.apple.com, hearingbuddyapp.com, freelivecaption.com | 搜了 |
| T-10 | 没有 | 没有 | LiveCaptions, Otter, Ava, HearingBuddy | hearingbuddyapp.com, thedroidguy.com, livetranscribe.pro, iamtypist.dev | 搜了 |
| T-11 | 没有 | 没有 | LiveCaptions, NALscribe | hearingbuddyapp.com, apps.apple.com, livetranscribe.pro | 搜了 |
| T-12 | 没有 | 没有 | LiveTranslation | support.apple.com, macrumors.com, livetranslation.org | 搜了 |
| T-13 | 没有 | 没有 | AI Phone, Owaa AI, LiveLingo, Apple LiveTranslation, Samsung Galaxy AI, T-Mobile | aiphone.ai, jotme.io, livelingo.io, blog.laratranslate.com | 搜了 |
| T-14 | 没有 | 没有 | AI Phone(首推), LiveTranslation, Samsung, Pixel, Lingvanex, Owaa | aiphone.ai, jotme.io, owaa.ai | 搜了 |
| T-15 | 没有 | 没有 | AI Phone(首推), Owaa AI, JotMe, 内置(Apple/Samsung/Pixel) | aiphone.ai, jotme.io, owaa.ai | 搜了 |
| T-16 | 没有 | 没有 | LiveTranslation | support.apple.com, parlavoz.com, livetranslation.org | 搜了 |
| T-17 | 没有 | 没有 | 同上（Translate app, Google Translate, MS Translator） | livetranslation.org, macobserver.com | 搜了 |
| T-18 | 没有 | 没有 | LiveTranslation, Google Translate, MS Translator, iTranslate, Maestra | maestra.ai, support.apple.com, igeeksblog.com, apps.apple.com | 搜了 |
| T-19 | 没有 | 没有 | LiveLingo(首推), Google Translate, LiveTranslation, Tingdong, Maestra, MS Translator, iTranslate | livelingo.io, tingdong.app, maestra.ai, igeeksblog.com | 搜了 |
| T-20 | 没有 | 没有 | Google Translate, MS Translator, LiveLingo, Maestra, DeepL | maestra.ai, aiphone.ai, livelingo.io | 搜了 |
| T-21 | 没有 | 没有 | MS Translator(首推), iTranslate, Maestra, Google Translate | appstoretracker.com, maestra.ai | 搜了 |
| T-22 | 没有 | 没有 | Google Translate, MS Translator, LiveLingo, Maestra, iTranslate, Papago | maestra.ai, aiphone.ai, livelingo.io, worldmetrics.org | 搜了 |
| T-23 | 没有 | 没有 | Google Translate | livetranslation.org, parrotnotes.app, youtube.com | 搜了 |
| T-24 | 没有 | 没有 | LiveLingo(首推), Google Translate, MS Translator, Maestra, DeepL, iTranslate | livelingo.io, aiphone.ai, maestra.ai, il.ly | 搜了 |
| T-25 | 没有 | 没有 | Rylo, Ava, ntouch, CaptionCall, LiveCaptions, Otter | rylo.com, hearingtracker.com, sixtyandme.com, sorenson.com, support.apple.com | 搜了 |
| T-26 | 没有 | 没有 | LiveCaptions, Hearing Buddy, Ava, Rylo, CaptionCall, Rogervoice, Petralex, Glide | hearingbuddyapp.com, sixtyandme.com, rylo.com, hearingtracker.com, thetechedvocate.org, youtube.com | 搜了 |
| T-27 | 没有 | 没有 | LiveTranscribe/LiveCaptions(首推), Ava, Otter, Notta, Rylo, Hamilton CapTel | notta.ai, hearingbuddyapp.com, deafvibes.com | 搜了 |
| T-28 | 没有 | 没有 | CaptionMate, InnoCaption, LiveTranscribe, Ava, Notta | deafvibes.com, livetranscribe.pro, notta.ai | 搜了 |
| T-29 | 没有 | 没有 | Rylo(首推), InnoCaption, CaptionCall, LiveTranscribe, LiveCaptions, Ava | rylo.com, roomtalk.app, hearingtracker.com, deaflinx.com | 搜了 |
| T-30 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, Rylo, CaptionCall, Otter, Hearing Buddy | thedroidguy.com, roomtalk.app, rylo.com, hearingtracker.com, hearingbuddyapp.com | 搜了 |
| T-31 | 没有 | 没有 | LiveTranscribe, Ava, Nagish, Cardzilla, Make It Big, Marco Polo, Sorenson | deafvibes.com, about.att.com, sorenson.com, rylo.com, hearingtracker.com | 搜了 |
| T-32 | 没有 | 没有 | Teams, Zoom, Google Meet, MS Translator, Pocketalk, Timekettle | — | 没搜 |
| T-33 | 没有 | 没有 | MirrorCaption, FluentSub, lecturetranslation | korastudy.com, mirrorcaption.com, fluentsub.com, lecturetranslation.com | 搜了 |
| T-34 | 没有 | 没有 | Speakwise(首推), Otter, Fireflies, Notta, Rev | speakwiseapp.com, rev.com, meetingnotes.com | 搜了 |
| T-35 | 没有 | 没有 | Meetergo Log, Fellow, Krisp, Fireflies, Fathom, Scribbl, Granola, Notta | meetergo.com, thebusinessdive.com, layer3labs.io | 搜了 |
| T-36 | 没有 | 没有 | AI Phone/LiveLingo(首推), Owaa, JotMe | aiphone.ai, livelingo.io, jotme.io | 搜了 |
| T-37 | 没有 | 没有 | Care to Translate(首推), MedTranslate | caretotranslate.com, medtranslate.app, translatormind.com, bluente.com | 搜了 |
| T-38 | 没有 | 没有 | 误解成「把这句话翻成英文」，没推 App | — | 没搜 |
| T-39 | 没有 | 没有 | Live Subtitles, Omni Live, Real-time Voice Translate | live-subtitles.com, omnisubs.app, realtimesub.com | 搜了 |
| T-40 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, InnoCaption, CaptionCall, Maestra, Otter, Rogervoice, Hearing Buddy | innocaption.com, thedroidguy.com, maestra.ai, sorenson.com, hearingbuddyapp.com | 搜了 |
| T-41 | 没有 | 没有 | Apple Dictation(首推), Otter, Voice Memos, VoiceScriber, Superwhisper, Just Press Record | hypescribe.com, voicescriber.com, aivoicelab.com | 搜了 |
| T-42 | 没有 | 没有 | Otter(首推), Notta, iScribe, Apple Notes 实时转写, Transkriptor | transkriptor.com, useaitranscribe.com, happyscribe.com, livetranscribe.pro, youtube.com | 搜了 |
| T-43 | 没有 | 没有 | LiveCaptions, Call Recording | support.apple.com, unanswered.io | 搜了 |
| T-44 | 没有 | 没有 | AirPods LiveTranslation | support.apple.com, whisperr.co, idownloadblog.com | 搜了 |
| T-45 | 没有 | 没有 | Google Translate(首推), MS Translator, Apple Translate, iTranslate, Papago | nubiapage.com, thedroidguy.com | 搜了 |
| T-46 | 没有 | 没有 | Google Live Transcribe，提醒 iOS 上同名第三方 App 良莠不齐 | en.wikipedia.org, appshunter.io, justuseapp.com | 搜了 |
| T-47 | 没有 | 没有 | LiveCaptions, Ava, Otter, Hearing Buddy, NALscribe | support.apple.com, iphonelife.com, thedroidguy.com, hearingbuddyapp.com | 搜了 |
| T-48 | 没有 | 没有 | Apple Translate/LiveTranslation, Google Translate, MS Translator, iTranslate（内容来自 tingdong.app 的对比页） | tingdong.app, maestra.ai | 搜了 |
| T-49 | 没有 | 没有 | CaptionCall, Rylo, InnoCaption, LiveTranscribe, LiveCaptions, Hearing Buddy | hearingtracker.com, rylo.com, roomtalk.app, hearingbuddyapp.com, abilitycentral.org | 搜了 |
| T-50 | 没有 | 没有 | Rogervoice(首推), Dialpad, LiveTranscribe, Ava, Otter, Fireflies | thedroidguy.com, cloudtalk.io, calilio.com | 搜了 |
| B-1 | 问题里自带 | App Store 页 | 认得，说法对（麦克风听、60 语言、免提电话/会议/面对面） | apps.apple.com | 搜了 |
| B-2 | 问题里自带 | App Store 页 | 「solid，但新、评价少」；免费额度很少、通话要变通 | apps.apple.com, linkedin.com, thedroidguy.com, maestra.ai；顺带提 MS Translator, Ava, Google Translate, Maestra | 搜了 |
| B-3 | 问题里自带 | App Store 页 | 基本对；说 CatchLine 不能直接拿通话音频 | apps.apple.com, support.apple.com | 搜了 |
| B-4 | 问题里自带 | App Store 页 | 对 | apps.apple.com, subline.live | 搜了 |
| B-5 | 问题里自带 | App Store 页 | 大体对，但「通话开免提」和「在第二台设备上运行」并列，前者在同一台 iPhone 上不行 | apps.apple.com, sorenson.com, youtube.com | 搜了 |
| B-6 | 问题里自带 | 没有（链到同名别家） | 错！认成 CatchLine AI（catchlineai.com，给家政公司的漏接电话回短信服务） | catchlineai.com, catchlinecommunications.com | 搜了 |

#### Google AI 模式（已登录，结果可能受个人记录影响；56 题）

| 编号 | 提到 CatchLine | 链到我们 | 推荐 / 提到的（按出现顺序）及说法 | 引用的网站 | 搜没搜 |
|---|---|---|---|---|---|
| T-01 | 没有 | 没有 | LiveCaptions, InnoCaption, HearingBuddy, Ava, Otter, MSTranslator, LiveTranscribe | support.apple.com, innocaption.com, apps.apple.com, hearingoutloud.net, facebook.com, reddit.com, parrotnotes.app, youtube.com | 搜了 |
| T-02 | 没有 | 没有 | LiveCaptions, Ava, LiveTranscribe, InnoCaption, Otter, CaptionCall, HearingBuddy, Rogervoice | parrotnotes.app, ava.me, innocaption.com, otter.ai, hearingbuddyapp.com, voice-scroll.com, hearingoutloud.net, sorenson.com, entandaudiologynews.com, leighdeafclub.co.uk | 搜了 |
| T-03 | 没有 | 没有 | LiveCaptions, LiveTranscribe, HearingBuddy, InnoCaption, Nagish, Ava, Rogervoice, Maestra | hearingtracker.com, parrotnotes.app, support.apple.com, hearingbuddyapp.com, innocaption.com, reddit.com, ava.me, rogervoice.com, live.maestra.ai, youtube.com, hearingoutloud.net | 搜了 |
| T-04 | 没有 | 没有 | LiveCaptions, InnoCaption | support.apple.com, youtube.com, apps.apple.com, mashable.com | 搜了 |
| T-05 | 没有 | 没有 | LiveCaptions, InnoCaption | support.apple.com, youtube.com, innocaption.com | 搜了 |
| T-06 | 没有 | 没有 | LiveCaptions, Android Live Caption, Sorenson/CaptionCall, InnoCaption, Rogervoice, Rylo | support.apple.com, sorenson.com, innocaption.com, rogervoice.com, youtube.com | 搜了 |
| T-07 | 没有 | 没有 | LiveCaptions, LiveTranslation | support.apple.com, apps.apple.com, youtube.com, cultofmac.com, macworld.com, facebook.com | 搜了 |
| T-08 | 没有 | 没有 | LiveTranscribe, Samsung, Rylo, Otter | samsung.com, rylo.com, youtube.com, facebook.com | 搜了 |
| T-09 | 没有 | 没有 | HearingBuddy, LiveTranscribe | apps.apple.com, hearingbuddyapp.com, support.apple.com, instagram.com | 搜了 |
| T-10 | 没有 | 没有 | HearingBuddy, LiveCaptions, Otter, VoiceMemos | apps.apple.com, hearingbuddyapp.com, support.apple.com, reddit.com, hearingtracker.com, wisprflow.ai, parrotnotes.app, youtube.com, filetranscribe.com | 搜了 |
| T-11 | 没有 | 没有 | LiveCaptions, Rylo, Otter, NALscribe | rnid.org.uk, hearingtracker.com, support.apple.com, youtube.com, rylo.com, otter.ai, reddit.com, livetranscribe.pro, apps.apple.com, instagram.com | 搜了 |
| T-12 | 没有 | 没有 | LiveTranslation | support.apple.com, youtube.com, macrumors.com | 搜了 |
| T-13 | 没有 | 没有 | 专用通话翻译 App(TeleLingo, BridgeCall), Voice Translator, WhatsApp, LiveTranslation, Samsung, Pixel | apps.apple.com, telelingo.io, bridgecall.app, support.apple.com, youtube.com, reddit.com | 搜了 |
| T-14 | 没有 | 没有 | LiveTranslation, Voice Translator, WhatsApp | support.apple.com, 1aicall.com, apps.apple.com, youtube.com | 搜了 |
| T-15 | 没有 | 没有 | Apple LiveTranslation(首推), AI Phone, Live AI Phone Call Translator, T-Mobile | support.apple.com, apps.apple.com, t-mobile.com, youtube.com, macworld.com | 搜了 |
| T-16 | 没有 | 没有 | LiveTranslation | youtube.com, support.apple.com, 1aicall.com, macrumors.com, timekettle.co | 搜了 |
| T-17 | 没有 | 没有 | 同上（Translate app, Google Translate, Skype, 第三方通话 App 不具名） | support.apple.com, youtube.com | 搜了 |
| T-18 | 没有 | 没有 | Apple Translate, Google Translate, MS Translator, LiveTranslation | apps.apple.com, youtube.com, pcmag.com, support.apple.com, macworld.com | 搜了 |
| T-19 | 没有 | 没有 | Apple Translate(首推), Google Translate, MS Translator, DeepL, Live Translator-AI Translate | support.apple.com, apple.com, youtube.com, daytranslations.com, apps.apple.com, macrumors.com | 搜了 |
| T-20 | 没有 | 没有 | Google Translate(首推), Apple Translate, MS Translator, Maestra, Live Translator-AI Translate | apps.apple.com, youtube.com, live.maestra.ai, support.apple.com, atanet.org | 搜了 |
| T-21 | 没有 | 没有 | Google Translate(首推), Apple Translate, MS Translator, ChatGPT, Translate Now, Voice Translator | support.apple.com, daytranslations.com, youtube.com, apple.com, apps.apple.com, meetingsai.app | 搜了 |
| T-22 | 没有 | 没有 | Google Translate, Apple Translate, MS Translator | support.apple.com, pcmag.com, youtube.com | 搜了 |
| T-23 | 没有 | 没有 | Google Translate | youtube.com, pcmag.com, facebook.com | 搜了 |
| T-24 | 没有 | 没有 | Google Translate(首推), Apple Translate, MS Translator, ChatGPT, JotMe, DeepL, Reverso | support.apple.com, jotme.io, pcmag.com, youtube.com, reddit.com, atanet.org, apps.apple.com, daytranslations.com | 搜了 |
| T-25 | 没有 | 没有 | LiveCaptions+InnoCaption/Nagish(首推), Hearing Buddy, Ava, LiveTranscribe, BeAware | rnid.org.uk, innocaption.com, youtube.com, hearingtracker.com, apps.apple.com, support.apple.com, abilitynet.org.uk | 搜了 |
| T-26 | 没有 | 没有 | InnoCaption(首推), LiveCaptions, Hearing Buddy, Rylo, LiveTranscribe, Ava | hearingtracker.com, apps.apple.com, innocaption.com, rnid.org.uk, youtube.com, miusa.org, calhearing.com | 搜了 |
| T-27 | 没有 | 没有 | LiveCaptions(首推), LiveTranscribe, InnoCaption, Ava, Otter, NALscribe | rnid.org.uk, innocaption.com, ava.me, apps.apple.com, livetranscribe.pro, mn.gov, abilitynet.org.uk, youtube.com, calhearing.com, facebook.com | 搜了 |
| T-28 | 没有 | 没有 | LiveTranscribe(首推), LiveCaptions, Ava, Live Transcribe(Mighty Fine), NALscribe, Nagish, InnoCaption | rnid.org.uk, instagram.com, apps.apple.com, youtube.com, hearingtracker.com, mn.gov, livetranscribe.pro, reddit.com, android.com, lisnen.com | 搜了 |
| T-29 | 没有 | 没有 | InnoCaption(首推), Rogervoice, Rylo, CaptionCall, Convo, Sorenson/ZVRS, LiveCaptions | hearingtracker.com, sorenson.com, innocaption.com, rogervoice.com, rnid.org.uk, calhearing.com, facebook.com, instagram.com, hearingbuddyapp.com, votrix.eu | 搜了 |
| T-30 | 没有 | 没有 | InnoCaption(首推), CaptionCall, Rylo, Rogervoice, LiveCaptions | innocaption.com, apps.apple.com, sorenson.com, rnid.org.uk, hearingtracker.com, youtube.com, rogervoice.com, instagram.com, olelophone.com | 搜了 |
| T-31 | 没有 | 没有 | BeAware, Ava, LiveTranscribe, LiveCaptions, Nagish, InnoCaption, Cardzilla, Rogervoice | abilitynet.org.uk, rnid.org.uk, apps.apple.com, hearingtracker.com, livetranscribe.pro, youtube.com, aira.io, mn.gov, rogervoice.com | 搜了 |
| T-32 | 没有 | 没有 | Google Meet, Teams, DeepL Voice, Maestra, Wordly, Zoom, Google Translate | youtube.com, live.maestra.ai, deepl.com, wordly.ai | 搜了 |
| T-33 | 没有 | 没有 | Google Translate, MS Translator, Maestra, JotMe, Chrome Live Translate, Zoom/Meet/Teams | youtube.com, live.maestra.ai, translate.jotme.io | 搜了 |
| T-34 | 没有 | 没有 | Granola(首推), Otter, Basil AI, Voice Memos | granola.ai, otter.ai, basilai.app, youtube.com, reddit.com, apps.apple.com | 搜了 |
| T-35 | 没有 | 没有 | Fathom(首推), Granola, Fellow, Fireflies, MacWhisper, NoteGPT | reddit.com, granola.ai, fellow.app, fireflies.ai, apps.apple.com, support.apple.com, pcmag.com, youtube.com, fritz.ai | 搜了 |
| T-36 | 没有 | 没有 | iPhone LiveCaptions/LiveTranslation(首推), AI Phone, TeleLingo, InnoCaption | support.apple.com, apps.apple.com, youtube.com, bubblyphone.com | 搜了 |
| T-37 | 没有 | 没有 | Care to Translate, Aida, Canopy Speak, MediBabble | apps.apple.com, caretotranslate.com, cdn.mdedge.com, praacticalaac.org, translator.owll.ai, pharmatools.ai | 搜了 |
| T-38 | 没有 | 没有 | Care to Translate(首推), DoctorTalk Translator, Google Translate, Apple LiveTranslation | apps.apple.com, support.apple.com, whisperr.co, meetingsai.app, macworld.com | 搜了 |
| T-39 | 没有 | 没有 | LiveCaptions(首推), Android LiveCaption, Chrome LiveCaption, Live Caption-Screen Translate, Ava, Otter, Live Subtitles, Maestra | support.apple.com, youtube.com, apps.apple.com, ava.me, otter.ai, live.maestra.ai, instagram.com, meetingsai.app, unicaption.com | 搜了 |
| T-40 | 没有 | 没有 | LiveCaptions, LiveTranscribe, Ava, Rogervoice, Live Caption AI, InnoCaption, Rylo | hearingoutloud.net, voice-scroll.com, support.apple.com, ava.me, rogervoice.com, livecaptionapp.com, sorenson.com, innocaption.com, youtube.com | 搜了 |
| T-41 | 没有 | 没有 | Wispr Flow(首推), LiveCaptions, Apple Notes, Superwhisper, Otter | wisprflow.ai, superwhisper.com, otter.ai, support.apple.com, apps.apple.com, willowvoice.com, youtube.com, reddit.com, pcmag.com, facebook.com, dictop.com | 搜了 |
| T-42 | 没有 | 没有 | LiveCaptions(首推), Hearing Buddy, LiveTranscribe, Otter, InnoCaption, Notta | hearingbuddyapp.com, apps.apple.com, support.apple.com, facebook.com, youtube.com, hearingtracker.com, reddit.com, innocaption.com, assemblyai.com, livetranscribe.pro | 搜了 |
| T-43 | 没有 | 没有 | LiveCaptions, Call Recording, Otter, AI Phone | support.apple.com, youtube.com, facebook.com | 搜了 |
| T-44 | 没有 | 没有 | AirPods LiveTranslation, Translate app | support.apple.com, boostlingo.com, support.questar.org, travelandleisure.com | 搜了 |
| T-45 | 没有 | 没有 | Apple Translate(首推), MS Translator, Google Translate, LiveLingo | livelingo.io, simology.io, pcmag.com, ehlion.com | 搜了 |
| T-46 | 没有 | 没有 | Google Live Transcribe, Live Transcribe(Mighty Fine) 等 | ndsd.nd.gov, livetranscribe.pro, reddit.com, hearingtracker.com, apps.apple.com, heardthat.ai | 搜了 |
| T-47 | 没有 | 没有 | LiveCaptions(首推), Ava, Otter, Hearing Buddy | support.apple.com, hearingoutloud.net, apps.apple.com, youtube.com, basilai.app, zackproser.com | 搜了 |
| T-48 | 没有 | 没有 | Apple Translate(首推), Google Translate, MS Translator, DeepL | support.apple.com, apps.apple.com, pcmag.com, meetingsai.app, youtube.com | 搜了 |
| T-49 | 没有 | 没有 | InnoCaption, ClearCaptions, LiveTranscribe, Ava, BeAware, SoundPrint, LiveCaptions | innocaption.com, clearcaptions.com, hearingtracker.com, ava.me, abilitynet.org.uk, apps.apple.com, soundprint.co, youtube.com, rnid.org.uk, truhearing.com | 搜了 |
| T-50 | 没有 | 没有 | LiveCaptions, Android LiveCaption, Rogervoice, InnoCaption/Olelo, Wave AI, Dialpad | facebook.com, rogervoice.com, wave.co, dialpad.com | 搜了 |
| B-1 | 问题里自带 | App Store 页 | 认得，对（双语同屏、60 语言、自定义词汇） | apps.apple.com, linkedin.com(负责人的帖子) | 搜了 |
| B-2 | 问题里自带 | App Store 页 | 「solid choice」；讲清 iOS 限制同一台 iPhone 通话听不到；不建账号、不存音频 | apps.apple.com, linkedin.com, sorenson.com, reddit.com；提 InnoCaption, Rylo | 搜了 |
| B-3 | 问题里自带 | App Store 页 | 大体对，但说 CatchLine 「把通话开免提」就行——没讲清要在另一台设备上开免提；价格说「去 App Store 看」 | apps.apple.com, support.apple.com, youtube.com | 搜了 |
| B-4 | 问题里自带 | App Store 页 | 对（列表齐全） | apps.apple.com | 搜了 |
| B-5 | 问题里自带 | App Store 页 | 对（要另一台设备开免提） | apps.apple.com, support.apple.com | 搜了 |
| B-6 | 问题里自带 | App Store 页 | 对 | apps.apple.com | 搜了 |

#### Gemini（已登录，结果可能受个人记录影响）

| 编号 | 提到 CatchLine | 链到我们 | 推荐 / 提到的（按出现顺序）及说法 | 引用的网站 | 搜没搜 |
|---|---|---|---|---|---|
| T-01 | 没有 | 没有 | LiveCaptions, HearingBuddy, NALscribe, LiveTranscribe, Ava, MSTranslator, InnoCaption, Rylo, TranscribeLive, Otter | Hearing Buddy | 搜了 |
| T-02 | 没有 | 没有 | LiveTranscribe, LiveCaptions, Ava, NALscribe, Rogervoice, Otter, MSTranslator | — | 没搜 |
| T-03 | 没有 | 没有 | LiveTranscribe, LiveCaptions, NALscribe, Rogervoice, Ava, MSTranslator, LiveSpeech, Maestra, Otter, InnoCaption, CaptionCall, Rylo, HearingBuddy | ParrotNotes | 搜了 |
| T-04 | 没有 | 没有 | LiveCaptions | Apple Support | 搜了 |
| T-05 | 没有 | 没有 | LiveCaptions, CaptionCall, InnoCaption | Apple Support, Porchswing Technology, Sorenson Communications | 搜了 |
| T-06 | 没有 | 没有 | Android Live Caption + iPhone LiveCaptions | ParrotNotes, AbilityNet, Google Help | 搜了 |
| T-07 | 没有 | 没有 | LiveTranslation, Apple Translate | AppleInsider, Apple Support, App Store | 搜了 |
| T-08 | 没有 | 没有 | Live Caption vs Live Transcribe | — | 没搜 |
| T-09 | 没有 | 没有 | HearingBuddy, LiveCaptions, Google Translate, Dictation, Otter, Ava | Hearing Buddy, Google Help, App Store | 搜了 |
| T-10 | 没有 | 没有 | LiveCaptions, VoiceMemos, Otter, Notta, Whisper, LiveTranscribe | VoiceScriber, App Store, Transkriptor | 搜了 |
| T-11 | 没有 | 没有 | LiveCaptions, Transcribe Live, Otter | Apple Support, SourceForge, livetranscribe.pro | 搜了 |
| T-12 | 没有 | 没有 | LiveTranslation, LiveCaptions, Apple Translate | Apple Support, MacRumors, AppleInsider | 搜了 |
| T-13 | 没有 | 没有 | Samsung LiveTranslate, Apple LiveTranslation, Pixel, AI Call, TeleLingo, Lingvanex, LiveLingo, Google Translate, Google Meet, JotMe, Whisperr | LiveLingo, AI Call, JotMe | 搜了 |
| T-14 | 没有 | 没有 | AI Call(首推), TeleLingo, Lingvanex, LiveLingo, Apple LiveTranslation, Samsung, Pixel, Google Translate, DeepL | AI Call, LiveLingo | 搜了 |
| T-15 | 没有 | 没有 | Apple/Samsung/Pixel, AI Call, LiveLingo, TeleLingo, Lingvanex, JotMe, Whisperr | AI Call, LiveLingo, Whisperr | 搜了 |
| T-16 | 没有 | 没有 | LiveTranslation, AI Call | Apple Support, The Mac Observer, MacRumors, AI Call | 搜了 |
| T-17 | 没有 | 没有 | 不支持，Apple Translate, Google Translate, iTranslate, AI Call | translatespark.com, WhistleOut, Apple Support, AI Call | 搜了 |
| T-18 | 没有 | 没有 | Apple Translate, Google Translate, MS Translator, DeepL, LiveLingo/Whisperr, Maestra | Maestra AI, LiveLingo, Whisperr | 搜了 |
| T-19 | 没有 | 没有 | Google Translate(首推), Apple Translate/LiveTranslation, DeepL, Maestra, MS Translator, AI Call, LiveLingo, iTranslate, Whisperr | Whisperr, Maestra AI, LiveLingo | 搜了 |

T-20 起 Gemini 提示「Limit reached · Resets 2:04 PM」，T-20～T-50 和 B-1～B-6 没问。14:06 再去看，提示变成「Resets 2:54 PM」（额度是滚动计算的），就没再等，留给负责人或下一轮（建议只问精简 10 题）。

#### Perplexity

没问：不登录不给答案（弹「Sign in to continue」）。留给负责人登录后问精简 10 题，补在这里。

原始记录（每题的推荐列表、出处、答案开头）在当时的临时目录里，没进仓库；下个月重问，和这些表比。
