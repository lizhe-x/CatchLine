# 负责人待办

这里只放要负责人亲自做的事（要登录你的账号、付款、拍板、找人、上真机）。做完一件打勾，或者告诉 Claude 打勾。Claude 那边的进度看 [plan.md](plan.md)。

2026-12-05 建，按重要程度排。

## 现在就做

- [x] **登记 Google Search Console 和 Bing Webmaster Tools**（2026-12-06 完成：Google 网域验证用 Cloudflare 的 TXT 记录，账号 lizhe.dev@gmail.com，已提交站点地图；Bing 由负责人从 Google 导入）
  1. Google Search Console 用你的 Google 账号登录，添加资源，选「网域」，填 `catchlineapp.com`。
  2. 它会给一串 TXT 验证值，发给 Claude，Claude 加进 Cloudflare 的解析记录，然后你点「验证」。
  3. 验证通过后，在「站点地图」里提交 `https://catchlineapp.com/sitemap.xml`。
  4. Bing Webmaster Tools 登录后选「从 Google Search Console 导入」，一步搞定。
- [x] **App Store 关掉 Mac 和 Vision Pro 的上架**（2026-12-06 Claude 在负责人登录的 Chrome 里关好，刷新确认过）：App Store Connect → CatchLine →「价格与销售范围」→ 取消勾选「Apple 芯片 Mac 上的 iPhone 和 iPad App」和「Apple Vision Pro」。原因：App 要的 App Attest 在 macOS 15、26 上用不了，用户装了会报错；Vision Pro 不做。接口改不了这两项，只能网页上点。
- [x] **推送本机 main 上 3 个没推的提交**（1.0.1 中国区上线那几个）：2026-12-05 负责人同意，Claude 用 PR 合进了 GitHub 的 main。以后在本机切到 main 时，先 `git pull` 一下。
- [ ] **在 DeskFox 公众号发第一篇**：发布版在 `docs/marketing/wechat/ready/`，浏览器打开，复制虚线框里的正文粘贴进编辑器。先确认三件事：号是订阅号还是服务号、有没有认证、主体是不是棱界科技。下载二维码用 [Apple Marketing Tools](https://tools.applemarketingtools.com) 生成。

## 这几天

- [x] **登记百度搜索资源平台**（2026-12-09 完成：站点 www.catchlineapp.com 已验证，中文首页已提交；站点地图额度为 0，没交）
- [x] **App Store Connect 里中国大陆两项「缺信息」**：2026-12-06 负责人定两项都选「否」，Claude 提交，状态 Active（苹果期限 2027-01-31）。

- [ ] **真机测试两个 App 改动**，测过告诉 Claude 再合并：
  - PR #4 App 内邀请评分：iPhone 16（英文）、iPhone 14（中文）各验一次，步骤在 PR 里；
  - PR #21 调试版「录下这次会话」开关：在 iPhone 16 上试一次录制和导出。
- [ ] **核对文章里用到的 App 事实**（没在真机上核过）：字幕模式不读出译文（2.0.1 的面对面模式会在松手后用系统声音读出来）；必须联网；听不到只在耳机里放的声音、听不到同一台 iPhone 上的声音和通话；手机上不存录音文件，导出只有文字；60 种语言里有阿拉伯语、印地语、越南语；按钮名 Start、Settings、Keywords、Stop、Export。哪条不对告诉 Claude。
- [ ] **Reddit**：用本人账号去 r/iphone、r/HardOfHearing、r/expats、r/IWantOut、r/apple 认真回答问题、攒信誉，先不提产品。做法和模板见 `docs/marketing/offsite.md`。
- [ ] **注册社交账号**（2026-12-09 定，照 CouchShip 补齐；名字统一用 `catchlineapp`，步骤、简介、头像封面都在 [social-accounts.md](social-accounts.md)）。你在电脑的 Chrome 里输密码、验证码，其余 Claude 填：
  1. ~~YouTube 品牌频道~~ 2026-12-09 Claude 建好：youtube.com/@catchlineapp，中、英、西三种宣传片已公开（2026-12-10，带旁白的新片），手机号已验证，缩略图已换；
  2. ~~Facebook 主页~~ 2026-12-09 建好：facebook.com/catchlineapp（用户名负责人已保存）；
  3. Instagram、TikTok、X：新注册，先占名字；
  4. Product Hunt：CouchShip 登记表里的 `@zheli` 是不是你的号？是就不用注册；
  5. ~~AlternativeTo：注册后提交 CatchLine。~~ 2026-12-10 已提交，免费排队中。
- [ ] **看首发稿、定哪天发**：[social/](social/README.md)，YouTube 英文版先发。
- [ ] **请真用过的朋友评价**：照实写；最好写一句认识开发者；别集中在同一天；不送东西。美国区页面要美国区账号来评。规矩见 plan.md「评分和评价的规矩」。
- [x] **拿 App Store 的 provider token**（2026-12-06 Claude 拿到 `128959488`，已填进 `build_site.py` 的 `APP_STORE_PT`）：App Store Connect →「App 分析」→ 生成推广链接，链接里 `pt=` 后面那串数字发给 Claude，官网的下载链接要用它来按来源统计。

## 等做视频时

- [ ] **挑示范语音**（2026-12-05 定：不找真人念，用 AI 合成）：Claude 用剧本原句做了 4 段样音（亚马逊语音合成，在我们的 AWS 账号上）。英→中版开会的 Maya 用印度口音女声 Kajal 或 Kiara，面试官用印度口音男声 Arjun，英→西版用美式女声 Ruth。挑好告诉 Claude。
- [ ] **录制日，约 1 小时**：iPhone 16 装调试版（先测过 PR #21 的录制开关），放在 Mac 旁边、接线录屏；Claude 在 Mac 上外放合成语音，手机隔空听、真识别，速度是真的；英→中、英→西各录 5 条。步骤照 `assets/video/recording-day.md`（PR #22），其中「找人录示范语音」那一节不用做了。
- [ ] **找一位西班牙语母语者**：核对视频里的西语字幕和旁白、官网的西语页、App Store 的西语文案。

## 以后

- [ ] **下个版本（2.0.1，带面对面模式）时一起做**（1、2 已在 2026-12-08 随 2.0.1 做完，3 留到之后的版本）：
  1. ~~建 2.0.1 版本后，Claude 用接口补年龄分级的两个新问题：「位置共享」（sharedLocation）和「约会与恋爱」（datingAndRelationships），都填「否」。期限 2027-01-15；那之前提交新版本也要先填。现在 1.0.1 已上线、没有可编辑的版本，接口返回 409 改不了（2026-12-06 试过）。~~ 2026-12-08 已填「否」。
  2. ~~改 App Store 名字、副标题、关键词~~ 2026-12-08 负责人确认、已改（定稿在 keywords.md 第 4 节；中文名称保持 CatchLine）。
  3. 7 种语言的 App Store 文案（PR #25，`tools/asc_listings.py`）：没随 2.0.1 上（还是 1.0.1 的内容，要照第 4 节定稿改、加面对面），跟之后的版本一起上传；西语等母语者核过。
  4. 西语商店名：这套 7 种语言文案里写的是「CatchLine: Subtítulos en vivo」，keywords.md 的草案（第 67 行）是「CatchLine: Traductor en vivo」，上传前统一。2026-12-08 已把文案里「不替你说话」改成「不提示答案；面对面模式会用对方的语言读出你说的话」（PR #53）。
  5. 截图：中文、英文各 5 张（第一张面对面）已拍好，2026-12-09 负责人定稿。当天已传到 2.0.2（随 2.0.2 上架生效）。以后换截图：新版本提交审核前，跑 `tools/store-shots/upload.py <版本号> --apply`。其余语言先显示英文这套，以后再做。
  6. 2.0.1 审核通过（设的是通过后自动上架）当天告诉 Claude：官网和文章的面对面改动在 `promo/f2f-launch` 分支备好，你说「合并上线」就发布。

- [ ] **2.0.3：链接换成 catchlineapp.com**（负责人 2026-12-09 定；中文商店页和中国区用户除外，国内 App 备案填的是 deskfox.cn）。都由 Claude 做：
  1. ~~官网先上线三页：`/support`、`/privacy`、`/fair-use`~~ 2026-12-09 已上线（PR #64），隐私政策和公平使用跟旧网址逐字核对过。
  2. ~~App 里打开隐私政策和公平使用的链接~~ 已改好（PR #65，`AppConfig.legalPages`），模拟器里按中国区、美国区实际点过。
  3. 建好 2.0.3 商店版本后，用接口改 en-US：支持网址、营销网址、隐私政策网址，和介绍末尾的两个链接。zh-Hans 一个都不动。另外 7 种语言上传时，这几个网址照 en-US 带过去，介绍里的链接已经改好。商店页只能按语言填网址：中国区里手机是英文的人看到的是 en-US 商店页，链接会是新网址。
  4. `catchline.deskfox.cn` 上的三页一直保留：2.0.2 及以前的版本和中国区都指向它们。
  5. ~~旧支持页（`web/public/support.html`）「翻译紧跟在下面」两句改成「译文大字在上，原文小字在下」~~ 2026-12-09 已改、已发布。以后只改这几个页面时也一样，只上传改过的文件，不跑 `npm run deploy`：那会把后台还没上线的接口一起发出去。

- [ ] **国区定价复盘（约 2026-12-26，国内推广开始两三周后）**：现在月付 ¥68、年付 ¥398，和美国区持平，先不动（2026-12-05 定）。到时候 Claude 用 App Store Connect 拉国区和美国区的「试用转付费」对比给你看。国区明显偏低、或者很多人试用完就走，就降到月付 ¥48、年付 ¥298、立即开始 ¥298；你点头后 Claude 直接用接口改三个订阅的国区价格，不用发新版本。理由见 `china-channels.md` 第 0 节。
- [ ] **AlternativeTo 加急审核（15 美元，一次性）**：负责人 2026-12-10 定，先免费排队，等推广有了一定成果再决定要不要加急。通常 1～2 个工作日审完，不保证通过。到时候先更新介绍和截图，再到 AlternativeTo 的「My submissions」里加急，付款由负责人自己点。

- [ ] **轮换 Turnstile Secret Key**（2026-12-05 在对话记录里出现过）：Cloudflare → Turnstile →「CatchLine website try-it」→ 轮换，再把新的存进 SSM `/catchline/turnstile-secret`（加 `--overwrite`），不用重新部署。
- [ ] **App 的隐私政策加上网站试用的说明**：草稿在 PR #18 的说明里，改 `web/public/privacy.html` 后从本机发布。官网上已经有单独的「网站隐私说明」页，这件不急。
- [ ] **网页版**：看 `docs/web-version/requirements.md` 第 8 节的 16 条决定。准备做时：申请 Paddle 账号（开发用的沙盒不用审核）、问开户行收美元汇款和结汇要什么材料、找律师问三件事（经营许可证、欧盟代表、结汇）、在 Soniox 控制台签数据处理协议。
