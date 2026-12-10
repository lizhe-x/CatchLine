# 官网网站地图总表（catchlineapp.com）

> 规则见 [website-seo.md](website-seo.md) 第 2 节。**全站每一页在这里占一行。** `build_site.py` 按这张表的顺序排 sitemap.xml、`/sitemap` 页和 llms.txt；标题和说明以各页自己为准（主要页面看 `website/pages/<语言>/<页>.html` 里的 `<title>` 和 description，文章看文件头的 `title`、`description`）。
>
> - **主要页面**（8 页，中英文；`/website-privacy` 是 2026-12-05 为首页试用加的；`/face-to-face-translation` 是 2026-12-08 随 2.0.1 加的核心词主页 K3，分支 `promo/f2f-launch`）：2026-12-05 写好，只在本地生成，还没上线，状态「草」。
> - **栏目首页**（`/guides/` 这类）：这一栏有了第一篇已发布的文章，`build_site.py` 自动生成首页；要自己写首页，就放 `website/content/en/<栏目>/index.md`。下面先占好行，发布文章的工具（`publish_from_backlog.py`）把新文章那一行插在同栏目最后一行后面。
> - **网址**：主要页面写英文版路径，中文版在前面加 `/zh`。中文文章（2026-12-09 起）自己占一行，网址写 `/zh/…`，英文标题空着，一句话说明用中文的 description，状态 `无/草`。核心词主页（`/live-translation-app` 等，可以只有中文）照主要页面占一行，只有中文时状态写 `无/草`。
> - **西语**（2026-12-05 加）：只有 8 页主要页面和 `/sitemap`，在 `/es/`，状态都是「草」（AI 翻译，等西语母语者核对，见 website-seo.md 第 4 节）。表里的状态列仍只记 en / zh。
> - **一句话说明**：英文，20 个词以内，说这页回答什么。
> - **状态**：依次是 en / zh。「无」= 没写，「草」= 草稿，「审」= 负责人看过，「发」= 已上线。
> - **最后更新**：内容真改了的日期。主要页面的 sitemap `lastmod` 用源文件最后一次提交的日期，文章用文件头的 `updated`。

