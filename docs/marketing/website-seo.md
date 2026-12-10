# 官网 SEO / GEO 规则（catchlineapp.com）

> 2026-12-05 从 CouchShip 的 `docs/website-seo.md`（PocketPane 仓库）改成 CatchLine 版。执行步骤见 [plan.md](plan.md)，调研见 [research-2026-12-05.md](research-2026-12-05.md)。
>
> 官网获客以 **GEO** 为主：用户问 ChatGPT、Perplexity、Gemini、Copilot、Google AI 模式「iPhone 上怎么给电话加实时字幕」「有什么 App 能实时翻译对话」时，答案里要出现 CatchLine，推荐理由说得对。SEO 是 GEO 的地基，两件事一起做。
>
> **这份是写官网（主要页面、文章、栏目首页）的唯一规则。** 谁来写都照这份做。
>
> 相关文件：
> - [questions.md](questions.md)：问题库。用户会怎么问，一条一条记下来，每条落到一页。补内容从这里开始。
> - [website-sitemap.md](website-sitemap.md)：全站页面总表。
> - `website/pages/en/`、`website/pages/zh/`、`website/pages/es/`：主要页面和核心词主页的源文件（HTML 片段）。
> - `website/content/`：文章。已发布的放 `en/<栏目>/<网址名>.md`，库存放 `backlog/en/…`，模板是 `_template.md`；中文的放 `zh/…`、`backlog/zh/…`，模板是 `_template.zh.md`。
> - `website/tools/`：生成和检查工具，见第 3 节。

---

## 1. 目标和事实来源

AI 搜索回答问题时：先搜到一批网页，切成一段一段，挑最能直接回答问题的几段拼成答案，再标出处。所以要做到三件事：

1. **被搜到**：覆盖用户会问的每一种问法，AI 爬虫读得到。
2. **被挑中**：每一段都能单独拿出来当答案，说的是具体事实，不是广告话。
3. **被推荐**：讲清楚 CatchLine 适合谁、比别的办法好在哪、哪里不如别人。

**定位**：
- Slogan：**Catch every line.** 中文「每一句，都跟得上。」（中文待负责人确认）。标题位置（`<title>`、H1、H2、分享卡片标题和替代文字、分享图上的字）里出现标语时只用「Catch every line.」；「Catch every word」只能出现在正文句子里，不进任何标题（负责人 2026-12-05 定，`audit_site.py` 和 `lint_article.py` 会查）。
- **需求词在前，标语次要**（负责人 2026-12-07 定，取代「标题一律用标语」）：SEO 对准用户的需求词，不对准品牌名。首页和功能页的 `<title>`、description、H1 用需求词开头（英文 live translation / live translator、live captions；中文 实时翻译、实时字幕，同声传译自然带到；西语 traductor en vivo、subtítulos en vivo），品牌名 CatchLine 放在 title 末尾（`… | CatchLine`）；标语不当 H1，作为 H1 上面一行较小的字（`<p class="slogan">`）留在首屏。词表见 `docs/marketing/keywords.md`。只写商店里现有版本做得到的事。
- 卖点：iPhone 麦克风听得到的话，一两秒内出字幕，翻成你的语言（2.0.1 起译文大字在上、原文小字在下）；会议（尤其远程会议）、面试、开外放的电话、面对面都能用；不用注册账号。快、准（关键词）、简单。
- 面对面（2.0.1）：和面前的人双向翻译，按住说话、松手后用对方的语言外放读出（iPhone 系统语音，不写「自然」「AI」声音），对方不用碰手机、回答显示成字幕；可重播、全屏大字。核心词主页 `/face-to-face-translation`（K3）。
- 字幕模式只解决「听懂」：不出声、不替你回答；面对面才把你的话读出来，也从不提示答案。对外说「不用拉机器人进会议，对方那边什么都不会出现」，不说「对方不知道」；面试只说「每个问题都跟得上」，并写明只出字幕、不提示答案（plan.md「定位」）。
- 设备只写 iPhone，「Requires iOS 18 or later / 需要 iOS 18 或更高版本」。App Store 上虽然列了 Mac 和 Apple Vision，官网不写（plan.md「已定的事」）。
- 用户：在非母语环境里生活、工作、上学的人（SPEC.md 第 0 节「产品路线」）。

