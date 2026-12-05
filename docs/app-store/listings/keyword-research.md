# 7 种商店语言的关键词调研

2026-12-05 做。**AI 整理，待母语者核对。** 怎么用这些词写进名字、副标题、关键词，见 [README.md](README.md)。

## 来源

1. **Apple 搜索提示接口**（App Store 搜索框里输入时弹出的联想词），能用：
   `https://search.itunes.apple.com/WebObjects/MZSearchHints.woa/wa/hints?clientApplication=Software&term=...`
   - 只带 `country=` 参数时返回空。要带请求头 `X-Apple-Store-Front: <商店号>-<语言号>,29` 才有结果。用到的：美国英语 `143441-1`、美国西语 `143441-28`、墨西哥 `143468-28`、西班牙 `143454-8`、巴西 `143503-15`、日本 `143462-9`、韩国 `143466-13`、法国 `143442-3`、德国 `143443-4`。
   - 原始结果在 [research/](research/)（`hints_<商店>.json`），脚本 `research/fetch_hints.py`，用法 `python3 research/fetch_hints.py jp 字幕 翻訳`。
   - 提示只说明「有人这么搜」，**不给搜索量**。词的先后是 Apple 给的顺序，大致越靠前越常见，但没有官方说明。
2. **iTunes Search API**（`https://itunes.apple.com/search?term=...&country=xx&lang=xx&entity=software`）：看各国搜这些词时排在前面的 App 叫什么、评分数多少。脚本 `research/search_apps.py`。只看名字，没逐个读介绍。
3. 竞品资料以 `docs/marketing/competitors.md` 为准（2026-12-05 核对）。

**没用的**：第三方 ASO 工具（要登录或付费）、搜索量数据。所以下面「强 / 中 / 弱」只是按提示出现的位置和次数估的，不是量。

**排除的词**：提示里出现的别家 App 名和商标（Google、Papago / 파파고、DeepL、Microsoft Teams、Naver / 네이버、AirPods、Captio、Captify 等）一律不用（审核指南 2.3.7）。

---

## es-MX（墨西哥；美国区也收录）

| 候选词 | 出处（提示里看到的完整说法） | 判断 | 用在 |
|---|---|---|---|
| subtítulos en vivo | MX、US 西语：「subtitulos en vivo」；10 多个竞品名就叫「XX: Subtítulos en vivo」 | 强，品类词 | 名字 |
| traductor en tiempo real | MX「traductor en tiempo real」；US 西语「traductor en tiempo real gratis」 | 强 | 副标题 |
| traductor de voz | MX、US 西语都排第一位附近 | 强 | 「voz」进关键词，和副标题的 traductor 拼 |
| voz a texto / audio a texto | MX「voz a texto」「audio a texto gratis」「pasar audio a texto」 | 强 | voz、texto |
| transcribir / transcripción | MX「transcribir audio a texto」「transcripción instantánea」「transcripción para sordos」 | 强 | 都放 |
| traductor inglés español | MX、US 西语都有 | 强（美国西语用户） | inglés |
| intérprete / traductor simultáneo | MX「intérprete: traductor en vivo」「traductor simultaneo」 | 中 | intérprete、simultáneo |
| sordos | ES、MX「transcripción para sordos」 | 中 | sordos |
| reuniones | MX「atter: transcripción reuniones」等 | 中 | reuniones |
| dictado | MX「dictado por voz」 | 弱，意图是语音输入 | 没放（字节不够） |
| traductor de llamadas | US 西语「traductor de llamadas」 | 意图是给本机通话翻译 | **不放**：CatchLine 做不到 |
| entrevista | 提示全是「AI 面试练习 / 答题」类 | 意图不符 | 不放关键词，介绍里写 |

## es-ES（西班牙）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| subtítulos en directo | ES：竞品名「Akoe: subtítulos en directo」「Tolk」「Vocena」等 | 强，西班牙说法 | 名字放不下，名字用 en vivo，副标题放 directo |
| subtítulos en vivo | ES 提示里也有「subtítulos en vivo - captio ai」「caplo: subtítulos en vivo」 | 中 | 名字 |
| traductor de voz en tiempo real | ES「traductor de voz en tiempo real」排第一 | 强 | 副标题 traductor de voz；关键词 tiempo、real |
| transcribir / audio a texto / voz a texto | ES 都有 | 强 | transcribir、texto、audio |
| traductor simultáneo / intérprete | ES「traductor simultáneo gratis」「intérprete de conferencias」 | 中 | 都放 |
| sordos | ES「sordos」「transcripción para sordos」 | 中 | sordos |
| reuniones / inglés | ES 有 | 中 | 都放 |

## pt-BR（巴西）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| legendas ao vivo | BR：10 个竞品名「XX: Legendas ao vivo」 | 强，品类词 | 名字 |
| tradutor de voz / tradutor em tempo real | BR「tradutor de voz grátis」「tradutor em tempo real」 | 强 | 副标题「Tradutor de voz em tempo real」两个都盖住 |
| transcrever / transcrição | BR「transcrever áudio em texto」「transcrição para surdos」 | 强 | 都放 |
| áudio para texto / voz para texto | BR 都有 | 强 | áudio、texto |
| tradutor simultâneo / intérprete | BR「tradutor simultaneo」「intérprete em tempo real」 | 中 | 都放 |
| surdos | BR「app para surdos」「transcrição para surdos」 | 中 | surdos |
| reunião / reuniões | BR「transcrever reuniao」「live translate p/ reuniões」 | 中 | reunião |
| tradutor inglês | BR「tradutor ingles portugues」 | 强 | inglês |
| ditado | BR「ditado de voz」 | 弱 | 没放 |

