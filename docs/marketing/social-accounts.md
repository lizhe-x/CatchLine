# 社交账号：注册哪些、叫什么、填什么、注册完干什么

2026-12-09 写。照 CouchShip 的 `docs/ops/promotion.md` 第 3.1 节和 `docs/website-content/offsite/` 学来，按 CatchLine（普通人用的 iPhone App，中美两个市场）改过。
这里只写账号名和主页链接；**注册邮箱、手机号、密码不进仓库**，放你的密码管理器。

## 1. 和 CouchShip 比，我们差什么

| CouchShip 有的 | 我们（2026-12-09） | 怎么补 |
|---|---|---|
| X、YouTube、TikTok、Facebook、Reddit、Discord 都有账号，有一张登记表 | 一个都没有 | 第 2 节注册，第 5 节登记 |
| 每个平台一份定稿（标题、介绍、标签、置顶评论、评论区备好的回答） | 只有规则（offsite.md），没有稿子 | [social/](social/README.md) 已写好 |
| YouTube 当搜索渠道做：关键词标题、章节、自己传的字幕、缩略图 | 宣传片只在首页放着 | [social/youtube.md](social/youtube.md)，字幕和缩略图已做好 |
| 有一份「照着发」的交代：哪个号、哪个文件、什么顺序 | 没有 | [social/README.md](social/README.md) |
| 官网的公司信息会带上官方账号（帮搜索引擎和 AI 认出是同一家） | 只有 App Store 开发者页 | `build_site.py` 的 `SOCIALS` 已留好位置，填了就出现在页脚和结构化数据里 |

不照搬的：
- **Discord、Hacker News、GitHub、开发者周报**：读者是程序员，不是我们的用户；
- **LinkedIn 公司页**：没人天天管就是空页，以后做企业用户再开；
- **Threads**：有了 Instagram 随时能开，不用单独注册。

## 2. 注册哪些，按这个顺序

**账号名统一用 `catchlineapp`**，显示名 **CatchLine**，和域名一样。2026-12-09 查的：`catchline` 在 YouTube、X 已经有人用；`catchlineapp` 在 YouTube、X、TikTok、Instagram 查不到这个主页，Facebook 显示打不开。查不到不等于一定能注册，以注册页为准；被占就换 `getcatchline`。

| 顺序 | 平台 | 为什么 | 注册后马上做 |
|---|---|---|---|
| 1 | **YouTube 品牌频道** | 最值得：Google 搜索直接出视频，AI 回答也会读标题、介绍和字幕 | 发宣传片，稿子 [social/youtube.md](social/youtube.md) |
| 2 | **Facebook 主页** | 在美国的移民、外派家庭常用；群组以后要用 | 发第一条，稿子 [social/first-posts.md](social/first-posts.md) |
| 3 | **Instagram** | 旅行、留学、面对面翻译适合短视频 | 先占名、填资料；等竖版视频 |
| 4 | **TikTok** | 同上 | 同上 |
| 5 | **X** | 官方号要有，搜品牌名时能对上；新号没人看，别指望带量 | 发第一条并置顶 |
| 6 | **Product Hunt** | CouchShip 的登记表里已有 `@zheli`，是你的就直接用，不用再注册 | 先不发，见 [social/directories.md](social/directories.md) |
| 7 | **AlternativeTo** | AI 找「某某的替代品」时常看；免费队列长，越早越好 | 提交，稿子同上 |
| 8 | **Reddit** | 用你本人的老号，**不注册官方号** | 先回答问题攒信誉，不提产品（[offsite.md](offsite.md) 第 0 节） |

国内另算（要国内手机号，企业认证要营业执照，主体用棱界）：

| 顺序 | 平台 | 为什么 |
|---|---|---|
| 1 | **微信公众号** | 已有 DeskFox 号，不用注册，第一篇早就备好了 |
| 2 | **小红书企业专业号** | 留学、出国、英语会议的人都在这里搜 |
| 3 | **知乎** | 用你本人的号；回答会被中文 AI 引用 |
| 4 | **B 站、微信视频号** | 放中文版宣传片。等前三个发起来再开 |

## 3. 注册时填什么（直接复制）

图在 [social/img/](social/img/)。

| 用在哪 | 文件 |
|---|---|
| 所有平台头像 | `avatar-1024.png` |
| YouTube 横幅 | `youtube-banner-2560x1440.png` |
| X 横幅 | `x-header-1500x500.png` |
| Facebook 封面 | `facebook-cover-1640x624.png`（2026-12-11 换成宣传片画面版：左边字幕，右边面对面） |

**网址**：都填 `https://catchlineapp.com`。

**短简介（X、Instagram、TikTok，80 字符以内）**

> Live translation & captions on your iPhone. Meetings, calls, face to face.

**中简介（Facebook，255 字符以内）**

> CatchLine is an iPhone app for live translation and captions in 60 languages. Follow meetings, interviews and calls on speaker, or talk face to face, each in your own language. Free for 3 minutes a day, no account needed.

**长简介（YouTube 频道「关于」）**

> CatchLine is an iPhone app for live translation and captions in 60 languages.
>
> Set your iPhone beside you in a meeting, an interview or a call on speaker, and read what people say, translated into your language. Talking with someone in front of you? In Face to Face mode you hold to speak, your iPhone says it in their language, and their reply appears as captions in yours.
>
> Free for 3 minutes a day. No account needed. Requires iOS 18 or later and an internet connection.
>
> https://catchlineapp.com

**中文简介（小红书、B 站、视频号）**

> iPhone 上的实时翻译和字幕。开会、上课、外放的电话，或者面对面各说各的语言。每天免费 3 分钟，不用注册。