**产品事实只认这几处**，别处看到的（包括 App 代码里有、但这几处没写的）不写：
- [SPEC.md](../../SPEC.md)
- [infra/cdk.json](../../infra/cdk.json)：免费、试用、付费的额度
- [web/public/support.html](../../web/public/support.html)、[web/public/fair-use.html](../../web/public/fair-use.html)
- [web/public/privacy.html](../../web/public/privacy.html)：音频和文字记录怎么处理（不保存音频、文字记录只留在设备上）
- App Store 页面：<https://apps.apple.com/us/app/catchline-live-translator/id6821463028>（价格、系统要求、开发者名、App 界面语言；可用 `https://itunes.apple.com/lookup?id=6821463028` 查）

价格写美元（美国区），并注明各国家和地区价格不同。公司名一律写 `Lengjie (Beijing) Technology Co., Ltd.`（B 大写，末尾带点；App Store 上显示小写 b，官网用大写，负责人 2026-12-05 定），代码里是 `build_site.py` 的 `COMPANY`，页面里用 `{{company}}`。

---

## 2. 网站地图

网址用英文小写加短横线。英文在根目录，简体中文加 `/zh`。

| 栏目 | 网址 | 每页回答什么 | 谁写 |
|---|---|---|---|
| 产品 | `/` `/features` `/pricing` `/download` `/faq` `/about` | 主要页面，中英文 | `website/pages/` |
| 用法 | `/use-cases/` 和 `/use-cases/<场景>` | 一种场合怎么用：电话开外放、出国看病、开会、听课、听父母用另一种语言打电话 | 文章 |
| 教程 | `/guides/` 和 `/guides/<教程>` | 一步一步做成一件事：导出文字、用关键词提高准确度 | 文章 |
| 排错 | `/guides/troubleshooting/` 和 `/guides/troubleshooting/<问题>` | 没有字幕、延迟、识别错语言 | 文章 |
| 对比 | `/compare/` 和 `/compare/<a>-vs-<b>` | 和 iOS 自带实时字幕、iOS 电话实时翻译、Google Live Transcribe、Otter、Google 翻译对话模式等比 | 文章 |
| 问答 | `/learn/` 和 `/learn/<问题>` | 一个长尾问题一篇，数量最多的一栏 | 文章 |
| 名词解释 | `/glossary/` 和 `/glossary/<词>` | 一个词是什么意思、和 CatchLine 什么关系 | 文章 |
| 给机器看 | `/sitemap.xml` `/robots.txt` `/llms.txt` `/llms-full.txt`，每页一份 `.md` | 第 3 节 | 自动生成 |

**App 的三页，新老地址都有**（2026-12-09 定）：隐私政策 `/privacy`、合理使用 `/fair-use`、帮助 `/support`，英文和中文在同一页。英文、西语页面链到这里；中文页面继续链到 `https://catchline.deskfox.cn/` 下的老页，因为国内 App 备案填的是那个域名。三个新地址写死在 App 和 App Store 里，不能改；老页一直保留、不跳转。隐私政策和合理使用两边的文字必须一样，要改就 `web/public` 和 `website/pages/en` 一起改。

**栏目首页**：这一栏有了第一篇文章，`build_site.py` 自动生成首页（标题、一句话、定义、本栏全部页面）。想自己写，就放 `website/content/en/<栏目>/index.md`。

**核心词主页**（[keywords.md](keywords.md) 的 K1、K2、K4：`/live-translation-app`、`/live-captions-app`、`/meeting-translation`）：写法和主要页面一样，放 `website/pages/<语言>/<网址名>.html`，**哪种语言有文件就只出哪种语言**（负责人 2026-12-09：先出中文），自动进那种语言的页脚、sitemap、`/sitemap` 页和 llms.txt。再加新的，先在 `build_site.py` 的 `PILLARS` 加一行（页脚用的短名）。这些页不过 `lint_article.py`，只有 `audit_site.py` 查。

**加新栏目**：要同时改 `build_site.py` 的 `SECTION_KEYS`、`SECTION_TEXT`，`cf_rules.py`，`cloudfront/cf-rewrite.js` 和 `test_functions.cjs`，`audit_site.py` 的 `SECTIONS`。

### 2.1 总表：[website-sitemap.md](website-sitemap.md)

