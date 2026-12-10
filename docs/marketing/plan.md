# CatchLine 推广执行方案

> 要负责人亲自做的事（登录账号、拍板、找人、上真机）集中在 [owner-todo.md](owner-todo.md)。

2026-12-05 定。依据是同日的调研 [research-2026-12-05.md](research-2026-12-05.md)：整套照搬 CouchShip（PocketPane 仓库）已经跑通的官网和 GEO 做法，改成 CatchLine 的内容。

每一步都标了谁做：**【你】** 是负责人自己动手（付款、实名认证、登录第三方后台、用本人账号发帖）；**【Claude】** 是在这个仓库里由 Claude Code 做。每步都写了「做完的标准」，做到才算完成，完成后在这份文档里打勾。

---

## 已定的事

| 事项 | 定了什么 |
|---|---|
| 官网域名 | **catchlineapp.com**（2026-12-05 定），负责人在 Cloudflare 买的。下文的「新域名」都指它。正式地址用不带 www 的 `https://catchlineapp.com`，www 自动跳过去 |
| 老地址 | catchline.deskfox.cn 保留不动：2.0.2 及以前的 App、中文商店页、备案里都写着它。隐私政策、合理使用、帮助三页新老地址都有（2026-12-09 定）：2.0.3 起，中文页面和中国区用户继续用老地址，其他地区用 catchlineapp.com |
| 域名解析 | **Cloudflare**（2026-12-05 定）：在 Cloudflare 注册的域名只能用它的解析。免费，全球都有节点，根域名也能直接指到 CloudFront。所有记录都设成「仅 DNS」（不走 Cloudflare 代理）。下面「域名解析怎么选」一节是当时的讨论，已作废 |
| 评分和评价 | 要做起来（2026-12-05 定）：App 内邀请评分、亲友真实评价、邀请用户评价。不拿任何东西换评价，规矩见第 4 步后面的「评分和评价的规矩」 |
| 托管 | 照 CatchLine 现有的方式：私有 S3 桶 + CloudFront + ACM 证书，写进 `infra/` 的 CDK，新开一个 WebsiteStack |
| 网站语言 | 英文放根目录。主要页面另做简体中文版，放 `/zh/`。文章写英文和中文，中文放 `/zh/`（负责人 2026-12-09 定，原来只写英文；规矩见 website-seo.md 第 5.8 节）。其余语言等有数据再说 |
| 获客方式 | 以 GEO（让 AI 搜索推荐我们）为主，SEO 打底，每个工作日自动上线 1 篇文章 |
| 站外推广 | 用本人账号发帖，由 Claude 起草、人来发，不做全自动群发 |
| 国内渠道 | 要做（2026-12-05 定）：**微信公众号最重要**，要写公众号文章；还有小红书、知乎。做法见 `docs/marketing/china-channels.md`（在写） |
| 标语 | **Catch every line.**（2026-12-05 定）。标题位置里出现标语时用它；「Catch every word」只在正文句子里用。中文「每一句，都跟得上。」不变。**需求词在前，标语次要**（负责人 2026-12-07）：首页、功能页的 `<title>`、description、H1 以需求词开头（实时翻译、实时字幕 / live translation、live captions / traductor en vivo、subtítulos en vivo），品牌名放 title 末尾，标语放 H1 上面一行（website-seo.md「定位」） |
| 设备 | 官网只写 iPhone：「Requires iOS 18 or later / 需要 iOS 18 或更高版本」（2026-12-05 定）。不写 Mac、Apple Vision Pro、visionOS：匿名登录依赖 App Attest，在 Mac 上跑的 iPhone App 可能用不了，还没验证；Vision Pro 不做 |
| 收入来源 | 2026-12-01 的收入是美国 1 个年付会员加中国 1 个月付会员，中美两边都要做 |
| 中国区定价 | 现价月付 ¥68、年付 ¥398，和美国区按汇率持平。**先不动**（2026-12-05 定），国内推广跑两三周后看国区试用转付费再定；要降就降到 ¥48 / ¥298（约美国价七折）。详见 `china-channels.md` 第 0 节，复盘在 `owner-todo.md` |

