---
name: website-article
description: 给 CatchLine 官网（catchlineapp.com）写新的 SEO / GEO 文章的完整做法：先找真实用户想要实时字幕、通话字幕、翻译或听力帮助时会怎么问 AI 和搜索引擎（Google 联想、People also ask、Reddit、竞品 App Store 评论、AI 追问），从里面挑现有页没答过的问题当标题，照规矩写英文或中文，自动检查，登记问题库和台账；也管文章库存（website/content/backlog/）和每个工作日从库存排期自动上线。只要是给官网加文章、写库存、补内容、做 SEO、做 GEO、找用户怎么问、排期上线，就用这个 skill。
---

# 官网新文章：从用户真实问法到上线

> 2026-12-05 从 CouchShip（PocketPane 仓库）的同名 skill 搬来，改成 CatchLine 的。规矩的原文是 [docs/marketing/plan.md](../../../docs/marketing/plan.md)「先记住的规矩」；写法细则在 [docs/marketing/website-seo.md](../../../docs/marketing/website-seo.md)（第 5、6 节），两边冲突以 plan.md 为准。竞品事实只认 [docs/marketing/competitors.md](../../../docs/marketing/competitors.md) 里核过官方出处的，写之前再打开原页核一次。

## 先记住六条

1. **一个问题只写一页**，开头 2～3 句直接给出完整答案。已经上线的页不删、不改；要补内容就**新写**一页。
2. **英文和中文两条线**（负责人 2026-12-09 定）。英文放 `website/content/en/<栏目>/<网址名>.md`，中文放 `website/content/zh/…`。下面各步按英文写；中文不一样的地方都在最后「中文文章」一节。
3. **只写真的**：不编数字、评价、用户故事；没实测的说法照样写成正式版的样子，但**只**记进文件头 `verify`（内部用，不上页面）。对比别家要公道，对方的长处照写，带官方出处和核对日期。
4. **按已上线写**：页面上不写「not yet」「coming soon」「planned」「in a future update」这类字。真做不到的写「can't」「doesn't」，再告诉读者该怎么办。
5. **CatchLine 的红线**（plan.md 第 5 条，脚本会查一部分）：
   - 不说能给**同一台 iPhone** 上的通话加字幕：iOS 不允许 App 听到本机通话。正确说法是「电话在另一台手机、座机或电脑上开免提，CatchLine 在 iPhone 上听」。
   - 不说医疗级、法律级、100% 准确；不说能代替口译、CART 字幕员或助听器；不建议在紧急情况下依赖它（紧急情况打 911 或当地急救电话，美国听障用户可用 IP CTS 和 711 中继）。
   - 不冒充 Apple，不提语音服务商的名字。
   - 写给听障人群的内容格外谨慎：不夸大、不煽情，用「deaf or hard of hearing」「people with hearing loss」，不用「hearing impaired」「suffers from」。合资格的美国用户，先告诉他们免费的 IP CTS 电话字幕服务（InnoCaption、CaptionCall、ClearCaptions、Rylo、Rogervoice）。
6. **节奏**：每个工作日英文、中文各上线 1 篇，各排各的。平时提前核对一批、排上日期，到日子由 AWS 上的定时任务自己上线（第 7 步）。

## 文件放哪（官网生成器 `website/tools/build_site.py` 也读这里）

```
website/content/
  _template.md                       文章模板（文件头格式和 build_site.py 约定好，不要改字段名）
  _template.zh.md                    中文文章模板
  en/<栏目>/<网址名>.md               已上线或已排期的英文页；网址 = /<栏目>/<网址名>
  backlog/
    ledger.md                        库存台账：每篇一行，防重复
    en/<栏目>/<网址名>.md             库存：写好、没排期；生成器不读这个目录
  zh/…、backlog/zh/…                 中文文章，同样的路径；上线网址是 /zh/<栏目>/<网址名>
docs/marketing/
  questions.md                       问题库（问法、出处、问题组 → 页面）
  competitors.md                     竞品资料（官方出处 + 核对日期）
  website-sitemap.md                 全站页面总表（site-core 维护；文章上线时脚本加一行）
  launch-checks.md                   上线前核对表（发布时脚本把 verify 抄进来）
```

栏目（网址第一段）和问题库里的页面类型一一对应：

| 页面类型（问题库） | 栏目 | `type` | 写成什么样 |
|---|---|---|---|
| 功能 | `/features/<网址名>` | feature | 这个功能能做什么、不能做什么、怎么用（归「产品」栏，没有自己的栏目首页，上级是 `/features`） |
| 场景 | `/use-cases/` | use-case | 从头到尾的一个具体场景：看病、开会、听课、给父母打电话…… |
| 教程 | `/guides/` | guide | 编号步骤，按钮名照 App 原文 |
| 排错 | `/guides/troubleshooting/` | troubleshooting | 症状 → 原因 → 修法 |
| 对比 | `/compare/` | compare | 对比表 + 各自适合谁，对方的长处照写 |
| 问答 | `/learn/` | article | 一个问题、一个直接答案，再展开 |
| 名词解释 | `/glossary/` | glossary | 「X 是……，用来……」开头，再一个例子 |