## ja（日本）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| リアルタイム字幕 | JP：多个竞品名含它 | 强 | 名字 |
| リアルタイム翻訳 / 翻訳 | JP「リアルタイム翻訳」「翻訳 アプリ」 | 强 | 名字（「字幕と翻訳」） |
| 文字起こし | JP「文字起こし」「文字起こしアプリ 無料」「会議 文字起こし」 | 强 | 副标题 |
| 会議 | JP「会議 文字起こし」「会議翻訳」 | 强 | 副标题 |
| 音声翻訳 | JP「音声翻訳 アプリ無料」 | 强 | 副标题 |
| 同時通訳 / 通訳 | JP「同時通訳アプリ」「通訳アプリ 無料」，竞品多用 | 强 | 关键词（待核对，见 README） |
| 音声文字変換 | JP「音声文字変換 無料」「聴覚障害-音声文字変換」 | 强 | 关键词 |
| 難聴 / 聴覚 | JP「難聴 文字起こし」「聴覚障害 文字起こし」 | 中 | 关键词 |
| 英語 / 英会話 | JP「英語 翻訳 音声」「英会話」 | 中（英会话多为学习类） | 关键词 |
| 外国人 | JP 提示多为交友类 | 弱 | 关键词（字节有余才放的） |
| 議事録 | JP「議事録 文字起こし」 | 意图是自动写纪要 | 没放 |
| 面接 | JP 提示全是面试练习 | 意图不符 | 不放 |

## ko（韩国）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| 실시간 자막 | KR「실시간 자막」，竞品「실시간 자막 - captio ai」等 | 强 | 名字 |
| 실시간 번역 / 번역기 | KR「실시간 번역기」「번역기」 | 强 | 名字「번역」；关键词「번역기」 |
| 음성 텍스트 변환 | KR「음성 텍스트변환」「음성 텍스트 변환: 녹취록·회의록·자막」 | 强 | 副标题 |
| 회의 / 회의록 | KR「회의록 ai」「회의 녹음」「회의통역 – 실시간 자막 번역」 | 强 | 副标题「회의」；关键词「회의록」（待核对） |
| 동시통역 / 통역 | KR「동시통역 ai」「실시간 통역」 | 强 | 关键词 |
| 받아쓰기 | KR「음성 받아쓰기」 | 中 | 关键词 |
| 청각장애인 / 난청 | KR「청각장애인」「captify: 청각장애인을 위한 실시간 자막」 | 中 | 关键词 |
| 영어 | KR「영어 번역기」「실시간 영어 번역」 | 强 | 关键词 |
| 외국인 | KR「외국인 통화」「외국인 채팅」 | 弱 | 关键词 |
| 녹음 | KR「녹음 텍스트 변환」 | CatchLine 不录音 | 不放 |
| 음성인식 | KR 有 | 中 | 字节不够，没放 |

## fr-FR（法国）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| sous-titres en direct | FR：竞品「Caplo / Capti / Tolk / Loupe : Sous-titres en direct」 | 强 | 名字放「Sous-titres live」，副标题放「en direct」 |
| traduction live / traducteur vocal | FR「sous-titres : traduction live」「traducteur vocal instantané」 | 强 | 副标题「Traduction vocale en direct」 |
| transcription / transcrire | FR「transcription audio en texte」「transcrire en direct」 | 强 | 都放 |
| voix en texte / audio en texte | FR 都有 | 强 | texte |
| traducteur / traducteur anglais | FR「traducteur anglais français」 | 强 | traducteur、anglais |
| traduction en temps réel | FR「traduction en temps reel」 | 中 | temps、réel |
| interprète / traduction simultanée | FR「interprète en direct」「traduction simultanée」 | 中 | 都放 |
| sourd / malentendant | FR「sourd」「sous-titres sourds en direct」「malentendant」 | 中 | sourd（待核对） |
| réunion | FR「live translate pour réunions」「notes de réunion」 | 中 | réunion |
| dictée | FR 多为听写练习 | 弱 | 没放 |
| entretien | FR 多为汽车保养、面试 AI | 意图不符 | 不放 |

## de-DE（德国）

| 候选词 | 出处 | 判断 | 用在 |
|---|---|---|---|
| live untertitel | DE「live untertitel」「live-untertitel für gehörlose」，竞品多 | 强 | 名字 |
| übersetzer / live übersetzer / echtzeit übersetzer | DE 都在前面 | 强 | 副标题 Übersetzer；关键词 echtzeit |
| sprache zu text | DE「sprache zu text kostenlos」 | 强 | 副标题 |
| transkription / transkribieren | DE 都有 | 强 | 都放 |
| dolmetscher / simultan | DE「dolmetscher」「simultan übersetzer」 | 中 | 都放 |
| diktieren | DE「diktieren kostenlos」 | 弱 | 放了（字节够） |
| meeting / besprechung | DE「meeting ai」「ki-besprechungsnotizen」 | 中 | meeting；besprechung 字节不够 |
| gehörlose / schwerhörig | DE「transkription für gehörlose」；「schwerhörig」只出一条协会 | 中 / 弱 | gehörlose |
| englisch | DE「englisch übersetzer」 | 强 | englisch |
| vorstellungsgespräch | DE 全是面试练习 | 意图不符 | 不放 |
| hörgerät | DE 全是助听器品牌 App | 意图不符、有商标 | 不放 |