## 定位（负责人 2026-12-05）

- 负责人自己的体验：功能简单、界面简单、识别准确、翻译特别快。
- 最主要的用法：英文开会（尤其是远程会议）、面试、和外国人沟通时，把手机放在旁边，看中英文实时字幕，沟通里「听」这一半就没有障碍了。
- CatchLine 只专门解决「听懂」这一件事，不帮你说、不替你回答。
- **2.0.1 起加「面对面」模式**（负责人 2026-12-07 定为主卖点之一，keywords.md K3）：和面前的人各说各的语言，按住说话、松手后 iPhone 用对方的语言外放读出来（系统语音），对方什么都不用碰，回答显示成字幕；可重播、可全屏大字。「字幕」模式照旧不出声。对外仍然不说它会提示答案；「不帮你说」只对字幕模式、电话和面试成立。官网的面对面内容在分支 `promo/f2f-launch`，2.0.1 获批当天合并。
- 宣传和首页都要突出这一点。对外不提会议里别人看不看得到、要不要拉机器人进会议这类话（负责人 2026-12-05 定）。面试只说「每个问题都跟得上」，并写明它只出字幕，不提示答案。

## 先记住的规矩

这几条从 CouchShip 搬过来，写网页、写文章、写站外帖子都要遵守。

1. **一个问题只写一页**，开头 2～3 句直接给出完整答案。
2. **只写真的**：不编数字、评价、用户故事；没实测的不说成能做到；对比别家要公道，对方的长处照写。
3. **已上线的页不改**，要补内容就写新的。页面上不写「coming soon」「还没」；真做不到的写「做不到」，并给出办法。
4. **一句话定义**每页原样出现一次（见 1.3）。站外每次出现名字，都和产品类别写在一起，比如「CatchLine live captions」：已经有好几家公司叫 Catchline，这样 AI 才不会混淆。
5. **CatchLine 特有的红线**：
   - 不说能给同一台 iPhone 上的通话加字幕，iOS 不允许；
   - 不说是医疗或法律级的准确度；
   - 不冒充 Apple 或 Soniox；
   - 写给听障人群的内容格外谨慎，不夸大、不煽情。

---

## 域名买下来之前先做的事

下面这些不依赖域名，2026-12-05 已经开做。实际做法：不是各开一个会话，而是由主会话派后台助手去做，每件开一个 PR（不合并，由负责人看）。助手不改这份文档，进度由主会话更新。

| 谁 | 做什么 | 对应步骤 | PR |
|---|---|---|---|
| 【Claude】后台助手 site-core | 搬建站工具，写主要页面（中英文），只在本地生成和预览；一句话定义和首页文案发给你确认 | 1.1、1.3、2.3（2.2 等你确认） | #6 `promo/site-core` |
| 【Claude】后台助手 content-research | 搬写文章的 skill，建问题库，整理竞品资料 | 1.2、2.1 | #7 `promo/content-research` |
| 【Claude】后台助手 offsite-rules | 核对站外版块规则 | 4.3 | #5 `promo/offsite-rules` |
| 【Claude】后台助手 rating-prompt | App 内邀请评分，跟下一个版本发 | 4.6（等你真机测试） | #4 `promo/rating-prompt` |
| 【Claude】后台助手 integration | 把 #6、#7 合到一起，对齐两边的约定（网站地图总表的行、主要页面路径、文件头字段、一句话定义、公司名），端到端跑通「写文章 → 检查 → 排期 → 生成网站」 | — | #9 `promo/integration`（含 #6、#7） |
| 【Claude】后台助手（进行中） | AI 推荐基线测试，写 `docs/marketing/geo-tracking.md`；写库存文章（`website/content/backlog/en/`） | 5.1、3.1 | 做完各开 PR |
| 【你】 | 用本人 Reddit 账号开始参与讨论（先不提产品）；建 Facebook 主页；请真用过的朋友评价（照「评分和评价的规矩」） | 4.1、4.2 | — |