全站每一页一行，顺序就是 sitemap、`/sitemap` 页、llms.txt 里的顺序。列：网址、栏目、类型、问题组、英文标题、中文标题、一句话说明（英文，20 词内）、上级、状态（en/zh）、最后更新。新文章由发布工具插行；手写也照这个格式。中文文章自己占一行，网址写 `/zh/…`。

### 2.2 三种网站地图

- **`/sitemap.xml`**：索引，列 `/sitemap-en.xml`、`/sitemap-zh.xml`、`/sitemap-es.xml`。每个网址写 `<loc>`（和 canonical 一样）、`<lastmod>`、各语言的 `hreflang`，加一条 `x-default` 指向英文（没有英文版的页指向它自己）。只列已发布的页；`publish_on` 没到的不列。
- **`/sitemap` 页**：给人看，每种语言一页，开头一句话加一句话定义，按栏目分组。
- **`/llms.txt`**（llmstxt.org 格式）：`# CatchLine`，引用块写一句话定义，「关键事实」几条（`build_site.py` 的 `KEY_FACTS`），再按栏目列每页的 `.md` 链接。`/zh/llms.txt` 是中文，`/es/llms.txt` 是西班牙语（栏目标题和中文版一样用英文）。`/llms-full.txt` 把英文全部 `.md` 接起来。

---

## 3. 技术规则

**全部由 `website/tools/build_site.py` 生成**（2026-12-05 从 CouchShip 搬来改过，只用 Python 标准库）：

```bash
python3 -I website/tools/build_site.py --out <临时目录> [--as-of 2026-12-09]   # 生成整站
python3 -I website/tools/audit_site.py --site <临时目录> --out <另一个临时目录>   # 检查，必须 0 条
python3 -I website/tools/serve_site.py [--port 8766]                            # 本地预览，网址规则同线上
node website/tools/cloudfront/test_functions.cjs                               # CloudFront 网址规则自测
python3 -I website/tools/geo_check.py --base http://127.0.0.1:8766 --out <目录>  # 用 25 种爬虫身份请求每一页
python3 -I website/tools/indexnow.py --site <目录> --state <json> [--dry-run]    # 上线后通知 Bing 等
```

**定时上线**：文章文件头写 `publish_on: YYYY-MM-DD`，这天以前（按美东日期）`build_site.py` 不生成这页，也不进任何列表。`--as-of` 或环境变量 `CATCHLINE_AS_OF` 可以看某一天的样子。`website/content/backlog/` 永远不读。

**主要页面的源文件**（`website/pages/<语言>/<页>.html`）是 HTML 片段：一个 `<title>`、一个 `<meta name="description">`、一个 `<main>`。顶栏、页脚、head 由程序加。可用的占位符见 `build_site.py` 开头的说明，常用的：
- `{{definition}}` 一句话定义；`{{badge}}` App Store 徽章；`{{store}}` 带来源标记的 App Store 链接；
- `{{price_monthly}}`、`{{price_yearly}}`、`{{free_daily_minutes}}`、`{{trial_days}}`、`{{trial_hours}}`、`{{paid_monthly_hours}}`：价格和额度不在页面里写死。额度和 `infra/cdk.json` 对不上时生成会停下。
- `{{privacy}}`、`{{fair_use}}`、`{{help}}`、`{{email}}`：老地址上的页。
- 问答写成 `<div class="qa"><h3>问题</h3><p>答案</p></div>`，自动生成 `FAQPage`。

**App Store 链接一律带来源标记**（plan.md 2.8）：`https://apps.apple.com/app/apple-store/id6821463028?ct=<来源>&mt=8`。官网自动生成：正文 `ct=site-<页>`、中文 `ct=site-zh-<页>`、西语 `ct=site-es-<页>`、顶栏按钮 `ct=site-<页>-nav`、文章 `ct=site-a-<网址名>`。站外帖子用 `ct=reddit` 这类。`APP_STORE_PT` 填上 App Store Connect 的 provider token 后，链接会多带 `pt=`。

**AI 读得到**：每页纯 HTML，正文不靠 JavaScript；每页另有一份 `.md`（`/faq` ↔ `/faq.md`），网页 `<head>` 写 `<link rel="alternate" type="text/markdown">`，`.md` 的响应头由 CloudFront 函数加 `Link: rel="canonical"`。图里的字是 HTML；示意图写 `role="img"` 和说明。

**robots.txt 全部放行**，点名 22 个 AI 和搜索爬虫（`AI_BOTS`），末尾写 `Sitemap:`。爬虫名每月复查。

