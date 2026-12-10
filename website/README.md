# catchlineapp.com

CatchLine 的官网。托管照搬 CouchShip：私有 S3 + CloudFront + ACM 证书，放在 CatchLine 的 AWS 账号（profile `catchline`，us-east-1），解析在 Cloudflare（全部「仅 DNS」，灰色云朵）。对应 [plan.md](../docs/marketing/plan.md) 的 0.4 和 3.2。

| 东西 | 在哪 |
|---|---|
| 页面、文章 | `pages/`、`content/`、`static/` |
| 生成、检查 | `tools/build_site.py`、`tools/audit_site.py`、`tools/indexnow.py` |
| 下载二维码 | `tools/make_qr.py`（要装 segno，生成 `static/qr/app-<en\|zh\|es>.svg`；App Store 链接一变，`build_site.py` 就报错提示重跑） |
| 网址规则（CloudFront 函数） | `tools/cloudfront/`（[README](tools/cloudfront/README.md)） |
| 手动发布 | `deploy.sh` |
| 每日上线 Lambda | `publish/daily_publish.py`，测试 `publish/test_daily_publish.py` |
| 给每日上线打包源文件 | `tools/source_bundle.py`（`deploy.sh` 调用） |
| AWS 资源 | `infra/lib/website-cert-stack.ts`（`CatchlineWebsiteCert`）、`infra/lib/website-stack.ts`（`CatchlineWebsite`） |

## AWS 上有什么

- **`CatchlineWebsiteCert`**：ACM 证书，覆盖 `catchlineapp.com` 和 `www.catchlineapp.com`，DNS 验证。解析不在 Route 53，所以第一次部署会一直等，直到 Cloudflare 里加上验证记录。签发后这个栈不再变。
- **`CatchlineWebsite`**：
  - 网站桶 `catchline-website-<账号>`：私有，只许这个 CloudFront 分配用 OAC 读；
  - CloudFront 分配：域名 `catchlineapp.com`、`www.catchlineapp.com`；http 跳 https；挂两个函数：`catchline-website-rewrite`（请求进来时：www 永久跳到不带 www、干净网址、末尾斜杠、`.html` 跳转、挡扫描器）和 `catchline-website-headers`（响应出去时：给 `.md` 加 canonical 头）；找不到的页（S3 回 403 或 404）一律回网站自己的 `/404.html`，状态码 404；
  - 访问日志桶 `catchline-website-logs-<账号>`，前缀 `cloudfront/`，保存 13 个月（396 天）后自动删；
  - 源文件桶 `catchline-website-src-<账号>`：`source/site-source.tar.gz`（`deploy.sh` 上传的源文件包）、`state/indexnow.json`（IndexNow 已推过什么）、`state/runs.jsonl`（每日上线每次一行）；
  - Lambda `catchline-website-daily-publish` 和 EventBridge 规则：每个工作日 14:30 UTC（美东 9:30，夏令时 10:30）。
- 三个桶都不公开、强制 https、删栈时保留。
- 输出：`DistributionDomainName`、`DistributionId`、`SiteBucketName`、`LogBucketName`、`SourceBucketName`、`DailyPublishFunctionName`。`deploy.sh` 从这里读桶名和分配 ID，不写死。

### 缓存

每个文件上传时带 `Cache-Control`，CloudFront 用托管的 CachingOptimized 策略照着它缓存，并压缩。`deploy.sh` 和 `daily_publish.py` 用同一张表（测试会核对两边一致）：

| 文件 | Cache-Control |
|---|---|
| `.html`、`.md`、`.txt`、`.xml` | `public, max-age=0, s-maxage=86400, must-revalidate`：浏览器每次打开都向 CloudFront 确认有没有新版本（没变只回一个很小的 304），发布后访客刷新或再打开就是新页面（负责人 2026-12-06）；CloudFront 自己缓存一天，每次发布都会清。`audit_site.py --live` 看 `s-maxage`，低于 1 小时算太短 |
| `.css`、`.js` | `public, max-age=86400`（文件名没带版本号，不敢放更长） |
| 图片、图标 | `public, max-age=604800` |

## 部署（只部署这两个新栈）

> **永远不要部署 `CatchlineApp`**，也不要用 `--all` 或 `npm run deploy`：负责人本机 main 上有一个没推的提交改过 `infra/lib/app-stack.ts` 并已部署，这个分支上的 `CatchlineApp` 和线上不一样。下面的命令都带 `--exclusively` 和两个栈名。

按顺序：