**类别**：Facebook 选「App 页面」；Instagram 选专业账号 → 商家 → 应用；YouTube 不用选。

## 4. 怎么注册（分工）

- **你做**：在电脑的 Chrome 里输入邮箱、密码、验证码，过人机验证，同意条款。这几步 Claude 不能代做。
- **Claude 做**：你登录以后，在同一个 Chrome 里填简介、传头像和封面、填网址、准备好帖子，停在「发布」前给你看。
- YouTube、Facebook 用你已有的个人账号就能建频道和主页，不用新注册。YouTube 选「使用自定义名称」建品牌频道，别用个人频道。
- 两步验证由负责人决定开不开（2026-12-10：先不开，见第 5 节）。注册完可以当天发第一条，但别连发好几条带链接的。

## 5. 登记表（注册一个填一个）

| 平台 | 账号 | 主页 | 还没做完的 |
|---|---|---|---|
| YouTube（品牌频道） | `@catchlineapp` | https://www.youtube.com/@catchlineapp | 2026-12-09 建好，头像、横幅、简介、网址已填；带旁白的新宣传片 2026-12-10 公开：英文 https://www.youtube.com/watch?v=3u9z7cJVsbo ，中文 https://www.youtube.com/watch?v=N4CvfO52AwE ，西语 https://www.youtube.com/watch?v=USHSsTDn1uU （AI 使用声明都选「是」，因为人声是合成的；字幕用 social/subs/）。12-09 的旧片 cS9hIB51tIE 已改成不公开列出，有链接的还能看。手机号负责人已验证（2026-12-09），自定义缩略图已换上，介绍里的链接可点。还没做的：播放列表、置顶评论。挂在负责人原有的 Google 账号下，和 CouchShip 频道并列，发之前先在右上角切到 CatchLine |
| Facebook 主页 | `catchlineapp`（显示名 CatchLine） | https://www.facebook.com/catchlineapp | 2026-12-09 建好，资料已填，用户名负责人已保存；第一条帖子 2026-12-10 用新宣传片重发并置顶（Facebook 自动做成 Reel，带 AI 标注）：https://www.facebook.com/reel/1712681010529100 。12-09 的旧帖已移到回收站，30 天后自动删除。同一天另发西语帖（不置顶）：https://www.facebook.com/reel/4493268800889679 。第二、三条隔几天再发，稿子在 social/first-posts.md |
| Instagram | `catchlineapp`（显示名 CatchLine，专业账号） | https://www.instagram.com/catchlineapp/ | 2026-12-10 用负责人的手机号注册，头像、简介、网址已填。第一条当天已发（英文竖版，Reel，带 AI 标签）：https://www.instagram.com/catchlineapp/reel/Dgy0rmhzZW_/ 。还没做的：备用邮箱（只绑了手机号，收不到短信就找不回） |
| TikTok | `catchlineapp`（显示名 CatchLine） | https://www.tiktok.com/@catchlineapp | 2026-12-10 用负责人的手机号注册，头像、名字、简介已填（名字 12-17 之后才能再改）。主页没有网址，所以配文写「Find CatchLine on the App Store」。第一条当天已发（英文竖版，标了 AI 生成和推广自家品牌）：https://www.tiktok.com/@catchlineapp/video/7717891330277428510 |
| X | `catchlineapp`（显示名 CatchLine） | https://x.com/catchlineapp | 2026-12-10 用负责人不再用的旧账号（2010 年注册）改名而来，头像、横幅、简介、网址已换，旧帖和旧转发已删。第一条当天已发并置顶（英文横版，标了 Made with AI），下载链接在第一条回复里：https://x.com/catchlineapp/status/2131236594942365833 。生日已设成仅自己可见 |
| Product Hunt | `@zheli`（待你确认） | https://www.producthunt.com/@zheli | 产品页发布前再建 |
| AlternativeTo | `catchlineapp` | https://alternativeto.net/user/catchlineapp/ | 2026-12-10 注册，邮箱已验证。当天已提交 CatchLine，免费排队等审核，通过前页面不公开 |
| 微信公众号 | 「棱界财经」，等微信认证后改名「CatchLine实时翻译」 | https://mp.weixin.qq.com/s/HieFe2wPwDgsGSsq6V6-kA （第 1 篇） | 2026-12-11 头像、简介已换，旧财经文章已删除或设为仅自己可见，第 1 篇已发表 |
| 小红书 | | | |
| 知乎 | | | |

**两步验证**：负责人 2026-12-10 定，这几个号先不开，免得以后发帖麻烦；密码要各不相同。

**手机号、邮箱、密码不写进仓库**，这里只记用哪种方式注册。负责人的 Chrome 里这几个账号都登录着，Claude 发帖从那里发，每条先经负责人同意。

填好以后 Claude 把网址写进 `website/tools/build_site.py` 的 `SOCIALS`，你点头后上线。**账号发了第一条内容再填**，别让官网链到空主页。

## 6. 注册完以后的节奏

- 每周发 1～2 条就够，不追每天发。内容从已上线的文章里取：一篇文章一条短帖。
- 竖版短视频（9:16）已有英、中、西三版：宣传片会话的 `assets/video/out/3d/final/vertical-{en,zh,es}.mp4`。Instagram、TikTok 的第一条用了英文版。
- 新号只发一条正常内容不用等几天；别在短时间里大量关注、点赞或连发好几条。
- 每条带自己的下载来源标记（见 [social/README.md](social/README.md)），每月在 App Store Connect 看哪个平台真的带来下载；两个月没带来的就停。
