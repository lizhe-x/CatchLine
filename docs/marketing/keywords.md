# 核心关键词地图

> 2026-12-06 建。负责人指出：用户不知道 CatchLine，要按用户的需求词让他们找到我们，不是优化品牌名。以后选题、首页、功能页、核心词主页、App Store 名字/副标题/关键词都按这张表。每季度用同样的办法重拉一次数据。

## 1. 数据（2026-12-06）

**Bing 站长工具 › Keyword Research**（全球、全部设备，近 3 个月展示次数；长句常显示「数据不足」）：

| 词 | 展示 | 备注 |
|---|---|---|
| live caption | 20.4K | 多半是找 Windows 自带的实时字幕 |
| live captions | 8.8K | 同上；美国 1.7K |
| 实时字幕 | 6.6K | 必应在国内有用户，中文词值得做 |
| translator app | 4.8K | 美国 1.6K |
| voice translator | 3.8K | |
| live transcribe | 2.7K | |
| live translate / live translator / live translation | 2.5K / 2.3K / 1.9K | |
| real time translator | 766 | |
| live translation app | 251 | 排前面的多是小独立站（livelingo、maestra、whisperr、tembrica），有机会 |
| real time translation app、conversation translator、face to face translation、live captions app | 数据不足 | 看排名前十：对比清单文章 + 小站 + 苹果/谷歌/微软 |

**App Store 搜索联想**（按热度排，Apple 公开接口）：

- 美区：live translator、live transcribe、live translator free；live caption、free live caption、live captions free；voice translator free、real-time voice translator；conversation translator；speech to text for deaf。
- 国区：实时翻译、实时翻译软件、实时翻译 同声传译；同声传译、同声翻译、同声传译免费；翻译软件实时对话；字幕翻译；面对面翻译（有同名 App）。
- 墨西哥区：traductor en tiempo real、traductor de voz gratis；subtítulos en vivo；live translate: reuniones。

**CatchLine 现在在 App Store 搜索里的位置**（iTunes 搜索接口，前 200 名）：live captions、live translator、voice translator、conversation translator、meeting translator、实时翻译、同声传译、实时字幕、面对面翻译、traductor en tiempo real、subtítulos en vivo **全都不在前 200**。只有搜 catchline 能找到，排第 3（前面是同名的杠铃 App）。

## 2. 核心词 → 由哪一页接

| # | 用户需求 | 英文 | 中文 | 西语 | 接住的页面 |
|---|---|---|---|---|---|
| K1 | 实时翻译别人说的话 | live translator, live translation app, real-time voice translator | 实时翻译, 实时翻译软件, 同声传译 app | traductor en tiempo real, traductor de voz | 新核心词主页 `/live-translation-app`（三种语言）；首页 title/H1 |
| K2 | 看实时字幕 | live captions app, live caption, live transcribe, speech to text for deaf | 实时字幕, 语音转文字 | subtítulos en vivo | 新核心词主页 `/live-captions-app`；已有 A-005、A-003、A-007 |
| K3 | 面对面对话翻译 | conversation translator, face to face translation | 面对面翻译, 翻译软件实时对话 | traducir conversación | 新核心词主页 `/face-to-face-translation`；已有 A-004 |
| K4 | 听懂英文会议、面试 | meeting translator, live translate meetings | 会议翻译, 英文会议听不懂 | traductor para reuniones | 新核心词主页 `/meeting-translation`；已有 A-008、A-013、A-020 |
| K5 | 听障者的字幕 | live captions for deaf, hard of hearing app | 听障 字幕 | subtítulos para sordos | 已有 A-007、A-026（谨慎：先介绍免费的 IP CTS） |

品牌名不是目标词。「实时翻译」「live translator」这类大词短期难排进前几名：大词靠 App Store 和核心词主页慢慢积累，短期流量靠长尾文章（每篇链向对应的核心词主页）。

## 3. 待负责人定

1. 首页、功能页 title 和大标题改成需求词在前（和「标题一律用标语」的旧规矩冲突）。
2. ~~做中文的核心词主页和文章，改「文章只写英文」的规矩；登记百度~~：**负责人 2026-12-09 定：做**。规矩见 [website-seo.md](website-seo.md) 第 4 节和第 5.8 节。西语的以后再说。
3. 下个版本（2.0.1，构建 6，负责人 2026-12-07 定，带「面对面」模式）改 App Store 名字、副标题、关键词（草案见第 4 节）。名字原来是「CatchLine: Live Call Captions」，对准的是我们最受限的场景（本机通话）。**2026-12-08 负责人确认，已随 2.0.1 改好（定稿见第 4 节）。**