1. 登录：`aws sso login --profile catchline`
2. 先看要建什么：

   ```bash
   cd infra
   npx cdk diff CatchlineWebsiteCert CatchlineWebsite --exclusively --profile catchline
   ```

3. 部署：

   ```bash
   npx cdk deploy CatchlineWebsiteCert CatchlineWebsite --exclusively --profile catchline
   ```

   它先建证书，然后停在 `CatchlineWebsiteCert` 等验证。这时去拿验证记录：

   ```bash
   aws acm list-certificates --profile catchline --region us-east-1 \
     --query "CertificateSummaryList[?DomainName=='catchlineapp.com'].CertificateArn" --output text
   aws acm describe-certificate --certificate-arn <上面的 ARN> --profile catchline --region us-east-1 \
     --query "Certificate.DomainValidationOptions[].ResourceRecord"
   ```

   （ACM 控制台里这张证书的页面也列着。）
4. **Cloudflare：加证书验证记录**。类型 **CNAME**，名称形如 `_<一串字符>.catchlineapp.com`（Cloudflare 里只填 `_<一串字符>` 也行），目标形如 `_<另一串>.<xxx>.acm-validations.aws`，代理状态 **仅 DNS**（灰色云朵）。根域名和 www 各有一条；两条完全一样时只加一条。**以后别删**，ACM 续期要用。几分钟内签发，`cdk deploy` 自己往下走，再建 `CatchlineWebsite`（CloudFront 要 5～15 分钟）。
5. **Cloudflare：加网站的两条 CNAME**。`cdk deploy` 结束时打印 `CatchlineWebsite.DistributionDomainName`（形如 `dxxxxxxxxxxxxx.cloudfront.net`），也可以：

   ```bash
   aws cloudformation describe-stacks --stack-name CatchlineWebsite --profile catchline --region us-east-1 \
     --query "Stacks[0].Outputs[?OutputKey=='DistributionDomainName'].OutputValue" --output text
   ```

   | 类型 | 名称 | 目标 | 代理状态 |
   |---|---|---|---|
   | CNAME | `catchlineapp.com`（填 `@`） | `dxxxxxxxxxxxxx.cloudfront.net` | 仅 DNS |
   | CNAME | `www` | `dxxxxxxxxxxxxx.cloudfront.net` | 仅 DNS |

   根域名用 CNAME 没问题：Cloudflare 会自动做 CNAME 展平。一定要灰色云朵：开了代理，证书、跳转和日志都会对不上。
6. 等 `dig +short catchlineapp.com` 有结果后，发布网站：`website/deploy.sh`。DNS 还没生效时第 7、8 步会失败（IndexNow 要先能从域名拿到密钥文件）；那就等生效后再跑一次。
7. 核对：`python3 -I website/tools/audit_site.py --out /tmp/catchline-audit --live`，应该没有任何问题。
8. 试一下每日上线（只对比不上传）：

   ```bash
   aws lambda invoke --function-name catchline-website-daily-publish --profile catchline --region us-east-1 \
     --cli-binary-format raw-in-base64-out --payload '{"dry_run": true}' /tmp/out.json && cat /tmp/out.json
   aws s3 cp s3://catchline-website-src-<账号>/state/runs.jsonl - --profile catchline | tail -1
   ```

   刚发布完应该 `added`、`changed` 都是 0。

## 平时发布

```bash
website/deploy.sh
```

依次：核对 AWS 账号（profile `catchline`，账号 114318828677）→ 从 `CatchlineWebsite` 的输出读桶名、分配 ID → 生成网站 → `audit_site.py`，有任何问题就停、什么都不传 → `aws s3 sync --delete`（按上面的表带好 Content-Type、Cache-Control）→ 清 CloudFront（`/*`，等它完成）→ 打包源文件传给每日上线 → 推 IndexNow → 逐页检查返回 200、不存在的页返回 404。

排期的文章（文件头 `publish_on:`）也要先合进 main 并跑一次 `deploy.sh`，云上才拿得到：每日上线只用 `deploy.sh` 最后一次上传的源文件包。

## 每日上线（plan.md 3.2）

`publish/daily_publish.py`，Lambda `catchline-website-daily-publish`，每个工作日 14:30 UTC：

1. 下载 `source/site-source.tar.gz`；
2. 按美东当天日期跑 `build_site.py --as-of`，`publish_on` 到今天的文章这时出现；
3. 和网站桶对比（S3 ETag 对 MD5），只上传新增和变了的文件；不删任何东西（删除归 `deploy.sh --delete`）；
4. 只刷新变了的路径（桶里的文件名和干净网址都刷；超过 200 个就刷 `/*`），等刷新完成；
5. 新增和变了的页逐个请求线上地址，必须 200（每页最多试 3 次）；
6. `indexnow.py` 推送，记忆存在 `state/indexnow.json`（和 `deploy.sh` 共用）；
7. 成功、失败都往 `state/runs.jsonl` 追加一行。失败时 Lambda 报错，不自动重试，下一个工作日会补上。