**每页的头部**：`<title>` 60 个字符以内（中文一个字算 2）；description 150 以内（同样算法，中文约 75 字）；canonical 指向自己；hreflang 列出已发布的语言加 `x-default`；Open Graph 和 X 卡片，分享图 `website/static/share/og-en.png`、`og-zh.png`（1200×630；还没有 `og-es.png`，西语页先用英文图）。

**结构化数据（JSON-LD）**：

| 页面 | 加什么 |
|---|---|
| 全站 | `Organization`（公司名、logo、邮箱、`sameAs` App Store 开发者页）、`WebSite` |
| 首页、价格、下载 | `SoftwareApplication`：`operatingSystem` iOS 18 or later；`offers` 写免费下载和两档 Pro 的美国价；**不写评分** `aggregateRating` |
| 有问答的页 | `FAQPage`，和页面上看得见的一字不差 |
| 教程 | `TechArticle`，有编号步骤再加 `HowTo` |
| 用法、对比、问答 | `TechArticle` 或 `Article` |
| 名词解释 | `DefinedTerm` |
| 除首页外每页 | `BreadcrumbList` |
| 关于 | `AboutPage` |

**网址规则**归两个 CloudFront 函数（`website/tools/cloudfront/`）：www 跳到不带 www；`/x` 读 `x.html`；`.html` 网址跳到干净网址；只有首页和栏目首页带末尾斜杠；挡扫描器。`cf_rules.py` 是同一套规则的 Python 版，本地预览和检查用。

**发布前检查**：`audit_site.py` 必须 0 条，否则不发。它查 canonical、hreflang、站内链接、孤页、sitemap、标题和描述长度、结构化数据、标题层级、一句话定义、开头段落长度、「适合谁」、近似重复页、`.md` 和 llms.txt 是否齐全，以及第 5.5 节的红线说法。

**站内链接**：每篇文章至少链到 `/features`、1 篇别的文章和 `/download`（全站只有这一篇文章时，「别的文章」这条 `audit_site.py` 不查；库存文章只能链已上线的页，所以第一批排期时在 `website/content/en/` 里给每篇补一条链向同一天或更早上线的文章）；每栏首页链到本栏全部页面；页脚链到各栏首页、网站地图、各种语言和老地址上的三页。

**速度**：一个 CSS 文件，不加载网页字体，首屏没有脚本（只有语言提示条一个小脚本，延后加载；英文首页 `<head>` 里另有一小段按语言跳转的脚本，不到 1 KB）。

---

## 4. 语言

