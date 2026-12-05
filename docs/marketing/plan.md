# CatchLine 推广执行方案

2026-12-05 定。依据是同日的调研 [research-2026-12-05.md](research-2026-12-05.md)：整套照搬 CouchShip（PocketPane 仓库）已经跑通的官网和 GEO 做法，改成 CatchLine 的内容。

每一步都标了谁做：**【你】** 是负责人自己动手（付款、实名认证、登录第三方后台、用本人账号发帖）；**【Claude】** 是在这个仓库里由 Claude Code 做。每步都写了「做完的标准」，做到才算完成，完成后在这份文档里打勾。

---

## 已定的事

| 事项 | 定了什么 |
|---|---|
| 官网域名 | 另买 .com，在阿里云买。暂定 **catchlineapp.com**，以实际买到的为准，下文统一写作「新域名」 |
| 老地址 | catchline.deskfox.cn 保留不动：App 里、App Store 里、备案里都写着它。隐私政策、合理使用、帮助页继续放在那里，新官网链过去 |
| 域名解析 | 域名在阿里云买，解析交给 AWS Route 53。根域名要指向 CloudFront，Route 53 可以直接做；CloudFront、证书、网站也都在同一个 AWS 账号 |
| 托管 | 照 CatchLine 现有的方式：私有 S3 桶 + CloudFront + ACM 证书，写进 `infra/` 的 CDK，新开一个 WebsiteStack |
| 网站语言 | 英文放根目录。主要页面另做简体中文版，放 `/zh/`。文章只写英文。其余语言等有数据再说 |
| 获客方式 | 以 GEO（让 AI 搜索推荐我们）为主，SEO 打底，每个工作日自动上线 1 篇文章 |
| 站外推广 | 用本人账号发帖，由 Claude 起草、人来发，不做全自动群发 |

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

## 第 0 步：域名和托管

- [ ] **0.1【你】** 在阿里云买新域名，完成**域名实名认证**。阿里云的域名不实名认证就解析不了；认证通常 1～3 个工作日。买好告诉 Claude 确切的域名。
- [ ] **0.2【Claude】** 在 Route 53 给新域名建一个解析区域（hosted zone，约 $0.5/月），把它给出的 4 个 NS 地址交给你。
- [ ] **0.3【你】** 阿里云控制台 → 域名 → 修改 DNS 服务器，填那 4 个 NS 地址。生效一般几小时，最长 48 小时。
- [ ] **0.4【Claude】** 在 `infra/` 加 WebsiteStack，包括：
  - 私有桶，只许 CloudFront 读；
  - ACM 证书，在 Route 53 自动验证；
  - CloudFront 分配：根域名为正式地址，www 永久跳转到根域名；
  - 两个 CloudFront 函数，从 CouchShip 的 `assets/mockups/website/tools/cloudfront/` 改过来：干净网址、.html 跳转、末尾斜杠处理；给 .md 加 canonical 头；
  - 访问日志写进私有桶，保存 13 个月。

  部署前先 `cdk diff` 给你看，再部署。

  **做完的标准**：`https://新域名/` 能打开一张占位页；`http://` 和 `www` 都跳到 `https://新域名/`。

## 第 1 步：把工具搬过来

全部由 **【Claude】** 做。来源路径都相对于 `/Volumes/zheli/code/PocketPane`。

- [ ] **1.1 建站脚本**：
  - `assets/mockups/website/tools/build_site.py` → CatchLine 仓库的 `website/tools/build_site.py`；
  - 一起搬过来的还有 `audit_site.py`、`geo_check.py`、`indexnow.py`、`serve_site.py`；
  - 把 SITE、DEFINITION、KEY_FACTS、COMPANY、RELEASE、CORE 等常量换成 CatchLine 的；
  - SoftwareApplication 结构化数据里写上 App Store 链接和价格。

  **做完的标准**：本地能生成整站，`audit_site.py` 不报错。
- [ ] **1.2 写文章的 skill**：`.claude/skills/website-article/` 整个搬到 CatchLine 的 `.claude/skills/website-article/`。
  - `find_questions.py`：种子词改成实时字幕、翻译、听障相关。找题来源加上**竞品 App 的 App Store 评论**（Apple 有公开的评论 RSS），去掉 Claude Code 的 GitHub issue。
  - `lint_article.py`：一句话定义、禁用说法换成 CatchLine 的。
  - `publish_from_backlog.py`：基本不用改。
- [ ] **1.3 规则文档**：在 `docs/marketing/` 下写：
  - `website-seo.md`：写法规则、网址规则、技术清单；
  - `website-sitemap.md`：全站页面总表；
  - `questions.md`：问题库。

  一句话定义的草稿（第 2.2 步请你确认）：
  > CatchLine is an iPhone app that shows live captions and translations of the speech around you: calls on speaker, meetings, and face-to-face conversations.

## 第 2 步：首批页面上线

- [ ] **2.1【Claude】问题库**：问法不少于 300 条，出处真实：
  - Google 联想词、「People also ask」；
  - Reddit 上的帖子；
  - 竞品的 App Store 评论；
  - 去 ChatGPT 和 Perplexity 里问，记下它们的追问。

  然后归成问题组，每组对应一页。