手动跑：`--payload '{"as_of": "2026-12-15"}'` 按别的日子生成；`{"dry_run": true}` 只对比不上传。

本地测试（不碰 AWS、不联网）：

```bash
python3 -I website/publish/test_daily_publish.py
```

用本地临时目录模拟「今天上线一篇」：前一天先全量发布，第二天排期的文章出现，只上传那篇和列着它的页，只刷新这些路径，检查新页 200，`runs.jsonl` 每次一行，同一天再跑什么都不变。

## 试用功能（首页「用你自己的声音试一试」）

负责人 2026-12-05 定。访客在首页（英文 `/`、中文 `/zh/`、西语 `/es/`，紧跟在首屏下面，是第二块；首屏 App Store 徽章旁有一个「在网页上试 15 秒」按钮跳到这里，`build_site.py` 的 `try_link()`，和这一块一起由 `try-demo.js` 显示）用自己的声音试最多 15 秒，看实时字幕和翻译。负责人 2026-12-05 定移到首屏下面（原来在「怎么用」下面，1920×873 的屏幕要往下翻两屏多）；原来徽章旁的「每天免费 3 分钟」按钮改成首屏底下那行小字里的链接。

| 东西 | 在哪 |
|---|---|
| 页面上的一块 | `tools/build_site.py` 的 `demo_block()`，首页里的 `{{try_demo}}`；样式在 `static/site.css`（`.try-*`） |
| 浏览器里的逻辑 | `static/try-demo.js`（收音照 `web/src/mic.ts`，连识别服务的协议同 `web/src/captioner.ts`） |
| 接口 | `backend/src/websiteDemo.ts`（逻辑）、`websiteDemoHandler.ts`（Lambda 入口）、`websiteDemoCounter.ts`（DynamoDB 计数） |
| AWS 资源 | `infra/lib/website-demo-stack.ts`（栈 `CatchlineWebsiteDemo`）；设置在 `infra/cdk.json` 的 `catchline:websiteDemo` |
| 测试 | `backend/test/websiteDemo.test.ts`；本地假接口 `tools/fake_demo_api.py` |

**开关**：`build_site.py` 里的 `DEMO_API`（接口地址）和 `TURNSTILE_SITE_KEY`（Turnstile 站点密钥，2026-12-05 已填 `0x4AAAAAAGhkzHX3yvY1htAv`）。两个都填了才出现这一块、才发布 `assets/try-demo.js`；空着时网站和以前一样，`audit_site.py` 照常 0 个问题。站点密钥本来就写在网页里，是公开的；Turnstile 的**密钥**（secret）只放 SSM，不进仓库。

### 流程

点「开始」（中文页要先勾选同意）→ 第一次点时才加载 Turnstile 脚本（`challenges.cloudflare.com`，不打扰模式，只有 Cloudflare 拿不准时才出一个勾选框）→ 浏览器申请麦克风 → 把令牌发给接口 → 接口验令牌、查次数，发一把短时密钥 → 浏览器直接连识别服务（`wss://stt-rt.soniox.com`），音频不经过 AWS → 原文和翻译实时出来，旁边倒数秒数 → 15 秒自动停 → 引导去 App Store（`ct=site-try` / `site-zh-try` / `site-es-try`）。

翻译成：中文页默认中文；西语页默认西班牙语；英文页按浏览器语言，浏览器是英语（或者是列表里没有的语言）时默认中文；访客可以改。

同意说明在点开始之前就能看到：声音发送到美国的语音识别服务处理，CatchLine 不保存音频，最长 15 秒，附「网站隐私说明」链接（`/website-privacy`、`/zh/website-privacy`、`/es/website-privacy`，页脚也有入口）。西语页和英文页一样不用勾选；中文页必须先勾选同意（App 在中国区对跨境处理有单独同意的要求）。

出错时都给人话提示：浏览器不能录音、没麦克风、麦克风被占用、拒绝权限、今天次数用完（个人/全站）、人机验证没过或没完成、网络断开、服务没响应。

### 防刷的几道关