| 网址 | 栏目 | 类型 | 问题组 | 英文标题 | 中文标题 | 一句话说明 | 上级 | 状态 | 最后更新 |
|---|---|---|---|---|---|---|---|---|---|
| `/` | 产品 | core |  | CatchLine: Live Captions and Translation for iPhone | CatchLine：iPhone 实时字幕和翻译 | What CatchLine is: live captions and translation on iPhone for calls on speaker, meetings and conversations. |  | 草/草 | 2026-12-05 |
| `/features` | 产品 | core |  | CatchLine Features: Live Captions, Translation, Export | CatchLine 功能：实时字幕、翻译、导出 | Captions, translation in 60 languages, keywords, locked screen, export, devices and limits. | `/` | 草/草 | 2026-12-05 |
| `/face-to-face-translation` | 产品 | core | G11 | Face to Face Conversation Translator for iPhone | 面对面翻译软件：实时对话翻译 | Face to Face mode: hold to speak, the iPhone says it in their language, their reply appears as captions (K3, app 2.0.1). | `/` | 草/草 | 2026-12-08 |
| `/features/custom-vocabulary` | 产品 | feature | G31 | How to Get Better Captions for Names, Jargon and Accents | 人名、术语、口音怎么让字幕更准 | add words to improve transcription accuracy | `/features` | 草/无 | 2027-01-18 |
| `/pricing` | 产品 | core |  | CatchLine Pricing: Free and Pro Plans | CatchLine 价格：免费版和 Pro | Free 3 minutes a day; Pro 40 hours a month, US prices, trial and cancelling. | `/` | 草/草 | 2026-12-05 |
| `/download` | 产品 | core |  | Download CatchLine for iPhone | 下载 CatchLine（iPhone） | App Store link, device requirements and the four steps to first captions. | `/` | 草/草 | 2026-12-05 |
| `/faq` | 产品 | core |  | CatchLine FAQ: Live Captions and Translation on iPhone | CatchLine 常见问题：iPhone 实时字幕和翻译 | Short answers about calls, languages, accuracy, privacy, pricing and devices. | `/` | 草/草 | 2026-12-05 |
| `/about` | 产品 | core |  | About CatchLine | 关于 CatchLine | Who makes CatchLine, why, contact, and links to privacy, fair use and help. | `/` | 草/草 | 2026-12-05 |
| `/website-privacy` | 产品 | core |  | CatchLine Website Privacy Notice | CatchLine 网站隐私说明 | How the website handles data: voice demo, Cloudflare Turnstile, IP hashes, access logs. | `/` | 草/草 | 2026-12-05 |
| `/sitemap` | 产品 | core |  | Site map | 网站地图 | Every page on the site, by section. Made by build_site.py. | `/` | 草/草 | 2026-12-05 |
| `/use-cases/` | 用法 | use-case |  | Use cases | 用法 | Situations where live captions and translation help. Made by build_site.py. | `/` | 无/无 |  |
| `/use-cases/meeting-live-translation` | 用法 | use-case | G20 | How to Translate English Meetings in Real Time | 怎么实时翻译英文会议 | how to translate meetings in real time | `/use-cases/` | 草/无 | 2026-12-08 |
| `/use-cases/translate-face-to-face-conversation` | 用法 | use-case | G11 | Face to Face Translation App: Translate Someone Talking | 面对面翻译 App：翻译别人说的话 | is there an app that can translate someone talking | `/use-cases/` | 草/无 | 2026-12-11 |
| `/use-cases/hard-of-hearing-conversations` | 用法 | use-case | G17 | Best iPhone Apps for People Who Are Hard of Hearing | 听力不好的人适合用哪些 iPhone App | best iphone apps for hard of hearing | `/use-cases/` | 草/无 | 2026-12-16 |
| `/use-cases/english-job-interview-captions` | 用法 | use-case | G42 | How to Follow Every Question in an English Video Interview | 怎么听懂英文视频面试的每个问题 | live captions for interview | `/use-cases/` | 草/无 | 2026-12-17 |
| `/use-cases/phone-calls-in-english-non-native` | 用法 | use-case | G24 | How to Follow English Phone Calls as a Non-Native Speaker | 母语不是英语，怎么听懂英文电话 | App for non native english speakers to understand phone calls iphone | `/use-cases/` | 草/无 | 2026-12-18 |
| `/use-cases/lecture-captions-translation` | 用法 | use-case | G22 | How to Translate a Lecture in Real Time on iPhone | 怎么在 iPhone 上实时翻译讲座 | how to translate a lecture in real time | `/use-cases/` | 草/无 | 2026-12-28 |
| `/use-cases/understand-spanish-speakers-real-time` | 用法 | use-case | G46 | How to Understand Spanish Speakers in Real Time on iPhone | 怎么在 iPhone 上实时听懂说西班牙语的人 | Translate spoken Spanish to English as people talk: Google Translate and Apple Translate for quick exchanges, CatchLine for longer talks. | `/use-cases/` | 草/无 | 2026-12-29 |
| `/use-cases/spanish-speaking-parents-school-doctor` | 用法 | use-case | G47 | Helping Spanish-Speaking Parents at School and the Doctor | 帮说西班牙语的父母听懂学校和医生 | parent teacher conference spanish translation | `/use-cases/` | 草/无 | 2026-12-31 |
| `/use-cases/doctor-bank-landlord-abroad` | 用法 | use-case | G25 | How to Understand a Doctor, Bank or Landlord Abroad | 在国外看病、去银行、找房东时怎么听懂 | going to the doctor in another country | `/use-cases/` | 草/无 | 2027-01-01 |
| `/use-cases/talk-with-deaf-person` | 用法 | use-case | G37 | Is There an App to Communicate with a Deaf Person? | 有没有和聋人交流的 App | is there an app to communicate with a deaf person | `/use-cases/` | 草/无 | 2027-01-14 |
| `/zh/use-cases/english-meeting-cant-follow` | 用法 | use-case | ZG01 |  | 英文会议听不懂怎么办？会前会中会后照着做 | 会前要议程、列关键词，会中开中文翻译字幕，没听懂用现成的英文句子问回去，会后用文字记录写纪要。Zoom、Teams、腾讯会议的开法都在这里。 | `/zh/use-cases/` | 无/草 | 2026-12-14 |
| `/zh/use-cases/english-interview-cant-understand` | 用法 | use-case | ZG08 |  | 英文面试听不懂怎么办？请对方重复的现成句子 | 没听懂问题，先请面试官换个说法，再复述确认。这里有能直接背的英文句子、一周听力练法、设备测试清单，以及字幕能不能用、该怎么问公司。 | `/zh/use-cases/` | 无/草 | 2026-12-21 |
| `/zh/use-cases/overseas-class-cant-follow` | 用法 | use-case | ZG09 |  | 留学生上课听不懂怎么办？课前课中课后的做法 | 先找学校的学习支持和任课老师，问清能不能录课、有没有录播。课前预习生词，课中抓主线，网课开字幕和中文翻译，课后当天补。附英文邮件模板。 | `/zh/use-cases/` | 无/草 | 2026-12-24 |
| `/guides/` | 教程 | guide |  | Guides | 教程 | Step-by-step how-tos for CatchLine. Made by build_site.py. | `/` | 无/无 |  |
| `/guides/iphone-live-captions` | 教程 | guide | G04 | How to Turn On iPhone Live Captions, and Their Limits | 怎么开 iPhone 实时字幕，有什么限制 | how to turn on iphone live captions | `/guides/` | 草/无 | 2026-12-10 |
| `/guides/translated-captions-zoom-teams-meet` | 教程 | guide | G48 | How to Turn On Translated Captions in Zoom, Teams and Meet | 怎么在 Zoom、Teams、Meet 里打开翻译字幕 | how to enable zoom translated captions | `/guides/` | 草/无 | 2026-12-30 |
| `/zh/guides/tencent-meeting-live-translation` | 教程 | guide | ZG04 |  | 腾讯会议实时翻译功能怎么用？ | 腾讯会议的实时翻译有两种：看译文的会议字幕，和听译音的 AI 同传。两种在电脑、手机上怎么开，免费版能用哪个，按钮找不到怎么办。 | `/zh/guides/` | 无/草 | 2026-12-17 |
| `/zh/guides/zoom-chinese-translated-captions` | 教程 | guide | ZG02 |  | Zoom 怎么把英文实时翻译成中文字幕？ | Zoom 自带翻译字幕，支持简体中文，但要看主持人的套餐。电脑和手机在哪开、按钮叫什么、找不到翻译选项怎么办，都在这一页。 | `/zh/guides/` | 无/草 | 2026-12-22 |
| `/zh/guides/teams-live-captions-chinese` | 教程 | guide | ZG03 |  | Teams 实时字幕怎么变成中文？ | Teams 会议的实时字幕能翻译成中文，在字幕设置的「翻译为」里选。电脑和手机怎么开、要什么许可证、看不到「翻译为」怎么办，一次讲清。 | `/zh/guides/` | 无/草 | 2026-12-23 |
| `/guides/troubleshooting/` | 排错 | guide |  | Troubleshooting | 排错 | Missing, late or wrong-language captions. Made by build_site.py. | `/guides/` | 无/无 |  |
| `/guides/troubleshooting/iphone-live-captions-not-working` | 排错 | troubleshooting | G05 | Live Captions Not Working on iPhone? Causes and Fixes | iPhone 实时字幕不工作怎么办 | live captions not working on iphone | `/guides/troubleshooting/` | 草/无 | 2027-01-21 |
| `/compare/` | 对比 | compare |  | Compare | 对比 | Honest comparisons with other live caption and translation options. Made by build_site.py. | `/` | 无/无 |  |
| `/compare/best-real-time-translation-apps-iphone` | 对比 | compare | G10 | Best Real-Time Translation Apps for iPhone, Compared | iPhone 实时翻译 App 对比 | Apple Translate, Google Translate, Live Translation, Tingdong, Ekto and CatchLine compared on price, languages, calls, offline use and fit. | `/compare/` | 草/无 | 2026-12-09 |
| `/compare/best-speech-to-text-apps-iphone` | 对比 | compare | G16 | Best Live Transcription Apps for iPhone, Compared | iPhone 实时转写 App 对比 | Live Captions, Otter, Hearing Buddy, Earshot, Ava and CatchLine compared for transcribing conversations and meetings on iPhone: prices and limits. | `/compare/` | 草/无 | 2026-12-14 |
| `/compare/catchline-vs-iphone-live-captions` | 对比 | compare | G44 | CatchLine vs iPhone Live Captions: Which Do You Need? | CatchLine 和 iPhone 实时字幕对比 | live captions alternative | `/compare/` | 草/无 | 2026-12-22 |
| `/compare/catchline-vs-iphone-live-translation` | 对比 | compare | G45 | CatchLine vs iPhone Live Translation: Which to Use | CatchLine 和 iPhone 电话实时翻译对比 | Apple's Live Translation translates calls on newer iPhones in about 10 languages. Here's when CatchLine is the better alternative. | `/compare/` | 草/无 | 2026-12-23 |
| `/compare/catchline-vs-google-translate` | 对比 | compare | G12 | Google Translate Conversation Mode vs CatchLine | Google 翻译对话模式和 CatchLine 对比 | google translate conversation mode | `/compare/` | 草/无 | 2027-01-05 |
| `/compare/best-phone-call-translation-apps` | 对比 | compare | G09 | Best Apps to Translate Phone Calls, Compared | 翻译电话用哪个 App：各家对比 | iPhone Live Translation, Galaxy AI, Pixel Voice Translate, call-through translator apps and CatchLine compared for translating phone calls. | `/compare/` | 草/无 | 2027-01-11 |
| `/compare/catchline-vs-otter` | 对比 | compare | G23 | Otter Alternative for Live Captions: Otter vs CatchLine | Otter 的实时字幕替代：Otter 和 CatchLine 对比 | Otter ai alternative live captions free | `/compare/` | 草/无 | 2027-01-13 |
| `/zh/compare/simultaneous-interpretation-apps` | 对比 | compare | ZG10 |  | 同声传译软件哪个好？按四种场景来选 | 自己听懂会议、给全场投字幕、开线上会议、出国，要的同传软件不一样。讯飞、腾讯、有道、ViiTor 等九款对照，事实都来自官方页面。 | `/zh/compare/` | 无/草 | 2026-12-15 |
| `/zh/compare/face-to-face-translation-apps` | 对比 | compare | ZG11 |  | 面对面翻译软件哪个好？问路、看病、没网分开选 | 问路点餐用手机自带的就够，没网先下语言包，聊得久再挑顺手的。百度、有道、腾讯、讯飞、苹果、Google、华为和 CatchLine 对照着看。 | `/zh/compare/` | 无/草 | 2026-12-18 |
| `/learn/` | 问答 | article |  | Learn | 问答 | Answers to common questions about live captions and translation on iPhone. Made by build_site.py. | `/` | 无/无 |  |
| `/learn/which-iphones-have-live-translation` | 问答 | article | G08 | Which iPhones Have Live Translation for Phone Calls? | 哪些 iPhone 有电话实时翻译 | is live translation available on iphone 14 | `/learn/` | 草/无 | 2026-12-07 |
| `/learn/google-live-transcribe-iphone` | 问答 | article | G14 | Is Google Live Transcribe Available for iPhone? | iPhone 上有 Google 实时转写吗 | is google live transcribe available for iphone | `/learn/` | 草/无 | 2026-12-15 |
| `/learn/can-iphone-live-captions-translate` | 问答 | article | G06 | Can iPhone Live Captions Translate? How to Add Translation | iPhone 实时字幕能翻译吗，怎么加上翻译 | how to translate live captions iphone | `/learn/` | 草/无 | 2026-12-21 |
| `/learn/does-catchline-store-audio` | 问答 | article | G43 | Does CatchLine Record or Store My Audio? | CatchLine 会不会录音、存音频 | Does CatchLine store my audio? | `/learn/` | 草/无 | 2026-12-24 |
| `/learn/can-catchline-caption-calls-on-same-iphone` | 问答 | article | G03 | Can CatchLine Caption Calls on the Same iPhone? | CatchLine 能不能给同一台 iPhone 上的电话加字幕 | Can CatchLine caption phone calls on iPhone? | `/learn/` | 草/无 | 2026-12-25 |
| `/learn/airpods-live-translation-vs-caption-app` | 问答 | article | G35 | Can AirPods Translate Spanish to English in Real Time? | AirPods 能实时把西班牙语翻成英语吗 | can airpods translate spanish to english in real time | `/learn/` | 草/无 | 2027-01-04 |
| `/learn/understand-fast-speech-and-accents` | 问答 | article | G49 | How to Understand Native Speakers Who Talk Fast | 母语者说话太快、口音重时怎么跟上 | how to understand native speakers when they talk quickly | `/learn/` | 草/无 | 2027-01-06 |
| `/learn/live-captions-offline` | 问答 | article | G29 | Is There a Translation App That Works Without Internet? | 有没有不用联网的翻译 App | Which iPhone apps translate and caption speech offline: Apple Translate, Apple Live Translation, Earshot, Hearing Buddy. CatchLine needs internet. | `/learn/` | 草/无 | 2027-01-07 |
| `/learn/captioned-phone-calls-hearing-loss` | 问答 | article | G18 | How Do Captioned Phones Work for People with Hearing Loss? | 听障者怎么给电话加字幕：字幕电话怎么用 | how do captioned phones work | `/learn/` | 草/无 | 2027-01-08 |
| `/learn/live-translation-languages` | 问答 | article | G34 | Which Languages Do Caption and Translation Apps Support? | 实时字幕和翻译 App 都支持哪些语言 | Languages in iPhone Live Captions, Live Translation, Apple Translate, Google Translate live translate and CatchLine, side by side, with dates. | `/learn/` | 草/无 | 2027-01-12 |
| `/learn/transcribe-phone-call-iphone` | 问答 | article | G15 | Can iPhone Transcribe a Phone Call? Yes, Two Ways | iPhone 能把电话转成文字吗 | can iphone transcribe phone call | `/learn/` | 草/无 | 2027-01-15 |
| `/learn/translate-whatsapp-facetime-calls` | 问答 | article | G38 | Can WhatsApp or FaceTime Calls Be Translated or Captioned? | WhatsApp、FaceTime 通话能翻译或加字幕吗 | can whatsapp translate phone calls | `/learn/` | 草/无 | 2027-01-19 |
| `/learn/captions-noisy-room-group` | 问答 | article | G33 | Do Caption Apps Work in Noisy Rooms and Groups? | 嘈杂环境和多人说话时字幕 App 好用吗 | speech to text background noise | `/learn/` | 草/无 | 2027-01-20 |
| `/zh/learn/iphone-live-captions-translate-chinese` | 问答 | article | ZG05 |  | iPhone 实时字幕能翻译吗？有没有中文？ | iPhone 实时字幕能识别普通话和粤语，但不会把英语翻成中文。这里讲怎么打开、FaceTime 里怎么用、找不到选项怎么办，以及想看中文翻译有哪些办法。 | `/zh/learn/` | 无/草 | 2026-12-16 |
| `/glossary/` | 名词解释 | glossary |  | Glossary | 名词解释 | Short definitions of the terms used on this site. Made by build_site.py. | `/` | 无/无 |  |

## App 的三页（新老地址都有，都不能改）

| 页 | 新地址 | 老地址（中文页面、中国区用户、2.0.2 及以前的 App 用） |
|---|---|---|
| 隐私政策 | https://catchlineapp.com/privacy | https://catchline.deskfox.cn/privacy.html |
| 合理使用 | https://catchlineapp.com/fair-use | https://catchline.deskfox.cn/fair-use.html |
| 帮助 | https://catchlineapp.com/support | https://catchline.deskfox.cn/support.html |

## 给机器看的文件（`build_site.py` 生成，不在表里列）

`/sitemap.xml`（索引）、`/sitemap-en.xml`、`/sitemap-zh.xml`、`/robots.txt`、`/llms.txt`、`/zh/llms.txt`、`/llms-full.txt`、IndexNow 钥匙文件 `/<钥匙>.txt`、`/404.html`，每页一份 `.md`。