- [ ] **2.2【你】** 确认一句话定义和首页文案。只需要看这两样。
- [ ] **2.3【Claude】主要页面**：
  - 首页、功能、价格、下载、常见问题、关于，英文加中文；
  - 隐私政策和帮助页链回 catchline.deskfox.cn。
- [ ] **2.4【Claude】首批 15～20 篇内容页**，四类：
  - **用法场景**：电话开外放加字幕、出国看病、开会、听课、听父母用另一种语言打电话等；
  - **教程**：怎么给 iPhone 上的通话加字幕、怎么导出文字记录、怎么用关键词提高准确度；
  - **对比**：和 iOS 自带的实时字幕、iOS 电话里的实时翻译、Google Live Transcribe、Otter、Google 翻译对话模式等比。每家的功能都要先核对官方资料；
  - **排错**：没有字幕、延迟、识别错语言。

  每篇都过 lint；另起一个复核 agent，只给它文件和规矩，结论只有过、改、弃三种。
- [ ] **2.5【Claude】上线**：部署后逐页确认都能正常打开（返回 200），跑 `geo_check.py`，再推一次 IndexNow。
- [ ] **2.6【你】** 登录 Google Search Console 和 Bing Webmaster Tools，添加新域名。验证用的 TXT 记录由 Claude 加进 Route 53。提交 sitemap。**Bing 最要紧**，因为 ChatGPT 联网搜索用的是 Bing 的索引。
- [ ] **2.7【Claude】** 用 App Store Connect 的接口工具（`~/.appstoreconnect/asc`），把 App 的营销网址（Marketing URL）改成新域名。支持网址不动。
- [ ] **2.8【Claude】** 官网上所有指向 App Store 的链接都带来源标记（`ct=` 参数，比如 `ct=site-home`、`ct=reddit`）。这样 App Store Connect 的分析里能看到每个来源带来了多少下载。

**第 2 步做完的标准**：新域名上有主要页面和 15 篇以上内容页，sitemap 已提交给 Google 和 Bing。

## 第 3 步：每天自动上线一篇

- [ ] **3.1【Claude】库存**：
  - 先写 20 篇放进 `website/content/backlog/`，写法同 2.4；
  - 用台账 `website/content/backlog/ledger.md` 记每篇的状态，防止重复。
- [ ] **3.2【Claude】自动上线程序**：照 CouchShip 的 `couchship-daily-publish` 重写一份 Lambda，写进 WebsiteStack。
  - 每个工作日 14:30 UTC（美东上午）运行一次；
  - 按当天日期生成网站，只上传变了的文件，刷新 CDN，推 IndexNow，确认新页能正常打开（返回 200）；
  - 每次运行的记录写进 S3 的 `state/runs.jsonl`。

  CouchShip 那份代码不在 git 里，这里要从头写，代码要进仓库。
- [ ] **3.3【Claude】排期**：用 `publish_from_backlog.py` 一次核对约 20 篇，排 4 周，每个工作日 1 篇。
- [ ] **3.4 例行**：库存剩不到一周时，【Claude】写下一批、核对、排期。【你】什么都不用做，除非想看稿。

**节奏**：先每个工作日 1 篇。新站一次铺太多，容易被搜索引擎当成批量内容。跑满 3 周后看收录情况，再决定要不要加到每天 2 篇。

## 第 4 步：站外推广

- [ ] **4.1【你】现在就开始养 Reddit 账号**：用本人的老账号最好。先在相关版块正常参与讨论、回答问题，不提产品。很多版块要攒够信誉（karma）才能发作品帖。
- [ ] **4.2【你】** 建 Facebook 主页「CatchLine」。
- [ ] **4.3【Claude】核对版块规则**：逐个核对下面这些版块的自我推广规则和活跃度，写进 `docs/marketing/offsite.md`。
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
- [ ] **4.6【需要你点头】App 内请求评分**：App Store 上现在只有 1 个评分，而评分会影响 App Store 排名，也影响 AI 推不推荐。可以在用户用满几次之后，弹一次系统自带的评分框（SKStoreReviewController）。这一步要改 App，所以单列，你同意了再做，跟下一个版本一起发。

## 第 5 步：看效果

- [ ] **5.1【Claude】基线测试**：上线前先测一轮，固定 50 题加 6 个品牌问法，记进 `docs/marketing/geo-tracking.md`。
  - 每题记：有没有提到 CatchLine、有没有链到官网、排第几、提到了哪些对手、引用了哪些网站；
  - 平台：ChatGPT、Perplexity、Gemini、Copilot、Google AI 模式。碰到人机验证的，交给【你】手动问。
- [ ] **5.2 每月一轮**：【Claude】重测并写结论；同时用 CloudFront 日志统计 AI 爬虫来访，以及从 AI 网站点进来的访问。
- [ ] **5.3 每月对账**：用 App Store Connect 的分析和销售数据，看来源标记带来的下载和收入。和 12-01 前后的收入比，判断推广值不值得加码。

---

## 下一步

现在等 **0.1**：你买好域名、完成实名认证后，把确切的域名发给 Claude，从 0.2 接着做。

第 1 步不依赖域名，可以先做。