- 英文在根目录，简体中文在 `/zh/`，西班牙语在 `/es/`。路径部分各语言一样。
- **主要页面中英西三种都有；文章写英文和中文**（负责人 2026-12-09 定，取代「文章只写英文」）。中文文章按中文读者自己的问法另选题、另写，不是英文文章的翻译，规矩见第 5.8 节；中英文各排各的期。碰巧中英文有同一个 `<栏目>/<网址名>`，就当成同一页的两种语言互相指（hreflang），所以**只有内容真的对应时才用同一个网址名**。西语只做 7 页主要页面（负责人 2026-12-05 定：美国家里说西语的人远多于其他语言，英西互译是美国最大的一对），文章暂不出西语版。其他语言等有数据再说。
- **西语文字由 AI 翻译，发布前要请西语母语者核对。** 包括 `website/pages/es/` 的 7 页、`build_site.py` 里西语的 `DEFINITION`、`KEY_FACTS`、`SECTION_TEXT`、`UI`、首页「试一试」的文字，`try-demo.js` 的西语提示和 `lang-hint.js` 的西语提示条。核对完把这句改成「已由 ×× 于 ×× 核对」。
- 西语写法：对用户用 tú（和 App 的西语界面一样），面向美国和拉美，用拉美常见的词（computadora、audífonos、agregar）；标语照用英文「Catch every line.」，不另造西语标语（标签加 `lang="en"`）；价格写美元，格式 `US$9.99`，并注明各国家和地区价格不同。
- hreflang 只列真有的语言版本；没有那种语言版本的页，语言链接去那种语言的首页。
- **语言栏**：每页最上面一条细栏，用各自的文字写出全部语言「English · 中文 · Español」，当前语言填色，随页面滚走；页脚也列全部语言。负责人 2026-12-05 定：要一眼看得到、点一下就换（原来顶栏是个「EN ▾」小菜单，不显眼）。语言超过 5 种再改回菜单。
- **只有首页自动跳一次**（负责人 2026-12-05 定）：从站外打开英文首页 `/` 时，按访客选过的语言（点语言栏时记在浏览器里），没选过就按浏览器语言，简体中文去 `/zh/`，西语去 `/es/`，其他语言留在英文。从本站别的页点过来的不跳，所以点 English 一定能回英文首页；选过 English 的以后也不跳。搜索引擎用英文抓取，不跳，`/` 仍是 x-default。不按 IP 跳。代码在 `build_site.py` 的 `home_redirect()`，放在 `<head>` 里，英文页不会先闪一下。
- **其他页都不自动跳**：浏览器语言和当前页不一样、另一种语言的版本存在时，顶上提示一行「这页有简体中文版 ›」或「Esta página está disponible en español ›」（`website/static/lang-hint.js`，只用 JavaScript 加，正文不变；繁体中文浏览器不提示；es-US、es-MX、es-419 等都算西语）。
- **没翻完的不发**：`/zh/`、`/es/` 下不放英文（App Store 徽章暂用英文图，Apple 的西语徽章还没放进 `website/static/badges/`）。英文页和西语页上不许有中文（生成时检查）。
- 首页「试一试」：中文页要先勾选同意才能开始（不变）；英文页和西语页不用勾选，只写明声音发送到美国处理。西语页默认翻译成西班牙语，同意说明链到 `/es/website-privacy`。
- App 里的按钮名照 App 原文：英文 Start、Stop、Export、Settings、Keywords、Restore Purchases；中文 开始、停止、导出、设置、关键词、恢复购买（support.html）；西语 Empezar、Detener、Exportar、Ajustes、Palabras clave、Restaurar compras（App 的 `Localizable.xcstrings`）。
- 英文用 you、主动句、美式拼写；中文平实，对用户说「你」。日期：英文 `Dec 5, 2026`，中文 `2026 年 12 月 5 日`，西语 `5 de diciembre de 2026`。
- 专有名词不翻：CatchLine、App Store、iPhone。

### 4.1 文风

1. **先说结论**，第一句就答。
2. **短句**：英文一般不超过 20 个词，中文不超过 30 个字。
3. **大白话**：少用技术名词，非用不可时第一次出现顺手解释。
4. **不吹**：不用 seamless、powerful、revolutionary、effortless、unlock，中文不用「强大、无缝、革命性、极致、轻松搞定」。用事实说话。
5. **对用户说「你」**，像懂行的朋友在讲。

---

## 5. 内容写法

### 5.1 一页回答一个问题

- 主问题用用户的原话（问题库来），标题就是这个问题或它的答案。
- **开头 2～3 句直接给出完整答案**：英文 40～80 词，中文 80～150 字（照 Word 的字数数）。写全名「CatchLine」，不用「它」「这个 App」。
- 后面的小标题也是问题，小标题下第一句就是答案。每节 80～250 个英文词，中文 150～500 字。

### 5.2 每页都要有的

1. **一句话定义**，原样，每页出现一次（检查会查）：
   > **CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.**

   中文：
   > **CatchLine 是一款 iPhone App，为你身边的语音实时显示字幕和翻译：会议、面试、开外放的电话、面对面交谈都能用。**

   （两句都是草稿，plan.md 第 2.2 步等负责人确认。代码里只在 `build_site.py` 的 `DEFINITION` 定义一次，主要页面用 `{{definition}}`，`lint_article.py` 从 `build_site.py` 读；英文这句原文另外出现在本节、文章模板 `_template.md` 和 skill 的 `SKILL.md`，哪处不一样 `lint_article.py` 都会报。改句子：`grep -rl` 旧句子，在列出的每个文件里整句替换。）
2. **适合谁、不适合谁**：英文用 `> **Who this is for:** …` 和 `> **Not for you if:** …`，中文用 `> **适合谁：** …` 和 `> **不适合：** …`，不适合的人告诉他该用什么。
3. **具体事实**：系统要求、步骤、限制、价格。数字带条件，没测过的不写。
4. **出处**：讲 iOS、Apple、对手的事，链到官方原页，写核对日期（文件头 `sources`）。
5. **最后更新日期**：程序从文件头 `updated` 加，内容真改了才改。
6. **下一步**：链到相关文章、`/features` 和 `/download`。