1. **只许官网调用**：Function URL 的 CORS 只放行 `https://catchlineapp.com`，函数里再核对一遍 `Origin`。（挡浏览器里的别的网站；挡不住脚本，所以还有下面几道。）
2. **Cloudflare Turnstile**：每次试用一个令牌，接口到 siteverify 核对：通过、域名是 `catchlineapp.com`、动作是 `try-demo`。令牌只能用一次。验证没过的请求不计次数、不发密钥。
3. **每个 IP 每天 6 次**、**全站每天 600 次**（UTC 日期，零点 UTC 重置）。DynamoDB 表 `catchline-website-demo`，条件更新原子计数，2 天后 TTL 自动删。IP 只存 HMAC（密钥是 Turnstile 的 secret），不存原文，日志里也只有哈希的前 12 位。全站满了会把这个 IP 刚占的那次还回去；发密钥失败两个计数都还回去。
4. **短时密钥本身有上限**：只能用一次，60 秒内不连就作废；它开的那段识别最长 15 秒，到点由识别服务断开。浏览器 15 秒也会自己停，但真正的上限在服务端，改前端也绕不过。长期密钥永远不出 AWS。

### 费用上限

每天最多 600 次 × 15 秒 = **9000 秒 = 150 分钟识别**（栈输出 `DailySpeechCeilingMinutes`）。一个月最多约 75 小时。Soniox 按实际时长计费，具体单价以 Soniox 后台为准。其余（Lambda、DynamoDB 按次、日志）每月几分钱。

### 日志

CloudWatch 日志组 `/aws/lambda/catchline-website-demo`，每个请求一行 JSON：`outcome` 是 `issued`（发了）或 `rejected`（拒了），拒了时 `reason` 说为什么：`origin`、`no_token`、`turnstile`、`hostname`、`action`、`siteverify_error`、`ip_limit`、`site_limit`、`soniox`、`counter` 等。Logs Insights 里按天统计：

```
fields @timestamp, outcome, reason
| filter msg = 'website demo'
| stats count(*) by outcome, reason, bin(1d)
```

接口返回的错误码：`origin_not_allowed`（403）、`bad_request`（400）、`verification_failed`（403）、`verification_unavailable`（503）、`ip_daily_limit`（429）、`site_daily_limit`（429）、`upstream_error`（502）、`internal_error`（500）、`method_not_allowed`（405）。成功返回 `apiKey`、`expiresAt`、`websocketUrl`、`model`、`maxSeconds`、`remainingToday`。

### 上线步骤

1. ~~**负责人：在 Cloudflare 后台建 Turnstile 小组件**~~（2026-12-05 已建：Invisible，域名 catchlineapp.com）。Turnstile → Add widget：名字随意（如 `catchlineapp-try`），Hostname 填 `catchlineapp.com`，Widget Mode 选 **Invisible**（或 Managed；代码里另设了 `appearance: interaction-only`，只在需要时才露面）。建好后有两串：**Site Key**（公开）和 **Secret Key**（保密）。
2. ~~**负责人：把 Site Key 发给 Claude**~~（已填进 `build_site.py`）。Secret Key 不要发。
3. **负责人：把 Secret Key 存进 SSM**（自己在终端里跑，密钥不进仓库、不进聊天）：

   ```bash
   aws ssm put-parameter --profile catchline --region us-east-1 \
     --name /catchline/turnstile-secret --type SecureString --value '<Secret Key>'
   ```

4. ~~**部署接口栈**~~（2026-12-05 已部署，`DemoApiUrl` = `https://ffequpm7hietjjmtei23eo6w3m0anbrt.lambda-url.us-east-1.on.aws/`）（只部署这一个，永远不碰 `CatchlineApp`）：

   ```bash
   cd infra
   npx cdk diff CatchlineWebsiteDemo --exclusively --profile catchline
   npx cdk deploy CatchlineWebsiteDemo --exclusively --profile catchline
   ```

   结束时打印 `CatchlineWebsiteDemo.DemoApiUrl`（形如 `https://xxxx.lambda-url.us-east-1.on.aws/`）。
5. ~~**填配置**~~（`DEMO_API` 已填）：把 `DemoApiUrl` 填进 `build_site.py` 的 `DEMO_API`（站点密钥已填），提 PR 合进 main。
6. **发布网站**：`website/deploy.sh`（同时把新源文件交给每日上线，之后每天自动生成的网站也带这一块）。
7. **核对**：打开 https://catchlineapp.com/ 和 /zh/ 各试一次；看日志里有 `outcome: issued`。

