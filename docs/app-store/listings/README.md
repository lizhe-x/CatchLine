# App Store 商店文案：新增 7 种语言

> **2026-12-08**：这套文案没随 2.0.1 上，跟之后的版本一起上传。上传前还要做：介绍和推广文本里正式加一段面对面（照 `docs/marketing/keywords.md` 第 5 节）、更新说明（What's New）、西语名字和 keywords.md 草案（「Traductor en vivo」）统一、截图按 keywords.md 7 种语言各做一套。见 `docs/marketing/owner-todo.md`「下个版本」。

> **所有文案都是 AI 翻译，待母语者核对。** 核对完、负责人确认之前，不要运行 `--apply`。

负责人 2026-12-05 定：下一个版本在 App Store 上补 7 种商店语言。现在线上 1.0.1 只有 en-US 和 zh-Hans。

| 语言 | 文案 | 给人看的版本 |
|---|---|---|
| 西班牙语（墨西哥） | [es-MX.json](es-MX.json) | [es-MX.md](es-MX.md) |
| 西班牙语（西班牙） | [es-ES.json](es-ES.json) | [es-ES.md](es-ES.md) |
| 葡萄牙语（巴西） | [pt-BR.json](pt-BR.json) | [pt-BR.md](pt-BR.md) |
| 日语 | [ja.json](ja.json) | [ja.md](ja.md) |
| 韩语 | [ko.json](ko.json) | [ko.md](ko.md) |
| 法语 | [fr-FR.json](fr-FR.json) | [fr-FR.md](fr-FR.md) |
| 德语 | [de-DE.json](de-DE.json) | [de-DE.md](de-DE.md) |

关键词调研（每种语言的候选词和出处）：[keyword-research.md](keyword-research.md)。原始数据在 [research/](research/)。

## 名字、副标题、关键词一览

| 语言 | 名字 | 副标题 | 关键词 |
|---|---|---|---|
| es-MX | CatchLine: Subtítulos en vivo | Traductor en tiempo real | voz,texto,transcribir,transcripción,traducción,intérprete,simultáneo,reuniones,inglés,sordos |
| es-ES | CatchLine: Subtítulos en vivo | Traductor de voz en directo | tiempo,real,texto,audio,transcribir,traducción,intérprete,simultáneo,reuniones,inglés,sordos |
| pt-BR | CatchLine: Legendas ao vivo | Tradutor de voz em tempo real | transcrever,transcrição,texto,áudio,tradução,intérprete,simultâneo,reunião,inglês,surdos |
| ja | CatchLine: リアルタイム字幕と翻訳 | 会議の文字起こし・音声翻訳 | 同時通訳,通訳,音声文字変換,英語,英会話,難聴,聴覚,外国人,テキスト化 |
| ko | CatchLine: 실시간 자막·번역 | 회의·대화 음성 텍스트 변환 | 동시통역,통역,번역기,받아쓰기,회의록,영어,청각장애인,난청,외국인 |
| fr-FR | CatchLine : Sous-titres live | Traduction vocale en direct | transcription,transcrire,traducteur,texte,réunion,interprète,simultanée,temps,réel,anglais,sourd |
| de-DE | CatchLine: Live-Untertitel | Übersetzer & Sprache zu Text | echtzeit,dolmetscher,simultan,transkription,transkribieren,diktieren,meeting,englisch,gehörlose |

长度都在 Apple 上限内（名字、副标题 30 字符，关键词 100 字节，宣传文本 170 字符，介绍 4000 字符），`python3 tools/asc_listings.py --check` 会逐项检查。

## 为什么选这 7 种

- **es-MX**：美国区除了 en-US，也收录 es-MX 的名字、副标题和关键词，所以它同时管美国的西语搜索和墨西哥、拉美。美国是现在收入来源之一（plan.md「已定的事」）。
- **es-ES**：西班牙用词和墨西哥不一样（「en directo」「móvil」「manos libres」），单独写一份。
- **pt-BR**：巴西市场大，搜索提示里「legendas ao vivo」「tradutor de voz」都有，竞品已经大量本地化。
- **ja、ko**：英语会议、外国人沟通的需求大，「リアルタイム字幕」「실시간 자막」都是现成的品类词。
- **fr-FR、de-DE**：欧洲两个大市场，搜索提示里「sous-titres en direct」「live untertitel」都有成片的竞品。
- App 界面已经支持这 7 种语言，下载后看到的界面和商店页对得上。