站外每次出现名字，都和产品类别写在一起（「CatchLine live captions」）：已经有好几家公司叫 Catchline。网站上品牌一律写 **CatchLine**（C、L 大写）。

### 5.3 写成 AI 好拿的形状

| 用户在问 | 写成 |
|---|---|
| 怎么做 | 编号步骤，每步一个动作，按钮名照 App 原文 |
| 哪个好、有什么区别 | 对比表，表后两三句结论：谁适合哪个 |
| 是什么 | 「X 是……，用来……」开头，再一个例子 |
| 能不能、安不安全 | 第一句直接答「能／不能」，再说条件 |
| 出错了 | 症状 → 原因 → 一步步怎么修 |
| 有几种办法 | 编号清单，每个办法：名字、一句话、适合谁、链接 |

### 5.4 诚实地比

- 对比页把 CatchLine 和别的办法放在一起，每个都写优点、缺点、适合谁；对手比我们强的照写（例：iOS 自带的功能不用另装 App；它具体能做什么，以 Apple 官方说明为准，写核对日期）。
- 我们做不到的直说（同一台 iPhone 上的通话、准确度没法保证、没有安卓版），并给出办法。
- 别的办法怎么用也教，帮到人的页面才会被引。
- 每家的功能都先核对官方资料，写核对日期。

### 5.5 红线（`audit_site.py` 会查，查到就不发）

1. **不说能给同一台 iPhone 上的通话加字幕**。iOS 不允许。要写就写「不能」，并给出办法：另一台手机开外放，或在第二台设备上用 CatchLine。
2. **不说是医疗或法律级的准确度**。不写 medical-grade、legal-grade、HIPAA、100% accurate、医疗级、百分之百准确。涉及看病、合同、钱的场景，提醒和对方当面确认。
3. **不冒充 Apple 或 Soniox**，不暗示合作或认可。页脚有独立声明和商标说明。语音识别服务商的名字只在隐私政策里出现，官网不拿它做卖点。
4. **不编数字、评价、用户故事**。不写「数千人在用」。**App Store 上的评价未经评价人同意不能用**；也不放评分和星级（结构化数据里也不写）。
5. **写给听障人群的内容格外谨慎**：不夸大、不煽情，不说「suffer from」「聋哑」；说明自动字幕可能有错，代替不了专业人工字幕（CART）或手语翻译。
6. **没有的功能不写**；只写第 1 节几处来源里有的。没实测的说法记进文件头 `verify`。
7. **已上线的页不改**，要补就写新的。页面上不写「coming soon」「还没」；做不到的写「做不到」并给办法。
8. **不藏字、不堆关键词、不做只换关键词的重复页**（检查会查近似重复）。
9. 示意图里用演示内容，不用真人真事。

### 5.6 每页都要有别处没有的东西

至少一样：一套真能照着做的步骤；一张表（对比、要求、限制）；一个从头到尾讲清楚的场景；一段排错；核对过出处的事实整理；一个诚实的「不能」。没有就不写这页，把问题并进别的页。同一个主问题只有一页。

### 5.7 交稿前检查表

- [ ] 主问题来自问题库，文件头写了问题编号。
- [ ] 开头 2～3 句答完，能单独引用，写了全名 CatchLine。
- [ ] 一句话定义原样出现一次。
- [ ] 有「适合谁、不适合谁」。
- [ ] 小标题是问句，每节第一句就是答案。
- [ ] 有第 5.6 节的一样「别处没有的东西」。
- [ ] 讲 iOS、对手的事有出处和核对日期；对比写了对手的优点。
- [ ] 没碰第 5.5 节的红线。
- [ ] 按钮名和 App 原文一致。
- [ ] 链到了 `/features`、1 篇别的文章和 `/download`。
- [ ] 标题 60、description 150 以内。
- [ ] `build_site.py` 生成通过，`audit_site.py` 0 条。
- [ ] 总表 [website-sitemap.md](website-sitemap.md) 里这一页有行。

### 5.8 中文文章（负责人 2026-12-09 定）

前面 5.1～5.7 都照办，另外这几条。`lint_article.py` 查文章，`audit_site.py` 查 `/zh/` 下每一页（包括核心词主页）；词表只在 `audit_site.py` 的 `ZH_CLAIMS`、`ZH_REDLINES`、`ZH_ABSOLUTE` 写一份。