要等前面做完才能开始的：
- 首批文章（2.4）和排期（3.3）：等 #6、#7（或 `promo/integration`）合进 main；
- 网站上线和每日发文程序（0.4、2.5～2.8、3.2）：等域名买好、解析选定。

## 域名解析怎么选

两种都能让 `catchlineapp.com` 和 `www.catchlineapp.com` 都打开。

先说清难点在哪：官网放在 CloudFront 上，CloudFront 只给一个名字，不给固定 IP，所以要用 CNAME 记录指过去。www 加 CNAME 没问题，catchline.deskfox.cn 就是这么配的。但按 DNS 标准，不带 www 的根域名上不能放 CNAME。deskfox.cn 主站没这个问题，是因为它是一台有固定 IP 的服务器，根域名直接用 A 记录。

- **阿里云解析（免费）**：
  - 阿里云允许根域名放 CNAME（[官方冲突规则](https://help.aliyun.com/zh/dns/dns-record-conflict-rules)），所以也能做到。代价是它自己文档写的：根域名上的邮箱记录（MX）可能收信不稳，TXT 验证可能失败。
  - 阿里云的「URL 转发」用不了：要求域名备案，而且转发前的地址不支持 https（[说明](https://help.aliyun.com/zh/dns/troubleshoot-url-forwarding-issues)）。
  - 记录要负责人登录阿里云手动加，第一次 4 条左右。
- **Route 53（约 $0.5/月）**：根域名用 alias 记录直接指向 CloudFront，没有上面的限制。记录写在 `infra/` 的代码里，由 Claude 配。

建议 Route 53：以后用 @catchlineapp.com 的邮箱不会出问题，解析也不用负责人动手。

## 第 0 步：域名和托管

下面按 Route 53 写。若选阿里云：0.2、0.3 改成由 Claude 给出记录值，负责人在阿里云加 www、根域名和证书验证三类 CNAME。

- [x] **0.1【你】** 买域名：2026-12-05 在 Cloudflare 买了 `catchlineapp.com`（Cloudflare 账号 Lizhe666）。
- [x] **0.2** 解析放 Cloudflare（在 Cloudflare 注册的域名只能用它的解析），不建 Route 53。
- [x] **0.3【Claude】** 2026-12-05 在 Cloudflare 加了 4 条记录，全部「仅 DNS」：证书验证 CNAME 两条（根域名、www，**不能删，证书续期要用**）；`@` 和 `www` 各一条 CNAME 指向 `d3iu254m76f20p.cloudfront.net`。
- [x] **0.4【Claude】**（2026-12-05 部署，PR #12；只部署 `CatchlineWebsiteCert`、`CatchlineWebsite` 两个栈，永远不要从这些分支部署 `CatchlineApp`） 在 `infra/` 加 WebsiteStack，包括：
  - 私有桶，只许 CloudFront 读；
  - ACM 证书，在 Route 53 自动验证；
  - CloudFront 分配：根域名为正式地址，www 永久跳转到根域名；
  - 两个 CloudFront 函数，从 CouchShip 的 `assets/mockups/website/tools/cloudfront/` 改过来：干净网址、.html 跳转、末尾斜杠处理；给 .md 加 canonical 头；
  - 访问日志写进私有桶，保存 13 个月。

  部署前先 `cdk diff` 给你看，再部署。

  **做完的标准**：`https://新域名/` 能打开一张占位页；`http://` 和 `www` 都跳到 `https://新域名/`。

## 第 1 步：把工具搬过来

全部由 **【Claude】** 做。来源路径都相对于 `/Volumes/zheli/code/PocketPane`。

- [x] **1.1 建站脚本**（PR #6）：
  - `assets/mockups/website/tools/build_site.py` → CatchLine 仓库的 `website/tools/build_site.py`；
  - 一起搬过来的还有 `audit_site.py`、`geo_check.py`、`indexnow.py`、`serve_site.py`；
  - 把 SITE、DEFINITION、KEY_FACTS、COMPANY、RELEASE、CORE 等常量换成 CatchLine 的；
  - SoftwareApplication 结构化数据里写上 App Store 链接和价格。

  **做完的标准**：本地能生成整站，`audit_site.py` 不报错。
- [x] **1.2 写文章的 skill**（PR #7）：`.claude/skills/website-article/` 整个搬到 CatchLine 的 `.claude/skills/website-article/`。
  - `find_questions.py`：种子词改成实时字幕、翻译、听障相关。找题来源加上**竞品 App 的 App Store 评论**（Apple 有公开的评论 RSS），去掉 Claude Code 的 GitHub issue。
  - `lint_article.py`：一句话定义、禁用说法换成 CatchLine 的。
  - `publish_from_backlog.py`：基本不用改。
- [x] **1.3 规则文档**（PR #6）：在 `docs/marketing/` 下写：
  - `website-seo.md`：写法规则、网址规则、技术清单；
  - `website-sitemap.md`：全站页面总表；
  - `questions.md`：问题库。

  一句话定义（负责人 2026-12-05 改定，中文：CatchLine 是一款 iPhone App，为你身边的语音实时显示字幕和翻译：会议、面试、开外放的电话、面对面交谈都能用。）：
  > CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.

## 第 2 步：首批页面上线

- [x] **2.1【Claude】问题库**（PR #7）：问法不少于 300 条，出处真实：
  - Google 联想词、「People also ask」；
  - Reddit 上的帖子；
  - 竞品的 App Store 评论；
  - 去 ChatGPT 和 Perplexity 里问，记下它们的追问。

  然后归成问题组，每组对应一页。
- [ ] **2.2【你】** 确认一句话定义和首页文案。只需要看这两样。
- [x] **2.3【Claude】主要页面**（PR #6）：
  - 首页、功能、价格、下载、常见问题、关于，英文加中文；
  - 隐私政策和帮助页链回 catchline.deskfox.cn（2026-12-09 起只有中文页面这样，英文、西语页面链到新官网自己的三页）。
- [ ] **2.4【Claude】首批 15～20 篇内容页**，四类：
  - **用法场景**：电话开外放加字幕、出国看病、开会、听课、听父母用另一种语言打电话等；
  - **教程**：怎么给 iPhone 上的通话加字幕、怎么导出文字记录、怎么用关键词提高准确度；
  - **对比**：和 iOS 自带的实时字幕、iOS 电话里的实时翻译、Google Live Transcribe、Otter、Google 翻译对话模式等比。每家的功能都要先核对官方资料；
  - **排错**：没有字幕、延迟、识别错语言。

  每篇都过 lint；另起一个复核 agent，只给它文件和规矩，结论只有过、改、弃三种。
- [x] **2.5【Claude】上线**（2026-12-05：`website/deploy.sh` 上传主要页面 14 页，逐页 200、404 正常，IndexNow 已推）：部署后逐页确认都能正常打开（返回 200），跑 `geo_check.py`，再推一次 IndexNow。
- [ ] **2.6【你】** 登录 Google Search Console 和 Bing Webmaster Tools，添加新域名。验证用的 TXT 记录由 Claude 加进 Route 53。提交 sitemap。**Bing 最要紧**，因为 ChatGPT 联网搜索用的是 Bing 的索引。
- [ ] **2.7【Claude】** 用 App Store Connect 的接口工具（`~/.appstoreconnect/asc`），把 App 的营销网址（Marketing URL）改成新域名。支持网址不动。
- [ ] **2.8【Claude】** 官网上所有指向 App Store 的链接都带来源标记（`ct=` 参数，比如 `ct=site-home`、`ct=reddit`）。这样 App Store Connect 的分析里能看到每个来源带来了多少下载。

**第 2 步做完的标准**：新域名上有主要页面和 15 篇以上内容页，sitemap 已提交给 Google 和 Bing。

## 第 3 步：每天自动上线一篇

- [ ] **3.1【Claude】库存**：
  - 先写 20 篇放进 `website/content/backlog/`，写法同 2.4；
  - 用台账 `website/content/backlog/ledger.md` 记每篇的状态，防止重复。
- [x] **3.2【Claude】自动上线程序**（2026-12-05 部署为 Lambda `catchline-website-daily-publish`，工作日 14:30 UTC；练习模式跑通）：照 CouchShip 的 `couchship-daily-publish` 重写一份 Lambda，写进 WebsiteStack。
  - 每个工作日 14:30 UTC（美东上午）运行一次；
  - 按当天日期生成网站，只上传变了的文件，刷新 CDN，推 IndexNow，确认新页能正常打开（返回 200）；
  - 每次运行的记录写进 S3 的 `state/runs.jsonl`。

  CouchShip 那份代码不在 git 里，这里要从头写，代码要进仓库。
- [ ] **3.3【Claude】排期**：用 `publish_from_backlog.py` 一次核对约 20 篇，排 4 周，每个工作日 1 篇。
- [ ] **3.4 例行**：库存剩不到一周时，【Claude】写下一批、核对、排期。【你】什么都不用做，除非想看稿。

**节奏**：先每个工作日 1 篇。新站一次铺太多，容易被搜索引擎当成批量内容。跑满 3 周后看收录情况，再决定要不要加到每天 2 篇。

## 第 4 步：站外推广

- [ ] **4.1【你】现在就开始养 Reddit 账号**：用本人的老账号最好。先在相关版块正常参与讨论、回答问题，不提产品。很多版块要攒够信誉（karma）才能发作品帖。
- [ ] **4.2【你】** 建社交账号：YouTube、Facebook 主页、Instagram、TikTok、X（2026-12-09 照 CouchShip 扩充，见 [social-accounts.md](social-accounts.md)；首发稿在 [social/](social/README.md)）。
- [x] **4.3【Claude】核对版块规则**（PR #5）：逐个核对下面这些版块的自我推广规则和活跃度，写进 `docs/marketing/offsite.md`。
  - 听障：r/deaf、r/HardOfHearing、Facebook 听障群组；
  - 语言和出国：r/languagelearning、r/expats、r/digitalnomad；
  - App 推荐：r/iphone、r/apple、r/iosapps、r/AppHookup。
- [ ] **4.4 每篇文章上线后**：
  - 【Claude】为每个合适的平台起草一段短版，放 `website/offsite/<日期>-<文章名>.md`，写清楚建议发到哪、什么时候发；
  - 【你】挑着用本人账号发。

  Facebook 主页以后可以接自动发布，Reddit 和群组一律人发。
- [ ] **4.5 一次性的上架**：
  - 【Claude】准备材料，【你】提交：AlternativeTo、Uneed 这类替代品和 App 目录；
  - Product Hunt 选周二到周四发，太平洋时间 00:01 上线。
- [x] **4.6【Claude】App 内邀请评分**（负责人 2026-12-05 同意；PR #4，等负责人真机测试）：App Store 美国区现在只有 1 个评分，而评分会影响 App Store 排名，也影响 AI 推不推荐。
  - 系统自带的评分框：同时满足三个条件时请求——用户点「停止」结束一次会话；这次字幕正常出了至少 2 分钟；累计已有至少 3 次这样的会话。每个版本最多请求一次。采集中、付费墙、报错、额度用完时不请求。弹不弹最终由系统决定，每人每 365 天最多 3 次。
  - 设置页加一行「给 CatchLine 评分」，点了打开 App Store 的写评价页。
  - 跟下一个版本一起发。

### 评分和评价的规矩

依据：
- Apple 的 [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)：第 3 节开头、3.2.2(x)、5.6.1、5.6.3；
- Apple 的 [Ratings and reviews](https://developer.apple.com/app-store/ratings-and-reviews/) 页；
- 美国 FTC 2024 年的[评价规定](https://www.ftc.gov/news-events/news/press-releases/2024/08/federal-trade-commission-announces-final-rule-banning-fake-reviews-testimonials)和[给商家的指引](https://www.ftc.gov/business-guidance/resources/soliciting-paying-online-reviews-guide-marketers)。

**不能做**。Apple 写明：用付费、有奖励、筛选过或虚假的反馈操纵评价，可能被开除出开发者计划。具体是：
- 拿任何东西换评分或评价，不论要好评还是差评：送会员、送时长、送礼品卡、抽奖都不行；
- 先问「喜欢吗」，只把说喜欢的人送去评分；
- 自己做评分弹窗，必须用系统的；
- 让没真用过的人写评价，或者替人写好评价让他贴；
- 未经评价人同意，把 App Store 上的评价用在官网或广告里。

**可以做**：
- 系统评分框和设置页的「给 CatchLine 评分」（4.6）；
- 在官网、社交账号、邮件里请大家评价，不附带任何奖励；
- 在 App Store Connect 里认真回复评价；
- 亲友评价，要守几条：
  - 请真用过的朋友照实写，好坏都行；
  - 最好在评价里说一句认识开发者，FTC 的指引要求亲友说明这层关系；
  - 别集中在同一天发，也别给他们写好文字；
  - 不送东西，试用就用免费额度或 7 天试用；
- 想送东西，可以送给提反馈、参加访谈、推荐朋友的用户（比如用 Offer Code 送一个月），但不能和写评价挂钩，请求里也不提评价。

**注意**：App Store 的评分按国家和地区分开算。中国区朋友的评分只显示在中国区；美国区页面上的评分要美国区的用户来评。

## 第 5 步：看效果

- [ ] **5.1【Claude】基线测试**：上线前先测一轮，固定 50 题加 6 个品牌问法，记进 `docs/marketing/geo-tracking.md`。
  - 每题记：有没有提到 CatchLine、有没有链到官网、排第几、提到了哪些对手、引用了哪些网站；
  - 平台：ChatGPT、Perplexity、Gemini、Copilot、Google AI 模式。碰到人机验证的，交给【你】手动问。
- [ ] **5.2 每月一轮**：【Claude】重测并写结论；同时用 CloudFront 日志统计 AI 爬虫来访，以及从 AI 网站点进来的访问。
- [ ] **5.3 每月对账**：用 App Store Connect 的分析和销售数据，看来源标记带来的下载和收入。和 12-01 前后的收入比，判断推广值不值得加码。

---

## 下一步

- 【你】买好 catchlineapp.com、完成实名认证，选定解析放哪（Route 53 或阿里云），告诉 Claude，从 0.2 接着做。
- 不依赖域名的几件先做，见「域名买下来之前先做的事」。

## 以后要做的平台

只记录，不展开。

- Apple Vision Pro：不做（2026-12-05 定）。
- Mac 版：以后做，调研见 `docs/platforms-plan.md`（PR #8）；
- 安卓版；
- Windows 应用商店。
- **网页版服务**（负责人 2026-12-05 提出，先想清楚再定）：
  - **为什么值得做**：
    - 一个网页就覆盖 Windows、Mac、安卓，可能不用先做那几个原生 App；
    - 电脑上的 Chrome、Edge 分享标签页时能带上声音（要实测），远程会议戴着耳机也能出字幕；
    - 访客在首页试用完可以直接接着用，从看到到用上路径最短。
  - **已有的基础**：
    - catchline.deskfox.cn/app 有个网页版，但要管理员开账号，没有额度和付费，见 `docs/platforms-plan.md`；
    - 首页试用的发密钥和防刷做法（PR try-demo）可以沿用。
  - **要想清楚的**：
    1. **账号**：iPhone 版不用登录。网页版要不要账号？在 iPhone 上付过费的人能不能在网页上用？打通两边要有账号，比如「通过 Apple 登录」。
    2. **收费**：网页上用什么收款。公司在中国大陆，常用的 Stripe 很可能开不了户（要核实），可能要用 Paddle 这类代收方。价格要不要和 App Store 一样。Apple 规定 App 里不能引导用户去网页付款。
    3. **额度和防刷**：沿用按秒计时、短时密钥。
    4. **合规**：中国大陆用户的跨境处理同意、隐私政策；网页服务对大陆用户要不要另外备案（要核实）。
    5. **先后**：网页版和 Mac、安卓、Windows 原生版谁先做。