栏目以 `build_site.py` 的 `SECTION_KEYS` 为准（网站地图总表「栏目」一列用它的中文名：用法、教程、排错、对比、问答、名词解释；功能页写「产品」）。

主要页面 `/`、`/features`、`/pricing`、`/download`、`/faq`、`/about` 和 `/sitemap` 由生成器自己出，文章可以直接链。栏目首页（`/guides/` 这类）在这一栏有了第一篇已上线的文章后才由生成器生成，检查脚本也照这个算。隐私政策、帮助页在 `https://catchline.deskfox.cn/`，链过去用完整网址。

## 第 1 步：找用户真实的问法

站在用户的角度想（谁 × 在哪 × 用什么 × 要做什么 × 担心什么，见问题库开头）。先用脚本：

```bash
python3 -I .claude/skills/website-article/scripts/find_questions.py --seeds        # 看默认种子词和竞品 App 列表
python3 -I .claude/skills/website-article/scripts/find_questions.py "caption phone calls" "translate phone call"
python3 -I .claude/skills/website-article/scripts/find_questions.py --reviews --app rogervoice --pages 2
python3 -I .claude/skills/website-article/scripts/find_questions.py --reviews --grep call --grep translat
```

它查两处，只用公开接口、正常访问、每次请求之间停一下：
- **Google 联想词**：人在搜索框里真正打的字。加 `--deep` 会再拼 a～z 多查一轮。
- **竞品 App 的 App Store 评论**：Apple 公开的评论 RSS（每页 50 条，最多 10 页）。看用户抱怨什么、想要什么（「wish it could…」「doesn't work on calls」「too expensive」）。评论是心声不是问句，记进问题库时引用原话，出处写那个 App 的 App Store 评论页。竞品列表在脚本 `APPS` 里，和 competitors.md 保持一致。

输出最后一列「已有的近似页」只是提示，要自己点开那页看主问题到底一样不一样。联想词里有无关的（比如 Instagram captions、OtterBox 手机壳），手动删掉。

脚本查不到的，用浏览器像人一样打开看（只读：自己开新标签页，用完关掉；不登录、不发帖、不点赞；碰到人机验证就停，不绕过）：
- Google 搜索结果页的「People also ask」和「相关搜索」（`hl=en&gl=us`）。
- Reddit：r/deaf、r/HardOfHearing、r/languagelearning、r/expats、r/iphone 里搜关键词。2026-12-05 这台机器上的浏览器工具打不开 reddit.com（安全限制），那就记下来交给负责人，或者用别的来源。
- 在 ChatGPT（不登录也能问）、Perplexity、Gemini 里问种子问题，记下它们**追问**的下一个问题、推荐了谁、引用了谁、哪里说错了。缺的和错的就是我们要写的。

**记进问题库** [docs/marketing/questions.md](../../../docs/marketing/questions.md)：格式照它第 2 节，编号接着最大的往后排（`grep -oE "^\| E-[0-9]+" docs/marketing/questions.md | sort -t- -k2 -n | tail -1`），出处写链接。

## 第 2 步：选题

1. 把同一个意思的问法归成一组。在问题库第 4 节「问题组 → 页面」表里新开一行（组号接着往后排），主问题用最像用户原话的那句，写上页面类型。
2. 查重：`grep -rn "primary_question" website/content/en website/content/backlog/en | grep -i <关键词>`，再读最接近的一两页。一大半答案一样 → 不写，换题。
3. 每页至少要有一样「别处没有的东西」：照着能做的步骤、对比或限制表、从头到尾的具体场景、排错、核对过出处的事实整理、诚实的「不能」。
4. 定网址：按上面的栏目表；网址名用英文小写加连字符，像用户会搜的词。
5. **标题就是用户的问题**（或它的直接答案），用他们的说法，不用我们的功能名。例：写「How do I get captions for a phone call on iPhone?」，不写「CatchLine Call Mode Explained」。

## 第 3 步：查事实