**待办：轮换 Turnstile Secret Key。** 2026-12-05 建小组件时，Secret Key 在 Claude 读 Site Key 的过程中出现在了对话记录里。负责人决定先用这把上线，以后在 Cloudflare → Turnstile → 这个小组件里轮换，再用第 3 步的命令把新的存进 SSM（覆盖要加 `--overwrite`），不用重新部署。

想临时关掉：把 `DEMO_API` 清空再跑 `deploy.sh`（页面上这一块消失）；或者更快：把 `siteDaily` 调成 0 再部署接口栈（页面还在，点了提示今天名额用完）。

### 怎么调次数

改 `infra/cdk.json` 的 `catchline:websiteDemo`：

| 键 | 默认 | 意思 |
|---|---|---|
| `perIpDaily` | 6 | 每个 IP 每天几次 |
| `siteDaily` | 600 | 全站每天几次；每天识别上限 = `siteDaily` × `maxSeconds` |
| `maxSeconds` | 30 | 每次最长几秒（服务端硬上限）；改了同时改 `build_site.py` 的 `DEMO_MAX_SECONDS`（页面文字） |
| `keyExpiresSeconds` | 60 | 密钥多久内必须连上 |

然后 `npx cdk deploy CatchlineWebsiteDemo --exclusively --profile catchline`，几十秒生效，不用重新发布网站。

### App 的支持、隐私政策、公平使用（`/support`、`/privacy`、`/fair-use`）

App（2.0.3 起）和 App Store 会写死这三个地址，**不能改名、不能删**。中英文在同一页，文件在 `pages/en/`，`build_site.py` 的 `APP_PAGES`。

- 隐私政策和公平使用是法律文本，和 `web/public/` 里的那份逐字一致，不一致 `build_site.py` 会停下；要改先问负责人，两份一起改。
- `catchline.deskfox.cn` 上的三页一直保留，不跳转：旧版 App、中文商店页和中国区用户用它们。官网中文页也继续链到旧地址（`links()`），英文、西语链到新地址。
- 备案号是 deskfox.cn 的，不放到 catchlineapp.com。

### 网站隐私说明（`/website-privacy`）

Cloudflare 对 Invisible 模式的条件：网站自己的隐私政策必须引用 Cloudflare 的 [Turnstile Privacy Addendum](https://www.cloudflare.com/turnstile-privacy-policy/)。App 的隐私政策在 catchline.deskfox.cn，由负责人本机发布，所以官网另有一页「网站隐私说明」（`pages/en/website-privacy.html`、`pages/zh/website-privacy.html`、`pages/es/website-privacy.html`，主要页面之一，页脚「公司」一栏有入口，试用区的同意说明链到它）。写了：试用怎么处理声音、Turnstile 及其隐私附录、IP 只存哈希 2 天删除、试用日志约 90 天、中文版单独同意、CloudFront 访问日志 13 个月、本地存储的语言选择、联系方式。**改了试用的次数以外的处理方式（保存什么、存多久、发到哪），要同时改这一页（三种语言）。**

### 响应头和内容安全策略

`CatchlineWebsite` 的 CloudFront 用的是托管的 `SecurityHeadersPolicy`（HSTS、nosniff、`X-Frame-Options: SAMEORIGIN`、`Referrer-Policy`、`X-XSS-Protection`），**没有内容安全策略（CSP）**，也没有 `Permissions-Policy`，网页里也没有 CSP 的 meta。所以 Turnstile 脚本和它的 iframe、识别服务的 WebSocket、接口地址都不用另外放行，麦克风在本站顶层页面默认可用。以后要加 CSP，英文首页 `<head>` 里有一段内联的按语言跳转脚本（`build_site.py` 的 `home_redirect()`），要放行它的 hash；另外至少放行：`script-src https://challenges.cloudflare.com`、`frame-src https://challenges.cloudflare.com`、`connect-src https://*.lambda-url.us-east-1.on.aws wss://stt-rt.soniox.com`，并且 `Permissions-Policy` 不能禁 `microphone`。

### 本地预览（不碰真服务）

```bash
python3 -I website/tools/fake_demo_api.py --scenario ok      # 另开一个终端
CATCHLINE_DEMO_API=http://127.0.0.1:8788/ CATCHLINE_TURNSTILE_SITE_KEY=fake python3 -I website/tools/serve_site.py
```

`fake` 站点密钥跳过 Turnstile；假接口按 `--scenario` 回 `ok`、`ip_limit`、`site_limit`、`verify_fail`、`service`、`drop`（连上 3 秒后断网），`ok` 时假识别服务随收到的音频逐词出一句英文和中文翻译，每次启动只给 3 次（真接口是 6 次）。

后端测试：`npm test -w backend`。