**哪些商店收录哪种语言**（凭 Apple 帮助页「App Store 本地化」表的记忆，**这次没重新核实**）：墨西哥区收 es-MX + en-US；西班牙区 es-ES + en-GB；巴西区 pt-BR + en-US；日本区 ja + en-US；韩国区 ko + en-US；法国区 fr-FR + en-GB；德国区 de-DE + en-GB；美国区除 en-US 外还收 es-MX，以及 zh-Hans、fr-FR、ko、pt-BR 等几种。所以美国区的关键词其实是 en-US + es-MX（+ 其他几种）加在一起算的；欧洲几个区的第二语言是 en-GB，我们还没有 en-GB 商店页。

## 每种语言的关键词思路

共同规则：
- 名字放这门语言里最常见的品类词（「实时字幕」那一类），副标题放「翻译 / 语音转文字」那一类；关键词放剩下的，**不重复名字和副标题里已有的词**（Apple 会把三处的词拼起来搜）。
- 关键词用单个词，逗号分隔，逗号前后不留空格，省字节。日语、韩语一个字 3 字节，只能放 30 个字左右。
- **不放别家 App 或商标的名字**（2.3.7）。提示里有 Google、Papago、DeepL、Teams、AirPods 等，全部排除。
- **不放会误导的词**：「给电话翻译」（如西语「traductor de llamadas」）——iOS 不允许听本机通话；「录音」（韩语「녹음」）——CatchLine 不存音频；面试类词（entrevista、面接、면접、Vorstellungsgespräch）——提示里全是「AI 面试答题」，和「只出字幕、不提示答案」相反，只在介绍里写面试场景。
- 定位照 plan.md：开会（尤其远程）、面试、和外国人沟通时听懂；介绍里写明「不提示答案」；2.0.1 起有面对面模式，介绍里写「面对面模式会用对方的语言读出你说的话」（2026-12-08 改，原来写的「不替你说话」不再成立）。

分语言：
- **es-MX**：名字「Subtítulos en vivo」（品类词），副标题「Traductor en tiempo real」（美国西语和墨西哥都是热词）。关键词补「voz / texto」（拼出 traductor de voz、voz a texto）、「transcribir / transcripción」、「inglés」（美国西语用户搜「traductor inglés español」）。
- **es-ES**：西班牙说「subtítulos en directo」，但放进名字超长，所以名字用「en vivo」、副标题用「Traductor de voz en directo」，两处拼起来仍能对上「subtítulos en directo」「traductor de voz」。关键词补「tiempo, real」拼「traductor en tiempo real」。
- **pt-BR**：名字「Legendas ao vivo」，副标题「Tradutor de voz em tempo real」一次盖住两个热词；关键词补转写、áudio/texto、surdos。
- **ja**：名字「リアルタイム字幕と翻訳」盖住两个品类词，副标题「会議の文字起こし・音声翻訳」；关键词放「同時通訳」「音声文字変換」「難聴」「英語」等。
- **ko**：名字「실시간 자막·번역」，副标题「회의·대화 음성 텍스트 변환」；关键词放「동시통역」「번역기」「받아쓰기」「청각장애인」「영어」等。
- **fr-FR**：「Sous-titres en direct」放不进名字，名字用「Sous-titres live」、副标题「Traduction vocale en direct」；关键词补 transcription、traducteur、temps réel、anglais。
- **de-DE**：名字「Live-Untertitel」，副标题「Übersetzer & Sprache zu Text」；关键词补 echtzeit、dolmetscher、transkription、englisch、gehörlose。

## 介绍是怎么写的

照 en-US 1.0.1 的结构和事实：开头一段 → 怎么用 → 为什么选（6 条）→ 适合的场景 → 套餐 → 自动续费说明 → 「iOS 不允许听本机通话」提醒 → 使用条款、隐私政策、合理使用政策三个链接。

和 en-US 不一样的地方（按 plan.md 2026-12-05 的定位改的）：
- en-US 开头是「英文电话听不过来」，新语言的开头换成「会议、面试、和外国人沟通」，电话放在场景列表里，并且写的是「另一部手机开免提」；
- 加了一句「CatchLine 不提示答案；面对面模式会用对方的语言读出你说的话」（2026-12-08 由「只帮你听懂，不替你说话」改来，模式名和 App 里一致：Cara a cara、Frente a frente、対面、대면、Face à face、Gegenüber），面试那条也写明只出字幕；
- 60 种语言举例时把当地语言放在最前面；
- 订阅管理路径写成「设置 > [你的名字] > 订阅」这种说法，不写 iOS 版本相关的菜单名。