- **讲 iOS 自带功能**（实时字幕、电话实时翻译、翻译 App、通话录音）：打开 Apple 官方支持页核对原文，记进 `sources`，写核对日期。机型、语言、地区限制常变，逐字核。
- **讲别家 App**：先看 competitors.md，再打开它的官网、帮助中心或 App Store 页核一次。照实写它们的优点。
- **讲 CatchLine 自己**：依据是 [App Store 页面](https://apps.apple.com/us/app/id6821463028)、`ios/` 里的英文文案（按钮名照原文）、帮助页 catchline.deskfox.cn。价格、额度：免费每天 3 分钟；Pro $9.99/月或 $59.99/年，每月 40 小时（合理使用），新订阅 7 天试用含 3 小时（2026-12-05 App Store）。**没在真机上试过的每一条都记进 `verify`**。
- 不编数字、评价、用户故事；不贬低对手。

## 第 4 步：写

照 [website/content/_template.md](../../../website/content/_template.md) 写，文件头每一项都填：

- `title` 60 个字符以内，`description` 150 个字符以内。
- `answer` 40～80 个英文词，就是正文第一段，一字不差；写全名 CatchLine，不用 It / This 开头。先给结论，再说怎么做。
- 一句话定义原样一次，单独一段、加粗：

  **CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.**

  代码里只在 `website/tools/build_site.py` 的 `DEFINITION` 定义一次（`lint_article.py` 从那里读）；这里、模板、`website-seo.md` 第 5.2 节是同一句原文，任何一处不一样 `lint_article.py` 都会报。负责人改句子时，`grep -rl` 旧句子，在列出的每个文件里整句替换。
- 标题、小标题里不写「Catch every word」，标语是「Catch every line.」；「Catch every word」只能出现在正文句子里（负责人 2026-12-05 定，检查会查）。
- 「Who this is for / Not for you if」小框；不适合的人告诉他该用什么（比如本机电话要字幕 → iPhone 自带的 Live Captions；美国合资格听障用户 → IP CTS 服务）。
- 小标题是用户会问的问句，小标题下第一句就是答案；每节 80～250 词，只讲一件事。
- 别的办法也照实教（比如怎么打开 iPhone 的 Live Captions），再说清它在哪种情况下不够、什么时候 CatchLine 更合适，一两句，不每段塞广告。
- 「Frequently asked questions」3～6 条，问题用问题库里的原话。
- 「Next steps」和 `related`：至少 `/features`（或某个功能页）和 `/download`，链到的页必须已经存在。
- 不放图，不留 `【…】` 占位；不写中文字。
- `updated` 写当天。现写现发的 `status: approved`；写进库存的 `status: backlog`。
- 文风：先说结论、短句、大白话、不吹，读起来像母语者写的。

## 第 5 步：检查

1. 跑检查，必须全部 OK：

   ```bash
   python3 -I .claude/skills/website-article/scripts/lint_article.py website/content/backlog/en/guides/<新页>.md
   ```

   它查文件头、字数、开头那段、一句话定义、适合谁的小框、常见问题和下一步、禁用说法（服务商名、冒充 Apple、医疗/法律级、准确度承诺、「hearing impaired」「suffers from」、编造的人数）、「同一台 iPhone 的通话」「代替口译」「紧急情况」这类说法（句子里没有否定词就报）、「not yet」这类字、主问题和网址有没有重复、`related` 链的页存不存在、`question_ids` 在问题库里有没有、台账或网站地图有没有这一行。
2. 再人工过一遍脚本查不了的：事实对不对、出处是不是官方原页、对比公不公道、有没有写了没实测的功能却没进 `verify`、有没有换了说法的「还没做」（比如「for now」「at the moment」）、写给听障读者的段落有没有煽情。最好另起一个复核 agent，只给它文件和这份规矩，结论只有过、改、弃。
3. 本地生成一次看有没有报错：`python3 -I website/tools/build_site.py --out <临时目录>`，再 `python3 -I website/tools/audit_site.py --site <临时目录> --out <另一个临时目录>`，必须 0 条。

## 写进库存（不发布）

库存在 `website/content/backlog/`。和上面的不同只有这几处：

- 文件放 `website/content/backlog/en/<栏目>/<网址名>.md`，`status: backlog`。生成器不读这个目录，合进 main 也不会上线。
- 动笔前在 `backlog/ledger.md` 占题（主会话改台账，子 agent 不碰）。台账编号一律写 `A-` 加三位数字（A-001、A-002……），接着最大的往后排；`publish_from_backlog.py` 只认这种编号。第 1 步找到的问法照样记进问题库。
- `related` 和正文的站内链接只链**今天已经上线的页**，不链库存里的别篇，这样每篇都能单独发。
- 主问题必须有能打开的真实出处，不用「推想」当主问题。
- 第 5 步只跑检查（`lint_article.py` 认得库存，会和上线页、库存一起查重），不登记网站地图。
- 并行写一批时：每个子 agent 只写自己那几篇，写完交给另一个复核 agent；台账由主会话一次改。

## 第 7 步：从库存排期上线（每个工作日 1 篇，网站自己发）

- **怎么自己上线**：文件头写了 `publish_on: YYYY-MM-DD` 的页，`build_site.py` 在那天以前一律不生成（页面、列表、网站地图、llms.txt 都没有）。AWS 上的定时任务（WebsiteStack，plan.md 3.2）每个工作日 14:30 UTC 按当天日期重新生成，只上传变了的文件、刷新 CDN、推 IndexNow、确认新页返回 200，运行记录写进 S3 的 `state/runs.jsonl`。
- **所以排期的文章必须合进 main 并部署一次**，云上才拿得到。
- **一次排多少**：一次核对约 4 周（20 篇）排上，每篇上线时离核对最多一个月。剩不到一周时再核对下一批。

一批的做法：

1. `python3 -I .claude/skills/website-article/scripts/publish_from_backlog.py list` 看库存，挑这一批：问法多的、和 CatchLine 卖点近的、话题不扎堆的；价格、语言数这类变得快的少排或排近。
2. **重新核对**（脚本做不了）：每篇的每个 `sources` 重新打开，iOS 设置名、按钮名、价格、语言数逐字核；对不上就在库存里改这一篇。主要答案已经不成立的判「弃」（台账写原因、删文件）。
3. 每篇一条命令登记并排期：`... publish /guides/xxx --zh-title "中文标题" --on next`（`next` = 已排的最后一天之后的下一个工作日；也可以写具体日期）。它挪文件进 `en/`、写 `publish_on`、`updated`、`checked`、`status: approved`，在网站地图总表同栏目最后一行后面加一行（列和总表一样：网址、栏目、类型、问题组、英文标题、中文标题、一句话说明、上级、状态 `草/无`、最后更新；一句话说明用 `description`，超过 20 个词就用主问题）、在问题库第 4 节那组写上网址和日期、把 `verify` 抄进 `docs/marketing/launch-checks.md`、台账写「排期 <日期>」，最后跑检查。网站地图总表还没建好时它会停下。
4. 本地生成看一眼：`build_site.py --out <临时目录> --as-of <某个将来的日子>` 应该多出那天以前排的页（栏目首页、sitemap、llms.txt 里也有），`audit_site.py --site <临时目录>` 0 条。报 `links-rule`（没链别的文章）时，在 `website/content/en/` 里给这篇补一条链向同一天或更早上线的文章，再跑 `lint_article.py`。
5. 提交、推送、开 PR，合进 main 后部署。

## 中文文章

选题、查事实、诚实对比、复核、排期都和英文一样。不一样的只有这些（规矩原文和全部限制：[website-seo.md](../../../docs/marketing/website-seo.md) 第 5.8 节，照模板 [_template.zh.md](../../../website/content/_template.zh.md) 写）：

- **不是翻译英文文章**：从中文读者自己的问法选题。主问题从 [china-channels.md](../../../docs/marketing/china-channels.md) 第 5.2 节挑，编号 `Z-` 加序号；新问法用那一节开头写的百度、360 联想接口找，接着往表里加。
- **先占题**（主会话做）：`backlog/ledger.md` 加一行，网址写 `/zh/<栏目>/<网址名>`；[questions.md](../../../docs/marketing/questions.md) 第 4.1 节加一行 `ZG..` 组，「问题编号」写全这篇用到的 `Z-` 编号。
- **文件**：`website/content/backlog/zh/<栏目>/<网址名>.md`，`lang: zh`。文件里的 `path`、`related`、正文链接**都不写 `/zh`**；只能链到有中文版的页（主要页面都有；中文文章和中文核心词主页要已经上线）。
- **数字**：标题 30 个汉字以内；description 50～75 字；开头答案 80～150 字；每节 150～500 字；全页至少 700 字；常见问题 3～6 条，标题就叫「常见问题」「下一步」。
- **定义**原样加粗一次：「CatchLine 是一款 iPhone App，……」（模板里有）；小框写 `> **适合谁：** …`、`> **不适合：** …`。
- **不写价格；不用广告法禁的绝对词**（最好、最准、第一、唯一……，用户原话只能留在 `primary_question` 和常见问题的问题里，标题和小标题不行）；不提会议机器人，不暗示对方不知道。
- **检查和发布**是同样两个脚本，网址带 `/zh`，不用 `--zh-title`：

  ```bash
  python3 -I .claude/skills/website-article/scripts/lint_article.py website/content/backlog/zh/learn/<新页>.md
  python3 -I .claude/skills/website-article/scripts/publish_from_backlog.py publish /zh/learn/<新页> --on next
  ```

  `--on next` 是最后一篇**中文**之后的下一个工作日。第二篇中文上线起，每篇要链到一篇同一天或更早上线的中文文章（`links-rule`，做法同第 7 步第 4 条）。有对应的中文核心词主页（`/live-translation-app`、`/live-captions-app`、`/meeting-translation`、`/face-to-face-translation`）就链过去。

## 做完说什么

告诉用户：写了哪几篇（标题、网址、回答哪个用户问题、问题出处）、`verify` 里有哪些上线前要核对的说法、排到了哪天、PR 链接。
