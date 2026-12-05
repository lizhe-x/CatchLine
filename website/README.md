# catchlineapp.com

CatchLine 的官网。托管照搬 CouchShip：私有 S3 + CloudFront + ACM 证书，放在 CatchLine 的 AWS 账号（profile `catchline`，us-east-1），解析在 Cloudflare（全部「仅 DNS」，灰色云朵）。对应 [plan.md](../docs/marketing/plan.md) 的 0.4 和 3.2。

| 东西 | 在哪 |
|---|---|
| 页面、文章 | `pages/`、`content/`、`static/` |
| 生成、检查 | `tools/build_site.py`、`tools/audit_site.py`、`tools/indexnow.py` |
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
| `.html`、`.md`、`.txt`、`.xml` | `public, max-age=3600`（`audit_site.py --live` 认为低于 1 小时算太短；每次发布都会清 CloudFront） |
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
