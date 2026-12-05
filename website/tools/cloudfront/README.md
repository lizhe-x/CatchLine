# catchlineapp.com 的 CloudFront 函数

照 CouchShip（PocketPane 仓库 `assets/mockups/website/tools/cloudfront/`）2026-12-05 的版本改的。网站发布只管上传网页，网址怎么跳、响应头写什么，归这里的两个 CloudFront 函数。

| 文件 | CloudFront 里的名字 | 什么时候跑 | 做什么 |
|---|---|---|---|
| [cf-rewrite.js](cf-rewrite.js) | `catchline-website-rewrite` | 请求进来时（viewer-request） | 挡扫描器、www 跳到不带 www、干净网址（`/pricing` → `pricing.html`）、栏目首页补斜杠、其他网址去掉末尾斜杠、`.html` 网址跳到干净网址 |
| [cf-headers.js](cf-headers.js) | `catchline-website-headers` | 响应出去时（viewer-response） | 每个 `.md` 加 `Link: <对应网页>; rel="canonical"` |

- **现状（2026-12-05）**：还没上线。`infra/lib/website-stack.ts`（栈 `CatchlineWebsite`）从这两个文件建函数、挂到分配上，改了这里重新部署那个栈即可（见 [website/README.md](../../README.md)）；不另写上线脚本（CouchShip 的 `publish_functions.sh` 是给手建的分配用的，没搬）。
- 和 CouchShip 比去掉了：`/trust` → `/security` 跳转、`/pair` 跳转、`/.well-known/` 下两个 App 链接文件的 JSON 头、日韩法的语言前缀（西语 `/es` 2026-12-05 加回来了：`/es` 跳 `/es/`）。
- 栏目首页（末尾带斜杠的网址）：`/use-cases/`、`/guides/`、`/guides/troubleshooting/`、`/compare/`、`/learn/`、`/glossary/`。主要页面（`/features`、`/pricing`、`/download`、`/faq`、`/about`）不带斜杠。**加新栏目要同时改这里两个文件、[cf_rules.py](../cf_rules.py) 和 `build_site.py` 的 `SECTION_KEYS`。**

## 挡扫描器

CouchShip 的访问日志里约三分之一是扫描器，在找 `.env`、`.git`、`wp-admin`、`.php` 这类文件，很多还冒充 GPTBot、ClaudeBot。官网是纯静态页面，没有这些文件；函数让这类请求在入口直接回空的 404。

- **只按网址的样子挡**：路径里有以点开头的部分（`/.well-known/` 除外）或 `..`；扩展名是 `.php`、`.env`、`.yml`、`.sql`、`.bak`、`.zip` 这一类；第一级目录是 `api`、`graphql`、`wordpress`、`cgi-bin`、`vendor`、`actuator` 这一类；或者路径里有 `wp-admin`、`wp-content`、`wp-includes`、`wp-json`、`wp-login`。
- **不按页面名里的词挡**，也**不按来访者自称的名字（UA）挡**：真的 AI 爬虫一定要放进来。
- **以后网站要加新类型的文件**（比如 `.json`、`.yml`，或者叫 `api` 的第一级目录），先看这份名单，不然会被挡成 404。

## 改完先测

```bash
node website/tools/cloudfront/test_functions.cjs
```

逐条比对网址规则（含挡扫描器），不碰 AWS。CloudFront 的运行环境和 Node 略有不同，上线前在 CloudFront 控制台的函数测试（DEVELOPMENT 阶段）再试几条。