| 项目 | 限制（字数照 Word：汉字、中文标点、英文单词、数字各算 1） |
|---|---|
| 标题 | 宽 60 以内（汉字算 2，字母数字算 1），就是 30 个汉字 |
| description | 至少 50 字，宽 150 以内，就是 75 个汉字 |
| 开头答案 | 80～150 字，写全名 CatchLine，不用「它」「这个」「我们」开头 |
| 每节（`##`，常见问题和下一步除外） | 150～500 字，表格不算进上限 |
| 全页 | 至少 700 字 |
| 常见问题 | 3～6 条 |

1. **不写价格**（国区和美区不同，也可能调）。只写「每天免费 3 分钟」，价格写「以 App Store 显示的为准」。
2. **广告法**：最好、最佳、最准、最快、第一、唯一、顶级、国家级、独家、领先、极致这类绝对化用语，说谁都不用，依据见 [china-channels.md](china-channels.md) 第 4 节；「强大、无缝、革命性、神器、轻松搞定」也不用。用户原话里有的，只能留在 `primary_question` 和「常见问题」的问题里，**标题和小标题不行**。想说「最好先试一次」就写「建议先试一次」。
3. **红线的中文说法**：同一台 iPhone 上的通话只能写「不能」；不写医疗级、法律级、百分之百、准确率数字；不提语音服务商；不写苹果官方 App（写「iPhone 自带的……」）；不写「还没有」「即将」「敬请期待」「暂不支持」；写「聋人」「听障者」「听力不好的人」，不写「聋哑」「残疾」「正常人」；不说、也不暗示对方看不到、不知道你在用；不提会议机器人；面试只说看清问题，不提示答案。
4. **主问题从 [china-channels.md](china-channels.md) 第 5.2 节来**，编号是 `Z-` 加那张表的序号；标了「不写」的不能用。新问法接着那张表往下加。

---

## 6. 文章文件的格式

- 已发布：`website/content/en/<栏目>/<网址名>.md`，网址就是 `/<栏目>/<网址名>`（排错是 `guides/troubleshooting/<网址名>.md`）。
- 库存：`website/content/backlog/en/…`，同样的路径。`build_site.py` 不读库存。
- 中文：`website/content/zh/…`、`website/content/backlog/zh/…`，上线网址前面加 `/zh`。**文件里的 `path`、`related` 和正文链接都不写 `/zh`**，程序会加；台账、网站地图总表、发布命令里写 `/zh/…`。模板 `_template.zh.md`。
- 模板：`website/content/_template.md`，文件头格式同 CouchShip（`docs/website-content/_template.md`）。**字段名以模板为准**，工具跟着模板改。`build_site.py` 用到的字段：`path`（可省，省了按文件位置算；写了要和位置一致）、`title`、`description`、`updated`（必填）、`schema`、`sources`（每条 `url`、`title`、`checked`）、`answer`（名词解释页的 `DefinedTerm`）、`publish_on`。其余字段（`id`、`type`、`lang`、`primary_question`、`question_ids`、`who_for`、`not_for`、`verify`、`related`、`status`）给 `lint_article.py` 和 `publish_from_backlog.py` 用，不上页面。值后面可以带 `   # 说明`（模板里就有），三个工具都会去掉。
- Markdown 支持：标题、段落、加粗、斜体、行内代码、链接、编号和圆点列表（可嵌套）、表格、引用块、代码块、分隔线。`## Frequently asked questions`（中文 `## 常见问题`）下面的 `**问题？**` 加下一行答案，自动生成 `FAQPage`。
- 正文里可以用 `{{definition}}`、`{{price_monthly}}` 这类占位符，见第 3 节。

---

## 7. 上线后看效果

- Google Search Console、Bing Webmaster Tools 看收录和搜索词（**Bing 最要紧**：ChatGPT 搜索、Copilot 用 Bing 的索引）。上线后跑 `indexnow.py`。
- CloudFront 访问日志里数 AI 爬虫来访，和从 chatgpt.com、perplexity.ai、gemini.google.com 点进来的访问。
- 每月一轮问 AI（plan.md 5.2），记在 `docs/marketing/geo-tracking.md`。
- App Store Connect 的分析里按 `ct=` 看各来源带来的下载（plan.md 5.3）。