没写的：会议里别人看不看得到、要不要拉机器人；任何数字评价或「最好」「第一」；Mac、Vision Pro。

**en-US 的名字「CatchLine: Live Call Captions」把「电话」放在名字里**，和现在「以开会、面试为主」的定位不太一致，也容易让人以为能给本机电话加字幕。这次不改 en-US（不在任务范围内），请负责人决定下个版本要不要一起改。

## 要母语者重点核对的地方

每个 `<locale>.md` 里有「请母语者重点核对」一节，列了该语言的具体疑点。共同要看的：

1. **名字和副标题是否自然**，尤其 es-ES 名字用「en vivo」、fr-FR 名字用「live」，都是为了塞进 30 字符做的让步。
2. **关键词有没有用错意思或带来错的用户**：「同時通訳」「동시통역」（CatchLine 出的是翻译字幕，不出语音）、韩语「회의록」（我们不做会议纪要）、法语「sourd」（也会搜到 sourdough）。
3. **订阅说明的法律措辞**：自动续费、24 小时前取消、扣款时机，要和当地 App Store 上常见说法一致；「设置 > [名字] > 订阅」对照当地语言 iOS 18 的实际菜单名；「Apple 账户」在 iOS 18 各语言里的叫法。
4. **「合理使用 / fair use」的译法**（uso razonable、uso justo、フェアユース、공정 사용、usage raisonnable、faire Nutzung），要和隐私政策、合理使用页面以后的译法一致。
5. **称呼**：西语、葡语、法语用你 / 您的选择（西语用 tú，葡语用 você，法语用 vous），德语用 du，日语です・ます，韩语합니다/해요 混用（场景列表用了「이럴 때 좋아요」）。
6. 「iOS 不允许 App 听同一台 iPhone 上的电话」这句的意思不能变弱。

## 截图

**先沿用英文截图。** 新加的商店语言如果不上传截图，App Store 会显示主语言（en-US）的截图。本地化截图以后再做，做的时候字幕里最好出现当地语言。

## 上线规则

- **新增的商店语言只能跟着新版本提交。** 版本级的介绍、关键词、宣传文本要挂在一个可编辑的新版本上（PREPARE_FOR_SUBMISSION 等状态）；App 级的名字、副标题也只能在新版本那份可编辑的 App 信息上改。线上 1.0.1 的状态是 READY_FOR_DISTRIBUTION，脚本会拒绝写。
- **名字和副标题的改动会经过 App 审核**，随版本一起审；关键词、介绍也一样。只有宣传文本以后可以不发版直接改（对已经上线的语言）。
- **「新内容」（whatsNew）**：更新版本提交时每种语言都要有。JSON 里现在没写，因为下个版本改了什么还没定。定了以后在每个 JSON 里加 `"whatsNew": "..."`，脚本会一起写；或者在 App Store Connect 里手填。
- 营销网址、支持网址、隐私政策网址：JSON 里没写，脚本从同一版本的 en-US 复制。如果 plan.md 2.7（营销网址改成 catchlineapp.com）先做了，会自动跟上。

## 上传脚本

`tools/asc_listings.py`，通过 `~/.appstoreconnect/asc` 调接口，仓库里不放密钥。

```bash
# 离线检查长度、重复词，并从 JSON 重新生成 .md（改了 JSON 后都跑一下）
python3 tools/asc_listings.py --check

# 查新版本的 id（建好下个版本之后）
~/.appstoreconnect/asc "/v1/apps/6821463028/appStoreVersions?limit=5"

# 演练（默认）：只发 GET，打印每种语言每个字段「现在 → 要改成」的完整内容
python3 tools/asc_listings.py <版本id>
python3 tools/asc_listings.py <版本id> --locales ja,ko --brief   # 只看部分语言、长文本截断

# 负责人确认后才真的写
python3 tools/asc_listings.py <版本id> --apply
```

它做的事：
1. 检查版本是可编辑状态，否则退出；
2. 找到这个 App 唯一一份可编辑的 App 信息（新版本建好后才会有），找不到或不止一份就退出（可用 `--app-info-id` 指定）；
3. 读现有的 App 级和版本级本地化：已有的语言只改有变化的字段（PATCH），没有的语言新建（POST）；
4. 不加 `--apply` 只打印计划；加了才写，遇到第一个错误就停（之前的请求已生效，会提示）。

JSON 里的 `status`、`reviewNotes` 只给人看，不上传。