## 4. App Store 文案（2.0.1，**2026-12-08 负责人确认，已在 App Store Connect 改好、随 2.0.1 提交**）

**定稿**（和下面的草案不同的地方：中文名称只能是「CatchLine」，中国区商店名必须和备案名逐字一致，见 `docs/china/上线清单.md`，所以「实时翻译和字幕」挪进副标题；关键词按字节数删到 100 以内）：

| 商店 | 名字 | 副标题 | 关键词 |
|---|---|---|---|
| en-US | `CatchLine: Live Translator` | `Conversation & Live Captions` | `face to face,interpreter,voice,speak,real-time,meeting,subtitles,speech to text,deaf,hearing,ESL`（96 字节，删了 talk） |
| zh-Hans | `CatchLine`（不变） | `实时翻译和字幕 · 面对面翻译 · 同声传译` | `对话翻译,翻译软件,语音翻译,口译,英语听力,语音转文字,听障,会议翻译`（94 字节，删了出国、外语） |

es-MX 和另外 6 种语言这次没上（商店里还没有这些语言；文案还是 1.0.1 的内容，也没母语者核过）。2.0.1 的 What's New 和描述（译文大字在上、加面对面一条）也在 2.0.1 里改了；截图没换。

原草案（2026-12-07）：

2.0.1 加了「面对面」模式（两人各说各的语言、双向字幕、按住说话松手外放读出对方语言、可全屏大字），K3「面对面对话翻译」从文章题目变成产品主卖点，草案相应改过：

| 商店 | 名字（≤30） | 副标题（≤30） | 关键词（≤100 字节，不重复名字和副标题里的词） |
|---|---|---|---|
| en-US | `CatchLine: Live Translator` | `Conversation & Live Captions` | `face to face,interpreter,voice,speak,talk,real-time,meeting,subtitles,speech to text,deaf,hearing,ESL` |
| zh-Hans | `CatchLine - 实时翻译和字幕` | `面对面翻译 · 同声传译 · 会议` | `对话翻译,翻译软件,语音翻译,口译,英语听力,语音转文字,听障,会议翻译,出国,外语` |
| es-MX | `CatchLine: Traductor en vivo` | `Conversación y subtítulos` | `traductor de voz,tiempo real,cara a cara,intérprete,reuniones,hablar,sordos,transcribir` |

- 字数在提交前用 App Store Connect 再核一次（中文按字节算的是关键词栏）。
- 不用「最好」「第一」等绝对词；名字里不堆词（苹果审核 2.3.7）。
- 西语等母语者看过再用；其余 6 种语言（PR #25 的 es-ES、pt-BR、ja、ko、fr-FR、de-DE）照同样思路改，等英文定稿后一起改。

## 5. 随 2.0.1 一起改的商店内容和网站（2026-12-07 记）

- **描述、推广文本、What's New**：开头一句换成需求词（实时翻译、面对面、字幕），写面对面模式；推广文本可以随时改，不用等版本。
- **截图**：第一张换成面对面模式（双向字幕 + 全屏大字），再是会议字幕；7 种语言各一套。
- **年龄分级两个新问题**：建版本后用接口填「否」（见 owner-todo）。
- **网站和文章，等 2.0.1 在 App Store 上线以后再改**（提前改就成了写还没上线的功能）。**2026-12-08 已全部改好**，在分支 `promo/f2f-launch`（草稿 PR「Face to face launch (merge only after 2.0.1 is approved)」），2.0.1 获批当天合并，不提前合：
  - 功能页（中、英、西）「做不到什么」里的「不能同时双向翻译」删掉，加面对面模式；
  - 下面这些文章说过「翻译不读出来 / 只翻一个方向」，已排期还没上线的照新版改，已上线的按规矩另写新页或请负责人点头再改：translate-face-to-face-conversation、best-real-time-translation-apps-iphone、catchline-vs-google-translate、catchline-vs-iphone-live-translation、best-phone-call-translation-apps、understand-spanish-speakers-real-time、spanish-speaking-parents-school-doctor、doctor-bank-landlord-abroad、phone-calls-in-english-non-native、meeting-live-translation、english-job-interview-captions、understand-fast-speech-and-accents（逐篇看，有的只是说电话里对方听不到译文，仍然成立）；
  - 新核心词主页 `/face-to-face-translation` 以面对面模式为主。（已建，中英西三种语言，页脚、首页、功能页、下载页都链过去）
  - 另外：全站「原文在上、译文在下」的说法都改成 2.0.1 的新布局（译文大字在上、原文灰色小字在下）；llms.txt 的关键事实改成「字幕模式不出声，面对面把你的话用对方的语言读出来，从不提示答案」；其余文章（会议、面试、电话等）只改布局说法和不再成立的「不出声」。
