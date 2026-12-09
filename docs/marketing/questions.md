# CatchLine 问题库：用户想要实时字幕、通话字幕、翻译时会怎么问

> 2026-12-05 建，对应 [plan.md](plan.md) 2.1。方法照搬 CouchShip（PocketPane 仓库）的 `docs/website-seo.md` 第 6 节和 `docs/website-questions.md`。写文章怎么用这份，见 skill `.claude/skills/website-article/SKILL.md` 第 1、2 步。
>
> - **英文问法 511 条，每条都有真实出处**，没有「推想」：
>   - Google 联想词 390 条：用 `find_questions.py` 拿 30 个种子词各拼 6 种问句前缀去查（`suggestqueries.google.com`，2026-12-05，美国英文），原样保留，出处是带种子词的联想接口网址，结果会随时间和地区变；明显无关的（OtterBox 手机壳、Instagram 配文、电视字幕、关掉实时字幕等）去掉了。
>   - Google「People also ask」33 条、「相关搜索」30 条：10 个种子问题，用浏览器正常打开搜索结果页读的（`hl=en&gl=us`，没登录）。
>   - 竞品 App Store 评论 49 条：Apple 公开的评论 RSS，美区，每个 App 最新 100 条，读了 15 个竞品，挑出说出需求或痛点的，引用原话（类型记 `need`）。
>   - ChatGPT 追问 9 条：在 chatgpt.com 未登录状态问了 4 个种子问题加 1 个品牌问题，记下它反问用户的话（类型记 `ask`）。
> - **没做到的来源**：
>   - **Reddit**：这台机器上的网页搜索、网页读取和两种浏览器工具都拒绝打开 reddit.com（安全限制），一条也没采到。要补就请负责人自己在 r/deaf、r/HardOfHearing、r/languagelearning、r/expats、r/iphone 搜第 6 节的种子词，或者换一台能打开的机器。
>   - **Perplexity**：未登录时提问只回「Sign up and repeat your request」，没有采到追问。没登录，也没绕过。
> - 每条都归进一个**问题组**（第 4 节），一组对应一页；组里其他问法当那页的小标题、FAQ 或正文里的说法。
> - 第 5 节是 AI 推荐的**基线测试题**（50 题 + 6 个品牌问法），plan.md 5.1 用。

---

## 1. 站在谁的角度：谁 × 在哪 × 用什么 × 要做什么 × 担心什么

找问法时把下面几列交叉组合，每个组合问一遍「这个人会怎么问」。第 6 节记了哪些组合已经有真实问法、哪些还缺。

- **谁**：听力下降的人（年纪大了、戴助听器、人工耳蜗）；聋人和重听的人；他们的家人（给父母装、替孩子找）；英语不是母语、在英语国家生活工作的人；出国看病、办事、旅行的人；留学生；跨国团队里开会的人；给父母打电话、父母用另一种语言的人；需要记笔记的学生和职场人。
- **在哪**：打电话（座机、另一台手机开免提、公司桌机）；开会（线下会议室、Zoom / Teams 外放）；看病、药房、医院；银行、房东、学校、客服电话；课堂、讲座、教堂和宗教活动；家庭聚会、餐厅、嘈杂的地方；旅行途中、出租车上。
- **用什么**：iPhone（不同型号，有没有 Apple Intelligence）、iPad、Mac、Apple Watch、AirPods、助听器；iPhone 自带的实时字幕、电话实时翻译、翻译 App；Google 翻译、Microsoft Translator、Otter、Live Transcribe、Rogervoice、InnoCaption 等 App；安卓手机（对照）。
- **要做什么**：给电话加字幕；听懂另一种语言的电话；面对面对话时看字幕或译文；开会、听课时跟上；事后导出文字；让人名、术语认得准；锁屏后继续；在嘈杂环境里用；和聋人交流。
- **担心什么**：要不要钱、免费额度够不够；准不准、口音和语速；延迟多大；能不能离线；隐私、录音会不会被存；要不要注册、交多少个人信息；我的 iPhone 型号支不支持；支不支持我的语言；会不会在关键时刻掉链子（看病、紧急情况）。

## 2. 类型、优先级和每条怎么记

| 类型 | 意思 | 写成 |
|---|---|---|
| how | 怎么做 | 编号步骤 |
| can | 能不能、支不支持、哪些机型 | 第一句答能或不能，再说条件 |
| best | 有哪些、哪个最好 | 清单加对比表，各自适合谁 |
| alt / vs | 替代品、A 和 B 比 | 对比表加结论，对方长处照写 |
| what | 是什么 | 定义句加例子 |
| fix | 出错了 | 症状 → 原因 → 修法 |
| cost | 钱、免费额度 | 第一句给答案，再说条件 |
| safe | 安不安全、隐私 | 第一句直接答，再说原因 |
| need | App Store 评论里的心声（抱怨、愿望），不是问句 | 当页面要回应的痛点，原话不上页面标题 |
| ask | AI 回答时反问用户的问题 | 当页面要先分清的情况，常变成小标题 |

优先级：**P0** 直接表示要找实时字幕 / 通话字幕 / 通话翻译 App 的问题、清单和对比问题（「best」「vs」「alternative」）、iPhone 自带功能能不能做到的问题，先写；**P1** 具体场景、功能、教程、排错；**P2** 边缘问题（安卓、手表、助听器选购）。

```
| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
| E-001 | best live caption app for iphone | best | [Google 联想](https://suggestqueries.google.com/...) | G01 |
```

- 编号 `E-` 加三位数字，只增不改。新问法接着最大的编号往后排，放进对应组的表格末尾；没有合适的组就在第 4 节新开一组。
- 出处必须是能打开的链接，或写清楚怎么问到的（AI 追问）。没有出处的「推想」可以另开一节记，但**不能当文章的主问题**。
- 评论（`need`）引用原话，较长的截取第一句；非英文评论翻成英文时注明「translated from …」。

---

## 3. 问法（按问题组）

### G01 What is the best live caption app for iPhone?

页面类型：对比，`/compare/best-live-caption-apps-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-001 | What is the best Live Caption app for iPhone? | best | [Google People also ask](https://www.google.com/search?q=iphone+live+captions+phone+calls&hl=en&gl=us) | G01 |
| E-002 | What is the best app for live captions? | best | [Google People also ask](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G01 |
| E-003 | What is the best live caption app? | best | [Google People also ask](https://www.google.com/search?q=otter+ai+alternative+live+captions&hl=en&gl=us) | G01 |
| E-004 | best live caption app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+captions+iphone) | G01 |
| E-005 | best app for live captions | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+ios+live+captions) | G01 |

### G02 How do I get captions on phone calls on my iPhone?

页面类型：教程，`/guides/caption-phone-calls-on-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-006 | How do I turn on call captions? | how | [Google People also ask](https://www.google.com/search?q=how+to+caption+phone+calls+on+iphone&hl=en&gl=us) | G02 |
| E-007 | How to caption phone calls on iphone 13 pro max | how | [Google 相关搜索](https://www.google.com/search?q=how+to+caption+phone+calls+on+iphone&hl=en&gl=us) | G02 |
| E-008 | Very helpful but not exact — used this app for the first time for an important phone call | need | [App Store 评论：Live Transcribe，4★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G02 |
| E-009 | caption phone calls iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G02 |
| E-010 | caption phone calls app | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G02 |
| E-011 | live caption phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G02 |
| E-012 | how to caption phone calls on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+caption+phone+calls) | G02 |
| E-013 | how to caption phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+caption+phone+calls) | G02 |

### G03 Can iPhone Live Captions caption phone calls?

页面类型：问答，`/learn/can-catchline-caption-calls-on-same-iphone`，P0（2026-12-05 改：这一页用品牌问法 E-526 当标题，同时回答「iPhone 能不能给电话加字幕」）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-014 | live captions iphone phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G03 |
| E-015 | how to get captions on phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+caption+phone+calls) | G03 |
| E-016 | how to put captions on phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+caption+phone+calls) | G03 |
| E-017 | live transcribe phone calls iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G03 |
| E-018 | can iphone live transcribe phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+transcribe+iphone) | G03 |
| E-019 | iphone live captions phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G03 |
| E-020 | iPhone Live transcribe phone call | can | [Google 相关搜索](https://www.google.com/search?q=how+to+caption+phone+calls+on+iphone&hl=en&gl=us) | G03 |
| E-021 | Can I use Live Caption for phone calls? | can | [Google People also ask](https://www.google.com/search?q=iphone+live+captions+phone+calls&hl=en&gl=us) | G03 |
| E-022 | Iphone live captions phone calls iphone 11 | can | [Google 相关搜索](https://www.google.com/search?q=iphone+live+captions+phone+calls&hl=en&gl=us) | G03 |
| E-023 | Do you mean a regular call through your iPhone speaker, or someone else talking on their phone on speaker that your iPhone should caption? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：What is the best iPhone app for live captions of phone calls on speaker and in-person conversations?） | G03 |
| E-024 | live caption phone calls iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G03 |
| E-025 | can iphone caption phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+caption+phone+calls) | G03 |
| E-026 | can iphone closed caption phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+caption+phone+calls) | G03 |
| E-526 | Can CatchLine caption phone calls on iPhone? | can | 品牌问法 B-5（本文件 5.2）：2026-12-05 基线测试里 Copilot 和 Google AI 模式答成「开免提就行」，没讲清要在另一台设备上（[geo-tracking.md 第 1 轮](geo-tracking.md)，PR #11）；用户这样问的旁证见 E-023 | G03 |

### G04 iPhone Live Captions vs a caption app: which do I need?

页面类型：对比，`/compare/catchline-vs-iphone-live-captions`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-027 | live captions iphone | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G04 |
| E-028 | how to get live captions iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G04 |
| E-029 | how to use live captions iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G04 |
| E-030 | how to enable live captions iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G04 |
| E-031 | how to live caption on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G04 |
| E-032 | how to put live captions on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G04 |
| E-033 | does iphone have live caption | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+captions+iphone) | G04 |
| E-034 | how to use captions on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+captions+iphone) | G04 |
| E-035 | how to get captions on iphone videos | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+captions+iphone) | G04 |
| E-036 | what is live captions iphone | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+captions+iphone) | G04 |
| E-037 | ios live captions | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G04 |
| E-038 | ios live captions language | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G04 |
| E-039 | iphone live captions | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G04 |
| E-040 | apple live captions | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G04 |
| E-041 | how to use iphone live captions | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-042 | how to use apple live captions | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-043 | how to turn on iphone live captions | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-044 | how does iphone live captions work | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-045 | how does apple live captions work | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-046 | how to turn on live captions ios | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+ios+live+captions) | G04 |
| E-047 | does ios have live captions | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+ios+live+captions) | G04 |
| E-048 | what is iphone live captions | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+ios+live+captions) | G04 |
| E-049 | what is apple live captions | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+ios+live+captions) | G04 |
| E-050 | how do i turn on live captions | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+ios+live+captions) | G04 |
| E-051 | How to activate captions on iPhone? | how | [Google People also ask](https://www.google.com/search?q=how+to+caption+phone+calls+on+iphone&hl=en&gl=us) | G04 |
| E-052 | What's the difference between Live Caption and live transcribe? | what | [Google People also ask](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G04 |
| E-053 | live captions iphone 11 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G04 |
| E-054 | live captions iphone 14 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G04 |
| E-055 | live captions iphone 16 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G04 |

### G05 Why are Live Captions not working on my iPhone?

页面类型：排错，`/troubleshooting/iphone-live-captions-not-working`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-056 | live captions iphone not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G05 |
| E-057 | live captions iphone not showing | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G05 |
| E-058 | ios live captions not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G05 |
| E-059 | live captions not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+not+working) | G05 |
| E-060 | live captions not working on iphone | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+not+working) | G05 |
| E-061 | live captions not working on ipad | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+not+working) | G05 |
| E-062 | how to fix live caption not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+not+working) | G05 |
| E-063 | why closed captions not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+live+captions+not+working) | G05 |
| E-064 | why closed captioning not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+live+captions+not+working) | G05 |
| E-065 | why is live captions not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+live+captions+not+working) | G05 |
| E-066 | why my live caption not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+live+captions+not+working) | G05 |
| E-067 | why is closed captioning not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+captions+not+working) | G05 |
| E-600 | live captions facetime not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+facetime) | G05 |
| E-601 | live caption facetime language | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+facetime) | G05 |
| E-602 | live captions facetime iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+facetime) | G05 |

### G06 Can iPhone Live Captions translate?

页面类型：问答，`/learn/can-iphone-live-captions-translate`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-068 | live captions iphone translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G06 |
| E-069 | how to translate live captions iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G06 |
| E-070 | can live caption translate iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+captions+iphone) | G06 |
| E-071 | ios live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G06 |
| E-072 | apple live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G06 |
| E-073 | iphone live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G06 |
| E-074 | can iphone live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+ios+live+captions) | G06 |
| E-075 | can apple live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+ios+live+captions) | G06 |
| E-076 | iPhone Live Caption translate | can | [Google 相关搜索](https://www.google.com/search?q=iphone+live+captions+phone+calls&hl=en&gl=us) | G06 |
| E-512 | live captions translation iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+with+translation) | G06 |
| E-513 | can live caption translate iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+captions+with+translation) | G06 |
| E-514 | iphone live caption and translate | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+captions+vs) | G06 |
| E-515 | live subtitles with translation | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+with+translation) | G06 |

### G07 How do I translate a phone call in real time on iPhone?

页面类型：教程，`/guides/translate-phone-call-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-077 | How to translate a phone call in real-time on iPhone? | how | [Google People also ask](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G07 |
| E-078 | Is it possible to translate a phone call? | can | [Google People also ask](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G07 |
| E-079 | translate phone call real-time iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G07 |
| E-080 | translate phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G07 |
| E-081 | translate phone calls in real time iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G07 |
| E-082 | how to translate phone calls on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-083 | how to translate phone calls in real time iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-084 | how to translate phone call ios 26 | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-085 | how to translate a call on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-086 | translate during phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G07 |
| E-087 | auto translate phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G07 |
| E-088 | how to translate phone call iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+phone+call+iphone) | G07 |
| E-089 | how to translate phone calls in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-090 | how to translate phone call | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-091 | how to translate phone calls live | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-092 | how to translate a call | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G07 |
| E-093 | how to translate a phone call | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G07 |

### G08 Which iPhones have Live Translation for phone calls?

页面类型：对比，`/compare/catchline-vs-iphone-live-translation`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-094 | can apple translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G08 |
| E-095 | can iphone translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G08 |
| E-096 | can iphone translate phone calls in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G08 |
| E-097 | can you translate phone calls on iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G08 |
| E-098 | does iphone translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G08 |
| E-099 | will live translate phone calls without | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G08 |
| E-100 | live translate phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G08 |
| E-101 | live translate iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G08 |
| E-102 | live translate iphone 17 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G08 |
| E-103 | live translate iphone 15 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G08 |
| E-104 | live translate iphone 14 pro max | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G08 |
| E-105 | how to live translate iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-106 | how to live translate iphone 17 | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-107 | how to use live translate iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-108 | how to activate live translate iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-109 | how to do live translate iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-110 | how to live translate on iphone call | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G08 |
| E-111 | live translation iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-112 | live translation iphone 17 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-113 | live translation iphone 14 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-114 | live translation iphone 15 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-115 | live translation iphone 18 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-116 | live translation iphone 17 pro max | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-117 | live translation iphone in person | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-118 | live translation iphone 18 pro | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-119 | live translation iphone 13 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-120 | live translation iphone 16 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+iphone) | G08 |
| E-121 | how to live translation iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-122 | how to use live translation iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-123 | how to enable live translation iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-124 | how to activate live translation iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-125 | how to use live translation iphone 17 pro max | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-126 | how to use live translation iphone 17 pro | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-127 | how to do live translation iphone 17 | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G08 |
| E-128 | can live translation work on iphone 15 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G08 |
| E-129 | can live translation work on iphone 13 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G08 |
| E-130 | ios live translation | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G08 |
| E-131 | is live translation on iphone 14 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-132 | is live translation on iphone 15 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-133 | is live translation on iphone 13 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-134 | is live translation on iphone 14 pro | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-135 | is live translation on iphone 12 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-136 | where is live translation iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-137 | is live translation on iphone 14 pro max | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-138 | is live translation on iphone 11 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-139 | is live translation on iphone 16 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-140 | is live translation available on iphone 14 | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+iphone) | G08 |
| E-141 | iphone live translation phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-142 | ios live translation phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-143 | can iphone live translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-144 | ios 26 live translation phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-145 | iphone live translation call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-146 | live translation during phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-147 | live translate phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G08 |
| E-148 | how to live translate phone call iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+iphone+live+translation+phone+call) | G08 |
| E-149 | Can I use live translation on a phone call? | can | [Google People also ask](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G08 |
| E-150 | Can iPhone auto translate calls? | can | [Google People also ask](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G08 |

### G09 What is the best app to translate phone calls?

页面类型：对比，`/compare/best-phone-call-translation-apps`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-151 | translate phone call | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-152 | translate phone call real-time free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-153 | translate phone call real time | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-154 | translate phone call real time free online | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-155 | can i translate a phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-156 | is there an app that translates phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G09 |
| E-157 | can google translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G09 |
| E-158 | can you translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G09 |
| E-159 | will translate regular phone calls without | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G09 |
| E-160 | best app to translate phone calls | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+phone+call) | G09 |
| E-161 | best way to translate phone calls | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+phone+call) | G09 |
| E-162 | translate phone call ios | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G09 |
| E-163 | iphone real time translation phone call | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+live+translation+phone+call) | G09 |
| E-164 | What is the best phone call translator app? | best | [Google People also ask](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G09 |
| E-165 | Free app to translate phone calls in real time | cost | [Google 相关搜索](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G09 |
| E-166 | App to translate phone calls in real time iphone | best | [Google 相关搜索](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G09 |
| E-167 | Best free app to translate phone calls in real time | best | [Google 相关搜索](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G09 |
| E-168 | Phone call translator app free | cost | [Google 相关搜索](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G09 |
| E-169 | What languages do you want to translate? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：Is there an app that translates a phone call in real time on iPhone?） | G09 |
| E-170 | Do you want to translate regular phone calls to someone's phone number, where both people hear the translation automatically? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：Is there an app that translates a phone call in real time on iPhone?） | G09 |
| E-580 | best phone call translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=phone%20call%20translator%20app) | G09 |
| E-581 | phone call translator app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=phone%20call%20translator%20app) | G09 |
| E-582 | real time phone call translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=phone%20call%20translator%20app) | G09 |
| E-583 | is there a phone call translation app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is%20phone%20call%20translator%20app) | G09 |
| E-584 | best call translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best%20phone%20call%20translator%20app) | G09 |

### G10 What is the best real-time translation app for iPhone?

页面类型：对比，`/compare/best-real-time-translation-apps-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-171 | best live translate iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G10 |
| E-172 | best live translate app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G10 |
| E-173 | best live translation iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-174 | best live translation ios | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-175 | best live translation app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-176 | best live translation app iphone reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-177 | best live translation app for iphone free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-178 | best live translation app ios | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-179 | real time translation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-180 | real time translation app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-181 | real time translation app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-182 | real time translation apple | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-183 | real time translation app voice to text | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-184 | real time translation app free iphone | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G10 |
| E-185 | how to use real time translation apple | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+real+time+translation+app) | G10 |
| E-186 | real time translation app reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+real+time+translation+app) | G10 |
| E-187 | what is the best real time translation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+real+time+translation+app) | G10 |
| E-188 | is there a real time translation app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+real+time+translation+app) | G10 |
| E-189 | is there a real time translation app for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+real+time+translation+app) | G10 |
| E-190 | best real time translation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-191 | best real time translation app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-192 | best real time translation app reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-193 | best real time translation app free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-194 | best real time translation app for japanese | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-195 | best real time translation app for china | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-196 | best real time translator app ios | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G10 |
| E-197 | does the iphone have a language translator | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G10 |
| E-198 | is there a translation app for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G10 |
| E-199 | does iphone have a translator | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G10 |
| E-200 | how does translate work on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+translation+iphone) | G10 |
| E-201 | best real time translation iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-202 | best real time translation app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-203 | best live voice translation app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G10 |
| E-204 | real time translation subtitles app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+subtitles+app) | G10 |
| E-205 | can you translate in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G10 |
| E-206 | how to translate in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G10 |
| E-207 | how real time translation works | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+translate+meeting+in+real+time) | G10 |
| E-208 | what is real time translation | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+meeting+in+real+time) | G10 |
| E-209 | Is there a translation app that works in real time? | can | [Google People also ask](https://www.google.com/search?q=translate+doctor+appointment+app+real+time&hl=en&gl=us) | G10 |

### G11 Is there an app that translates a conversation as people talk?

页面类型：场景，`/use-cases/translate-face-to-face-conversation`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-210 | best live translation conversation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-211 | best real time translator app for conversations | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G11 |
| E-212 | translate conversation app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-213 | translate conversation app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-214 | translate conversation apple | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-215 | translate talking app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-216 | conversation translator app reddit | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-217 | conversation translator app iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G11 |
| E-218 | how to use apple translate conversation | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+conversation+app) | G11 |
| E-219 | how to translate conversation | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+conversation+app) | G11 |
| E-220 | app to translate live conversation | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+conversation+app) | G11 |
| E-221 | app that can translate conversation | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+conversation+app) | G11 |
| E-222 | is there an app that can translate someone talking | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+conversation+app) | G11 |
| E-223 | best translate conversation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-224 | best conversation translator app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-225 | best conversation translator app reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-226 | best conversation translator app free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-227 | best talk translate app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-228 | best ai conversation translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-229 | best voice conversation translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G11 |
| E-230 | how to put google translate into conversation mode | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+google+translate+conversation+mode) | G11 |
| E-231 | does google translate have conversation mode | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+google+translate+conversation+mode) | G11 |
| E-232 | Is there a real-time chat translator available? | can | [Google People also ask](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-233 | Can iTranslate a live conversation? | can | [Google People also ask](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-234 | How do you Translate an entire conversation? | how | [Google People also ask](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-235 | What is the best translation device for conversations? | best | [Google People also ask](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-236 | Real time translation app for conversations iphone | can | [Google 相关搜索](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-237 | Real time translation app for conversations free | cost | [Google 相关搜索](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-238 | Best translation app for live conversation | best | [Google 相关搜索](https://www.google.com/search?q=real+time+translation+app+for+conversations&hl=en&gl=us) | G11 |
| E-239 | Only works one language at a time; for 2 people to converse one has to say everything and then I have to switch (translated from Portuguese) | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G11 |

### G12 How does Google Translate conversation mode work, and what are the alternatives?

页面类型：对比，`/compare/catchline-vs-google-translate`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-240 | translate app conversation mode | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G12 |
| E-241 | google translate conversation mode | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-242 | google translate conversation mode pc | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-243 | google translate conversation mode free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-244 | google translate conversation mode web | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-245 | google translate conversation mode on laptop | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-246 | google translate conversation mode not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-247 | google translate conversation mode iphone | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-248 | google translate conversation mode android | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-249 | google translate conversation mode app | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-250 | google translate conversation mode offline | vs | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=google+translate+conversation+mode) | G12 |
| E-251 | how to use google translate conversation mode | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+google+translate+conversation+mode) | G12 |
| E-252 | how to turn on google translate conversation mode | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+google+translate+conversation+mode) | G12 |
| E-253 | how does google translate conversation mode work | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+google+translate+conversation+mode) | G12 |
| E-254 | how do i use google translate conversation mode | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+google+translate+conversation+mode) | G12 |
| E-255 | what is google translate conversation mode | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+google+translate+conversation+mode) | G12 |
| E-256 | how do i use google translate in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+meeting+in+real+time) | G12 |
| E-257 | how to use google translate real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+meeting+in+real+time) | G12 |

### G13 Microsoft Translator conversation mode stopped working: what now?

页面类型：对比，`/compare/catchline-vs-microsoft-translator`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-258 | "Cannot start a conversation" — that makes this entire app useless to me | need | [App Store 评论：Microsoft Translator，1★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G13 |
| E-259 | Why is this no longer working to broadcast conversations during meetings? | need | [App Store 评论：Microsoft Translator，1★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G13 |

### G14 Is Google Live Transcribe available for iPhone?

页面类型：问答，`/learn/google-live-transcribe-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-260 | live transcribe iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G14 |
| E-261 | live transcribe iphone free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G14 |
| E-262 | live transcribe iphone app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G14 |
| E-263 | live transcribe iphone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G14 |
| E-264 | can you get live transcribe on an iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+transcribe+iphone) | G14 |
| E-265 | is google live transcribe available for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+transcribe+iphone) | G14 |
| E-266 | how do you use live transcribe | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+live+transcribe+iphone) | G14 |
| E-267 | is live transcribe free on iphone | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcribe+iphone) | G14 |
| E-268 | is live transcribe available on iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcribe+iphone) | G14 |
| E-269 | is live transcribe for ios free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcribe+iphone) | G14 |
| E-270 | is there a live transcribe for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcribe+iphone) | G14 |
| E-271 | what is live transcribe | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcribe+iphone) | G14 |
| E-272 | best live transcribe for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G14 |
| E-273 | best live transcribe app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G14 |
| E-274 | best live transcribe app for iphone free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G14 |
| E-275 | best live transcribe app ios | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G14 |
| E-276 | live transcribe use | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G14 |
| E-277 | live transcribe app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-278 | live transcribe app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-279 | live transcribe app for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-280 | live transcribe apple | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-281 | live transcribe app cost | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-282 | live transcribe app review | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G14 |
| E-283 | how to use live transcribe app | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcription+app) | G14 |
| E-284 | is live transcribe app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcription+app) | G14 |
| E-285 | is live transcribe app free for iphone | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcription+app) | G14 |
| E-286 | what is live transcribe app used for | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcription+app) | G14 |
| E-287 | Is there a Live Transcribe app for people with hearing loss? | can | [Google People also ask](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G14 |
| E-288 | Best Live Transcribe app for deaf | best | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G14 |
| E-289 | Can an iPhone do live transcription? | can | [Google People also ask](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G14 |
| E-290 | Does Live Transcribe work with phone calls? | can | [Google People also ask](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G14 |
| E-291 | Live transcribe for iphone free download | cost | [Google 相关搜索](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G14 |
| E-292 | Live Transcribe & notification | can | [Google 相关搜索](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G14 |
| E-293 | This is NOT free from Apple customers — Only free for Android users | need | [App Store 评论：Live Transcribe，1★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G14 |
| E-294 | how to live transcribe on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G14 |

### G15 Can iPhone transcribe a phone call?

页面类型：问答，`/learn/transcribe-phone-call-iphone`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-295 | transcribe phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G15 |
| E-296 | transcribe a call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G15 |
| E-297 | transcribe phone call ios | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G15 |
| E-298 | how to transcribe phone call iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+phone+call+iphone) | G15 |
| E-299 | how to record phone call iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+phone+call+iphone) | G15 |
| E-300 | can iphone transcribe phone call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+transcribe+phone+call+iphone) | G15 |
| E-301 | can you transcribe a phone call iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+transcribe+phone+call+iphone) | G15 |
| E-302 | can iphone transcribe phone calls in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+transcribe+phone+call+iphone) | G15 |
| E-303 | how to record and transcribe a call on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+transcribe+phone+call+iphone) | G15 |
| E-304 | can iphone record phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+transcribe+phone+call+iphone) | G15 |
| E-305 | how to transcribe with iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcribe+iphone) | G15 |
| E-306 | Can I get a transcript of a phone call on my iPhone? | can | [Google People also ask](https://www.google.com/search?q=how+to+caption+phone+calls+on+iphone&hl=en&gl=us) | G15 |
| E-307 | Is there an app that transcribes phone calls in real-time? | can | [Google People also ask](https://www.google.com/search?q=app+to+translate+phone+calls+in+real+time&hl=en&gl=us) | G15 |
| E-308 | How do I transcribe a phone call on my iPhone? | how | [Google People also ask](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G15 |
| E-309 | Is there an app that transcribes your phone calls? | can | [Google People also ask](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G15 |
| E-310 | Great record of phone calls — I use this to make sure companies follow through on what we have talked about on the phone | need | [App Store 评论：Otter，5★](https://apps.apple.com/us/app/id1276437113?see-all=reviews) | G15 |
| E-311 | how to record phone call iphone 16 | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+phone+call+iphone) | G15 |
| E-603 | does iphone have call transcripts | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+iphone+call+transcript) | G15 |
| E-604 | how to record a phone call on iphone with transcript | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+record+phone+call+iphone+transcript) | G15 |
| E-605 | iphone call transcription without announcement | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+call+transcript) | G15 |
| E-606 | iphone call transcript live | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+call+transcript) | G15 |
| E-607 | how to get call transcript iphone without recording | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+iphone+call+transcript) | G15 |
| E-608 | iphone call transcript language | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+call+transcript) | G15 |
| E-609 | iphone call transcription not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=iphone+call+transcript) | G15 |

### G16 What is the best speech to text app for conversations on iPhone?

页面类型：对比，`/compare/best-speech-to-text-apps-iphone`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-312 | transcribe a conversation iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+phone+call+iphone) | G16 |
| E-313 | live transcription iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G16 |
| E-314 | speech to text app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-315 | speech to text app iphone free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-316 | voice to text app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-317 | speech to text for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-318 | voice to text app iphone free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-319 | speech to text for iphone free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G16 |
| E-320 | how to use speech to text iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+speech+to+text+app+iphone) | G16 |
| E-321 | best speech to text app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+speech+to+text+app+iphone) | G16 |
| E-322 | best free speech to text app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+speech+to+text+app+iphone) | G16 |
| E-323 | best speech to text app iphone reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+speech+to+text+app+iphone) | G16 |
| E-324 | is there a speech to text app for iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+speech+to+text+app+iphone) | G16 |
| E-325 | best speech to text app iphone free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-326 | best speech to text for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-327 | best talk to text app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-328 | best voice to text app apple | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-329 | best speech to text for apple | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-330 | best voice to text app for iphone free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-331 | best voice to text note taking app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+speech+to+text+app+iphone) | G16 |
| E-332 | live transcription apps | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G16 |
| E-333 | is there a transcription app | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcription+app) | G16 |
| E-334 | what is live transcription | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcription+app) | G16 |
| E-335 | best live transcription app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G16 |
| E-336 | best live transcription app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G16 |
| E-337 | best live transcription app free | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G16 |
| E-338 | best live transcription app reddit | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G16 |

### G17 What are the best apps for hard of hearing people on iPhone?

页面类型：场景，`/use-cases/hard-of-hearing-conversations`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-339 | iphone app for deaf people | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=app+for+deaf+people+iphone) | G17 |
| E-340 | apps for hard of hearing on iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=app+for+deaf+people+iphone) | G17 |
| E-341 | hard of hearing apps | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G17 |
| E-342 | hard of hearing app iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G17 |
| E-343 | hard of hearing transcription app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G17 |
| E-344 | best hard of hearing apps | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G17 |
| E-345 | is there an app for hearing impaired | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+hard+of+hearing+app) | G17 |
| E-346 | apps for deaf and hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+hard+of+hearing+app) | G17 |
| E-347 | hard of hearing app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+hard+of+hearing+app) | G17 |
| E-348 | what is the best hearing app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why+hard+of+hearing+app) | G17 |
| E-349 | is there an app for hard of hearing | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+hard+of+hearing+app) | G17 |
| E-350 | best transcription app for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-351 | best iphone apps for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-352 | best apple phone for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-353 | best free app for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-354 | best apps for deaf and hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-355 | best speech to text app for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G17 |
| E-356 | speech to text app iphone for deaf | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+app+iphone) | G17 |
| E-357 | live transcription app for hearing impaired | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G17 |
| E-358 | best live transcription app for hearing impaired | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G17 |
| E-359 | best live transcription app for deaf | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G17 |
| E-360 | Captioning apps for hearing impaired | best | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G17 |
| E-361 | Best app for hearing impaired | best | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G17 |
| E-362 | Is there a live transcribe app specifically for deaf people? | can | [Google People also ask](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G17 |
| E-363 | This is the best caption app for deaf and hard of hearing individuals! | need | [App Store 评论：Otter，5★](https://apps.apple.com/us/app/id1276437113?see-all=reviews) | G17 |
| E-364 | What iPhone do you have? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：I'm hard of hearing. What app can caption conversations around me on my iPhone?） | G17 |

### G18 How can people with hearing loss caption phone calls (captioned telephone)?

页面类型：问答，`/learn/captioned-phone-calls-hearing-loss`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-365 | caption phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G18 |
| E-366 | phone caption calls for deaf | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G18 |
| E-367 | captioning telephone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G18 |
| E-368 | closed caption phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G18 |
| E-369 | what is caption calling | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+caption+phone+calls) | G18 |
| E-370 | closed captioning for phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+caption+phone+calls) | G18 |
| E-371 | hard of hearing phone app | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G18 |
| E-372 | best phone caption app for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G18 |
| E-373 | hearing impaired phone calls | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hearing+loss+phone+calls) | G18 |
| E-374 | phones for hearing loss | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+hearing+loss+phone+calls) | G18 |
| E-375 | What is the best caption phone for hearing impaired people? | best | [Google People also ask](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G18 |
| E-376 | What is the best call app for people with deafness? | best | [Google People also ask](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G18 |
| E-377 | You have to give callers a new number to call — This service doesn't work with your existing phone number | need | [App Store 评论：Rogervoice，1★](https://apps.apple.com/us/app/id1033113354?see-all=reviews) | G18 |
| E-378 | Not free — To get captions with callers who don't have app I am required to subscribe to a plan that costs | need | [App Store 评论：Rogervoice，1★](https://apps.apple.com/us/app/id1033113354?see-all=reviews) | G18 |
| E-379 | Good calls — Just wish Rogervoice don't cost minutes | need | [App Store 评论：Rogervoice，5★](https://apps.apple.com/us/app/id1033113354?see-all=reviews) | G18 |
| E-380 | I can now make phone calls to set up appointments with confidence and without having to warn people about my bad hearing | need | [App Store 评论：InnoCaption，5★](https://apps.apple.com/us/app/id1333988644?see-all=reviews) | G18 |
| E-561 | how do captioned phones work | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20captioned%20phone) | G18 |
| E-562 | are caption phones free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is%20captioned%20phone) | G18 |
| E-563 | why are caption phones illegal | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=why%20captioned%20phone) | G18 |
| E-564 | captioned telephone service providers | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=captioned%20telephone) | G18 |
| E-565 | free captioned telephone | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=free%20captioned%20phone) | G18 |
| E-566 | captioned phones for the deaf | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=captioned%20phone) | G18 |
| E-567 | captioned telephone uk | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=captioned%20telephone) | G18 |

### G19 Hearing aids and phone calls: can captions help?

页面类型：问答，`/learn/hearing-aids-phone-call-captions`，P2

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-381 | hearing aids phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hearing+loss+phone+calls) | G19 |
| E-382 | best hearing aids for phone calls | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hearing+loss+phone+calls) | G19 |
| E-383 | Hearing volume through the hearing aid drops when transcribing is on | need | [App Store 评论：Live Transcribe，3★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G19 |
| E-384 | best apple airpods for hard of hearing | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+hard+of+hearing+app) | G19 |

### G20 How do I translate a meeting in real time?

页面类型：场景，`/use-cases/meeting-live-translation`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-385 | translate meeting in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-386 | translate meeting in real time free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-387 | how to translate meetings in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+meeting+in+real+time) | G20 |
| E-388 | Where do you need live translation: in-person meetings, online meetings, regular phone calls, or both? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：English is not my first language. Is there an iPhone app that shows live subtitles with a translation during meetings and phone calls?） | G20 |
| E-389 | translate google meet in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-390 | can teams translate meetings in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-391 | can google meet translate in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-392 | how to translate zoom meeting in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-393 | can zoom translate a meeting in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+meeting+in+real+time) | G20 |
| E-394 | how to translate teams meeting in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+meeting+in+real+time) | G20 |
| E-395 | does google meet translate in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+meeting+in+real+time) | G20 |

### G21 Is there a live caption app for in-person meetings?

页面类型：场景，`/use-cases/in-person-meeting-captions`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-396 | What is the best app to record and transcribe in-person meetings? | best | [Google People also ask](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G21 |
| E-397 | Live captions for in person meetings app free | cost | [Google 相关搜索](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G21 |
| E-398 | Live captions for in person meetings app iphone | best | [Google 相关搜索](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G21 |
| E-399 | Best live captions for in person meetings app | best | [Google 相关搜索](https://www.google.com/search?q=live+captions+for+in+person+meetings+app&hl=en&gl=us) | G21 |

### G22 How do I caption or translate a lecture in real time?

页面类型：场景，`/use-cases/lecture-captions-translation`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-400 | how to translate a lecture in real time | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+lecture+in+real+time) | G22 |
| E-401 | how to transcribe a lecture | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+lecture+in+real+time) | G22 |
| E-402 | app to transcribe lectures | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+transcribe+lecture+in+real+time) | G22 |
| E-403 | Used this app to translate for someone who didn't speak the language during a talk in church | need | [App Store 评论：Microsoft Translator，3★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G22 |
| E-523 | lecture translation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+lecture+app) | G22 |

### G23 What is a good Otter alternative for live captions?

页面类型：对比，`/compare/catchline-vs-otter`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-404 | otter alternatives | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+alternative) | G23 |
| E-405 | otter alternatives reddit | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+alternative) | G23 |
| E-406 | alternative otter ai | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+alternative) | G23 |
| E-407 | best otter alternative | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+otter+alternative) | G23 |
| E-408 | best otter ai alternatives | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+otter+alternative) | G23 |
| E-409 | best free otter ai alternative | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+otter+alternative) | G23 |
| E-410 | alternatives to otter.ai | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+otter+alternative) | G23 |
| E-411 | Is there anything better than Otter AI? | can | [Google People also ask](https://www.google.com/search?q=otter+ai+alternative+live+captions&hl=en&gl=us) | G23 |
| E-412 | Otter ai alternative live captions free | alt | [Google 相关搜索](https://www.google.com/search?q=otter+ai+alternative+live+captions&hl=en&gl=us) | G23 |
| E-620 | does otter ai do translation | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+ai+translation) | G23 |
| E-621 | can otter ai translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+otter+ai+translation) | G23 |
| E-622 | otter ai live captions | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+ai+live+captions) | G23 |
| E-623 | otter ai live translation | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter+ai+translation) | G23 |
| E-624 | is otter ai free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+otter+ai+free) | G23 |
| E-625 | how many minutes is otter ai free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+is+otter+ai+free) | G23 |

### G24 Is there an app that helps non-native English speakers understand phone calls?

页面类型：场景，`/use-cases/phone-calls-in-english-non-native`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-413 | Is there an app that translates phone calls in real time? | can | [Google People also ask](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G24 |
| E-414 | Free app for non native english speakers to understand phone calls | cost | [Google 相关搜索](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G24 |
| E-415 | App for non native english speakers to understand phone calls iphone | best | [Google 相关搜索](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G24 |
| E-416 | Best app for non native english speakers to understand phone calls | best | [Google 相关搜索](https://www.google.com/search?q=app+for+non+native+english+speakers+to+understand+phone+calls&hl=en&gl=us) | G24 |
| E-417 | A great tool for doctor appointment — I have several specialists with heavy accents | need | [App Store 评论：Rogervoice，5★](https://apps.apple.com/us/app/id1033113354?see-all=reviews) | G24 |
| E-418 | very helpful for hearing loss or even a second-language person | need | [App Store 评论：InnoCaption，5★](https://apps.apple.com/us/app/id1333988644?see-all=reviews) | G24 |
| E-419 | What is your native language? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：English is not my first language. Is there an iPhone app that shows live subtitles with a translation during meetings and phone calls?） | G24 |
| E-420 | Do you want to use only your iPhone, or can you also use a computer? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：English is not my first language. Is there an iPhone app that shows live subtitles with a translation during meetings and phone calls?） | G24 |

### G25 Is there an app to translate at a doctor appointment?

页面类型：场景，`/use-cases/doctor-bank-landlord-abroad`，P1（2026-12-05 扩成出国看病、租房、银行办事）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-421 | Is there a medical translation app? | can | [Google People also ask](https://www.google.com/search?q=translate+doctor+appointment+app+real+time&hl=en&gl=us) | G25 |
| E-422 | Translate doctor appointment app real time iphone | can | [Google 相关搜索](https://www.google.com/search?q=translate+doctor+appointment+app+real+time&hl=en&gl=us) | G25 |
| E-423 | Translate doctor appointment app real time free | cost | [Google 相关搜索](https://www.google.com/search?q=translate+doctor+appointment+app+real+time&hl=en&gl=us) | G25 |
| E-424 | Medical Translator app free | cost | [Google 相关搜索](https://www.google.com/search?q=translate+doctor+appointment+app+real+time&hl=en&gl=us) | G25 |
| E-425 | I desperately needed this app to help me with doctor appointments and even at movie theaters and church services | need | [App Store 评论：Live Transcribe，5★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G25 |
| E-426 | don't count on using this at a hospital where you don't speak the language | need | [App Store 评论：Google Translate，1★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G25 |
| E-427 | Impressive medical diagnosis translate on real time | need | [App Store 评论：Microsoft Translator，5★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G25 |
| E-539 | going to the doctor in another country | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=doctor+in+another+country) | G25 |
| E-540 | can you see a doctor in another country | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+doctor+in+another+country) | G25 |
| E-541 | how to rent an apartment abroad | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+renting+apartment+abroad) | G25 |
| E-542 | how to open bank account in foreign country | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+open+bank+account+abroad) | G25 |

### G26 Is there an app that shows real-time subtitles for real life?

页面类型：功能，`/features/live-captions-and-translation`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-428 | live captions for in person conversations | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=captions+for+in+person+conversation) | G26 |
| E-429 | real time subtitles app | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+subtitles+app) | G26 |
| E-430 | real time captioning app | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+subtitles+app) | G26 |
| E-431 | real time captioning app free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+subtitles+app) | G26 |
| E-432 | real time closed captioning app | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+subtitles+app) | G26 |
| E-433 | what is real time captioning | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+real+time+subtitles+app) | G26 |

### G27 Captions stop, lag or show the wrong language: how to fix

页面类型：排错，`/troubleshooting/captions-stop-or-lag`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-434 | Stops recording after a few seconds so I can't catch whole sentences | need | [App Store 评论：Google Translate，1★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G27 |
| E-435 | This app doesn't work ever — it just sits there on listening | need | [App Store 评论：Google Translate，1★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G27 |
| E-436 | Live translation fail — I'm only getting a transcript of the target language without getting a translation to English | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G27 |
| E-437 | Short Listening — The app quits listening while I'm speaking | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G27 |
| E-438 | The microphone shuts off during the conversation constantly so you miss all the words people are saying | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G27 |

### G28 Is there a free live caption app for iPhone?

页面类型：问答，`/learn/free-live-caption-apps-iphone`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-439 | What is the best free app for live captions? | best | [Google People also ask](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G28 |
| E-440 | Best speech to text app for hearing impaired free | best | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G28 |
| E-441 | Free apps for hearing impaired | cost | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G28 |
| E-442 | Best speech to text app for hearing impaired free iPhone | best | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G28 |
| E-443 | Is there a free Live Transcribe app for iPhone? | cost | [Google People also ask](https://www.google.com/search?q=live+transcribe+for+iphone&hl=en&gl=us) | G28 |
| E-444 | Subscriptions Layered on Subscriptions — you must purchase a yearly or monthly subscription, and then you are charged hourly on top of it | need | [App Store 评论：Live Transcribe，2★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G28 |
| E-445 | For my deaf daughter — You should try to make it free or a bit cheaper | need | [App Store 评论：Live Transcribe，5★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G28 |
| E-446 | Way too expensive — I thought getting the yearly subscription will have unlimited use but there is a time limit per month | need | [App Store 评论：Live Transcribe，3★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G28 |
| E-447 | Affordable? — How can deaf people afford this? | need | [App Store 评论：Live Transcribe，3★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G28 |
| E-448 | Why should the deaf pay for this software whereas the hearing can hear for free? | need | [App Store 评论：Live Transcribe，1★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G28 |
| E-449 | Good transcription only until you reach your "free" limit | need | [App Store 评论：Otter，1★](https://apps.apple.com/us/app/id1276437113?see-all=reviews) | G28 |
| E-450 | Cannot test — transcription limit on free sub, so can't test features | need | [App Store 评论：Otter，2★](https://apps.apple.com/us/app/id1276437113?see-all=reviews) | G28 |

### G29 Do live caption and translation apps work offline?

页面类型：问答，`/learn/live-captions-offline`，P2

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-451 | best offline conversation translator app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G29 |
| E-452 | Unavailable offline — Doesn't seem to work offline | need | [App Store 评论：Google Translate，3★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G29 |
| E-453 | Microsoft removed the ability to download languages for offline use | need | [App Store 评论：Microsoft Translator，1★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G29 |
| E-555 | is there a translation app that works without internet | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translation+app+without+internet) | G29 |
| E-556 | best offline translator app for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+offline+translator+app) | G29 |
| E-557 | is there an offline translator app for iphone free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+offline+translator+app) | G29 |
| E-558 | how to use apple translate offline | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+offline+translator+app) | G29 |
| E-559 | spanish english translator app no internet | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=spanish+english+translator+app) | G29 |

### G30 How do I save or export live captions and transcripts?

页面类型：功能，`/features/export-transcripts`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-454 | how to save live captions on iphone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+captions+iphone) | G30 |
| E-455 | Holds your data hostage — can't get [my file] unless I pay for it | need | [App Store 评论：Otter，1★](https://apps.apple.com/us/app/id1276437113?see-all=reviews) | G30 |
| E-456 | i want review words that i translate, add option to export them | need | [App Store 评论：Google Translate，4★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G30 |
| E-457 | Transcripts lost with update?! | need | [App Store 评论：Microsoft Translator，1★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G30 |

### G31 How do I get better captions for accents, names and jargon?

页面类型：功能，`/features/custom-vocabulary`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-458 | Helps With Accents — I have a high frequency hearing loss and women's voices are difficult for me | need | [App Store 评论：Live Transcribe，5★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G31 |
| E-459 | The inability to provide extra context for a more accurate translation is the biggest reason for the rating | need | [App Store 评论：Google Translate，2★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G31 |
| E-640 | add words to improve transcription accuracy | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=improve%20transcription%20accuracy)（2026-12-06） | G31 |
| E-641 | how to improve transcription accuracy | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=improve%20transcription%20accuracy)（2026-12-06） | G31 |
| E-642 | otter ai custom vocabulary | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=otter%20custom%20vocabulary)（2026-12-06） | G31 |
| E-643 | custom vocabulary app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=custom%20vocabulary)（2026-12-06） | G31 |

### G32 Do live captions keep running when the screen locks?

页面类型：功能，`/features/screen-lock-captions`，P2

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-460 | Screen turns off — During live translation the screen just times out as if it's not running | need | [App Store 评论：Microsoft Translator，1★](https://apps.apple.com/us/app/id1018949559?see-all=reviews) | G32 |

### G33 Do caption apps work in noisy rooms and group conversations?

页面类型：问答，`/learn/captions-noisy-room-group`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-461 | in a crowded room, it has a tendency to also transcribe nearby conversations | need | [App Store 评论：Live Transcribe，3★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G33 |
| E-462 | Excellent for family gatherings — loud restaurants and religious services where several speakers had parts | need | [App Store 评论：Live Transcribe，5★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G33 |
| E-463 | I am not deaf, I struggle with conversations in crowds and/or background noise | need | [App Store 评论：Live Transcribe，5★](https://apps.apple.com/us/app/id1471473738?see-all=reviews) | G33 |
| E-464 | Conversation Following — Does not work correctly in group settings | need | [App Store 评论：Google Translate，1★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G33 |
| E-626 | speech to text background noise | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=speech+to+text+background+noise) | G33 |
| E-627 | live transcribe multiple speakers | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+multiple+speakers) | G33 |
| E-628 | trouble hearing conversations in noisy places | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=trouble+hearing+in+noisy) | G33 |
| E-629 | hard to hear conversation with background noise | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+to+hear+conversations+in+noisy) | G33 |
| E-630 | how to hear better in background noise | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+hear+better+in+noisy) | G33 |
| E-631 | transcribe multiple speakers | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=transcribe+multiple+speakers) | G33 |

### G34 Which languages do live caption and translation apps support?

页面类型：问答，`/learn/live-translation-languages`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-465 | Where is Farsi?? | need | [App Store 评论：Google Translate，1★](https://apps.apple.com/us/app/id414706506?see-all=reviews) | G34 |
| E-466 | Limited languages — Very limited languages | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G34 |
| E-467 | Why don't you have Hebrew as an option? | need | [App Store 评论：Apple Translate，3★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G34 |
| E-468 | Almost perfect — Really awesome app, and helpful… if conversation is in English | need | [App Store 评论：InnoCaption，4★](https://apps.apple.com/us/app/id1333988644?see-all=reviews) | G34 |
| E-644 | live translation app languages | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translation%20app%20languages)（2026-12-06） | G34 |
| E-645 | live translate languages iphone | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live%20translate%20languages)（2026-12-06） | G34 |
| E-646 | live translate languages apple | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live%20translate%20languages)（2026-12-06） | G34 |
| E-647 | apple translate app languages | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translation%20app%20languages)（2026-12-06） | G34 |
| E-648 | translation app all languages | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translation%20app%20languages)（2026-12-06） | G34 |
| E-649 | best translator app for indian languages | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best%20translation%20app%20languages)（2026-12-06） | G34 |

### G35 Can AirPods translate conversations and phone calls?

页面类型：问答，`/learn/airpods-live-translation-vs-caption-app`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-469 | can airpods translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G35 |
| E-470 | will airpods translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G35 |
| E-471 | real time translation apple airpods | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G35 |
| E-472 | real time translation app for earbuds | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G35 |
| E-473 | best real time translator app for earbuds | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G35 |
| E-474 | live translate iphone airpods | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcribe+iphone) | G35 |
| E-475 | how to live translate iphone airpods | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G35 |
| E-476 | how to use live translate iphone airpods | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+transcribe+iphone) | G35 |
| E-477 | how to use live translation iphone airpods | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+live+translation+iphone) | G35 |
| E-478 | best live translation earbuds for iphone | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+translation+iphone) | G35 |
| E-479 | Waste of money — I bought AirPods for this feature | need | [App Store 评论：Apple Translate，1★](https://apps.apple.com/us/app/id1514844618?see-all=reviews) | G35 |
| E-560 | can airpods translate spanish to english in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+spanish+to+english+real+time) | G35 |

### G36 How do I translate phone calls on Android or Samsung?

页面类型：问答，`/learn/translate-calls-android`，P2

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-480 | live caption phone calls android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=caption+phone+calls) | G36 |
| E-481 | translate phone call real time android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+phone+call) | G36 |
| E-482 | does samsung translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G36 |
| E-483 | real time translation app android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G36 |
| E-484 | real time translation app free for android | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=real+time+translation+app) | G36 |
| E-485 | is there a real time translation app for android | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+real+time+translation+app) | G36 |
| E-486 | best real time translation app android | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+real+time+translation+app) | G36 |
| E-487 | hard of hearing app for android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=hard+of+hearing+app) | G36 |
| E-488 | conversation translator app for android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+conversation+app) | G36 |
| E-489 | best conversation translator app for android | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+conversation+app) | G36 |
| E-490 | live transcribe app for android | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G36 |
| E-491 | what is live transcribe app on android | what | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcription+app) | G36 |
| E-492 | best live transcription app for android | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G36 |
| E-493 | how to translate phone calls samsung | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G36 |
| E-494 | how to translate phone call s24 ultra | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+phone+call) | G36 |
| E-495 | can pixel translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G36 |

### G37 Is there an app to communicate with a deaf person?

页面类型：场景，`/use-cases/talk-with-deaf-person`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-496 | iphone app for deaf person | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=app+for+deaf+people+iphone) | G37 |
| E-497 | is there an app to communicate with a deaf person | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=app+for+deaf+people+iphone) | G37 |
| E-498 | Talk to deaf app free | cost | [Google 相关搜索](https://www.google.com/search?q=best+live+caption+app+for+hard+of+hearing&hl=en&gl=us) | G37 |
| E-568 | how to communicate with a deaf person without sign language | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20communicate%20with%20a%20deaf%20person) | G37 |
| E-569 | what app can i use to communicate with a deaf person | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can%20how%20to%20communicate%20with%20a%20deaf%20person) | G37 |
| E-570 | best app to communicate with a deaf person | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best%20how%20to%20communicate%20with%20a%20deaf%20person) | G37 |
| E-571 | how to communicate with a deaf person without an interpreter | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20communicate%20with%20a%20deaf%20person) | G37 |
| E-572 | how to communicate with a deaf person over the phone | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20communicate%20with%20a%20deaf%20person) | G37 |
| E-573 | how to talk with a deaf person | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20communicate%20with%20a%20deaf%20person) | G37 |

### G38 Can WhatsApp or FaceTime calls be translated or captioned?

页面类型：问答，`/learn/translate-whatsapp-facetime-calls`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-499 | live captions iphone facetime | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+iphone) | G38 |
| E-500 | can whatsapp translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G38 |
| E-501 | can gemini translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+phone+call) | G38 |
| E-502 | does whatsapp translate phone calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+translate+phone+call) | G38 |
| E-585 | can whatsapp translate calls | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can%20whatsapp%20call%20translate) | G38 |
| E-586 | can whatsapp translate video call | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can%20whatsapp%20call%20translate) | G38 |
| E-587 | best whatsapp video call translator | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best%20whatsapp%20call%20translate) | G38 |
| E-588 | does facetime have live captions | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can%20facetime%20live%20captions) | G38 |
| E-589 | facetime live captions translate | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=facetime%20live%20captions) | G38 |
| E-590 | how to get captions on facetime | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how%20to%20facetime%20live%20captions) | G38 |

### G39 Is a live transcription app safe and private?

页面类型：问答，`/learn/live-caption-app-privacy`，P1

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-503 | is live transcribe app safe | safe | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+transcription+app) | G39 |
| E-504 | Too much identity required — upon signing up and asking for my partial SS # I bailed | need | [App Store 评论：InnoCaption，1★](https://apps.apple.com/us/app/id1333988644?see-all=reviews) | G39 |
| E-505 | Privacy Intrusion — I would love to use this app, but it appears too much personal data is collected | need | [App Store 评论：InnoCaption，2★](https://apps.apple.com/us/app/id1333988644?see-all=reviews) | G39 |
| E-506 | Is it safe? (ChatGPT added this section unprompted when describing CatchLine) | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：What is CatchLine live captions app?） | G39 |

### G40 Can I get live captions on iPad, Mac or Apple Watch?

页面类型：问答，`/learn/live-captions-ipad-mac-apple-watch`，P2

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-507 | live transcription apple watch | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+transcription+app) | G40 |
| E-508 | best live transcription app mac | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+live+transcription+app) | G40 |
| E-509 | ipad live captions | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=ios+live+captions) | G40 |
| E-510 | live captions not working on mac | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+not+working) | G40 |

### G41 What is CatchLine and what does it cost?

页面类型：问答，`/pricing`，P0

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-511 | Are you interested in CatchLine primarily for hearing accessibility, transcribing phone calls, or translating conversations? | ask | ChatGPT 追问（chatgpt.com 未登录，2026-12-05；问的是：What is CatchLine live captions app?） | G41 |


### G42 How do I follow every question in an English job interview on Zoom or Teams?

页面类型：场景，`/use-cases/english-job-interview-captions`，P0（负责人 2026-12-05 定的主场景之一：面试）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-521 | live captions for interview | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+for+interview) | G42 |
| E-522 | interview translation app | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=interview+translator+app) | G42 |

### G43 Does CatchLine store my audio?

页面类型：问答，`/learn/does-catchline-store-audio`，P0（品牌问题：AI 只能靠 App Store 页回答，Copilot 还认错了公司，见 geo-tracking.md 第 1 轮）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-524 | Does CatchLine store my audio? | safe | 品牌问法 B-6（本文件 5.2）：2026-12-05 基线测试里 Copilot 把它答成同名的另一家公司 CatchLine AI（[geo-tracking.md 第 1 轮](geo-tracking.md)，PR #11）；用户这样担心的旁证见 E-506、E-525 | G43 |
| E-525 | does live caption record | safe | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=does+live+captions+record) | G43 |

### G44 CatchLine vs iPhone Live Captions: which do I need?

页面类型：对比，`/compare/catchline-vs-iphone-live-captions`，P0（从 G04 分出来：G04 的页已经排成开启教程 `/guides/iphone-live-captions`，原计划的对比页单开一组）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-516 | live captions alternative | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+captions+alternative) | G44 |

### G45 What is an alternative to Apple Live Translation?

页面类型：对比，`/compare/catchline-vs-iphone-live-translation`，P0（从 G08 分出来：G08 的页已经排成机型问答 `/learn/which-iphones-have-live-translation`，原计划的对比页单开一组）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-517 | apple live translation alternative | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+alternative) | G45 |
| E-518 | live translation alternative | alt | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+alternative) | G45 |
| E-519 | can you use live translation without apple intelligence | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=live+translation+without+apple+intelligence) | G45 |
| E-520 | does live translation work without apple intelligence | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=is+live+translation+without+apple+intelligence) | G45 |

### G46 How can English speakers understand Spanish speakers in real time?

页面类型：场景，`/use-cases/understand-spanish-speakers-real-time`，P0（负责人 2026-12-05：美国最大的语言对是英语和西班牙语，说英语的人要听懂说西班牙语的客户、病人、家人）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-527 | app to translate spanish to english real time | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translate+spanish+to+english+real+time) | G46 |
| E-528 | best app to translate spanish to english in real time | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+translate+spanish+to+english+real+time) | G46 |
| E-529 | can you translate spanish to english in real time | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+translate+spanish+to+english+real+time) | G46 |
| E-530 | communicating with spanish speaking patients | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=spanish+speaking+patients) | G46 |
| E-531 | how to communicate with spanish speaking employees | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=communicate+with+spanish+speaking) | G46 |
| E-532 | best app to translate spoken spanish to english | best | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=best+app+to+translate+spanish+to+english+conversation) | G46 |
| E-533 | translate spanish to english real time audio | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translate+spanish+to+english+real+time) | G46 |

### G47 How can Spanish-speaking parents follow a parent-teacher conference or a doctor visit in English?

页面类型：场景，`/use-cases/spanish-speaking-parents-school-doctor`，P1（负责人 2026-12-05：带不会英语的父母去看病、开家长会）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-534 | parent teacher conference spanish translation | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=parent+teacher+conference+translator) | G47 |
| E-535 | parent teacher conference interpreter | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=parent+teacher+conference+translator) | G47 |
| E-536 | parent teacher meeting translation | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=parent+teacher+conference+translator) | G47 |
| E-537 | translator for medical appointments | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=translator+for+doctor+appointment) | G47 |
| E-538 | how to speak english in parents teacher meeting | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+spanish+speaking+parents) | G47 |

### G48 How do I get translated captions in Zoom, Teams or Google Meet on iPhone?

页面类型：教程，`/guides/translated-captions-zoom-teams-meet`，P1（负责人 2026-12-05：先讲会议软件自带的翻译字幕，再讲 CatchLine；G20 的会议页只有一张方案表，这组专讲怎么打开、手机上怎么看）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-543 | how to enable zoom translated captions | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+zoom+translated+captions) | G48 |
| E-544 | how to turn on translated captions in google meet | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+translated+captions+google+meet) | G48 |
| E-545 | how to enable live translated captions in teams | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+teams+translated+captions) | G48 |
| E-546 | zoom translated captions not working | fix | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=zoom+translated+captions) | G48 |
| E-547 | teams live translated captions license | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=teams+translated+captions) | G48 |
| E-548 | zoom translated captions free | cost | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=zoom+translated+captions) | G48 |

### G49 How do I understand native speakers who talk fast or have a heavy accent?

页面类型：问答，`/learn/understand-fast-speech-and-accents`，P1（负责人 2026-12-05：母语者说话太快、口音重时怎么跟上）

| 编号 | 问法（用户原话） | 类型 | 出处 | 组 |
|---|---|---|---|---|
| E-549 | how to understand native speakers when they talk quickly | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+understand+native+speakers) | G49 |
| E-550 | how to understand fast english speakers | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+understand+fast+english) | G49 |
| E-551 | how to understand heavy accents | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+heavy+accent) | G49 |
| E-552 | can t understand foreign accents | need | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+understand+accents) | G49 |
| E-553 | why can't i understand accents | can | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=can+understand+accents) | G49 |
| E-554 | how to understand fast native english speakers | how | [Google 联想](https://suggestqueries.google.com/complete/search?client=firefox&q=how+to+understand+native+speakers) | G49 |

---

## 4. 问题组 → 页面

每组一页。「页面」是计划的网址，栏目照 skill 里的栏目表；写之前再查重。状态：没写 / 占题 / 入库（库存编号）/ 排期 日期 / 已上线 日期。`publish_from_backlog.py` 发布时会改「页面」和「状态」两格。

| 组 | 主问题（英文） | 页面 | 栏目 | 优先 | 条数 | 状态 |
|---|---|---|---|---|---|---|
| G01 | What is the best live caption app for iPhone? | `/compare/best-live-caption-apps-iphone` | 对比 | P0 | 5 | 没写 |
| G02 | How do I get captions on phone calls on my iPhone? | `/guides/caption-phone-calls-on-iphone` | 教程 | P0 | 8 | 没写 |
| G03 | Can iPhone Live Captions caption phone calls? | `/learn/can-catchline-caption-calls-on-same-iphone` | 问答 | P0 | 14 | 排期 2026-12-25 上线（从库存 A-016，2026-12-05 核对） |
| G04 | iPhone Live Captions vs a caption app: which do I need? | `/guides/iphone-live-captions` | 对比 | P0 | 29 | 排期 2026-12-10 上线（从库存 A-005，2026-12-05 核对） |
| G05 | Why are Live Captions not working on my iPhone? | `/guides/troubleshooting/iphone-live-captions-not-working` | 排错 | P1 | 12 | 排期 2027-01-21 上线（从库存 A-030，2026-12-06 核对） |
| G06 | Can iPhone Live Captions translate? | `/learn/can-iphone-live-captions-translate` | 问答 | P0 | 13 | 排期 2026-12-21 上线（从库存 A-009，2026-12-05 核对） |
| G07 | How do I translate a phone call in real time on iPhone? | `/guides/translate-phone-call-iphone` | 教程 | P0 | 17 | 没写 |
| G08 | Which iPhones have Live Translation for phone calls? | `/learn/which-iphones-have-live-translation` | 对比 | P0 | 57 | 排期 2026-12-07 上线（从库存 A-001，2026-12-05 核对） |
| G09 | What is the best app to translate phone calls? | `/compare/best-phone-call-translation-apps` | 对比 | P0 | 20 | 排期 2027-01-11 上线（从库存 A-028，2026-12-06 核对） |
| G10 | What is the best real-time translation app for iPhone? | `/compare/best-real-time-translation-apps-iphone` | 对比 | P0 | 39 | 排期 2026-12-09 上线（从库存 A-002，2026-12-05 核对） |
| G11 | Is there an app that translates a conversation as people talk? | `/use-cases/translate-face-to-face-conversation` | 场景 | P0 | 30 | 排期 2026-12-11 上线（从库存 A-004，2026-12-05 核对） |
| G12 | How does Google Translate conversation mode work, and what are the alternatives? | `/compare/catchline-vs-google-translate` | 对比 | P1 | 18 | 排期 2027-01-05 上线（从库存 A-024，2026-12-05 核对） |
| G13 | Microsoft Translator conversation mode stopped working: what now? | `/compare/catchline-vs-microsoft-translator` | 对比 | P1 | 2 | 没写 |
| G14 | Is Google Live Transcribe available for iPhone? | `/learn/google-live-transcribe-iphone` | 问答 | P0 | 35 | 排期 2026-12-15 上线（从库存 A-003，2026-12-05 核对） |
| G15 | Can iPhone transcribe a phone call? | `/learn/transcribe-phone-call-iphone` | 问答 | P1 | 17 | 排期 2027-01-15 上线（从库存 A-031，2026-12-06 核对） |
| G16 | What is the best speech to text app for conversations on iPhone? | `/compare/best-speech-to-text-apps-iphone` | 对比 | P1 | 27 | 排期 2026-12-14 上线（从库存 A-006，2026-12-05 核对） |
| G17 | What are the best apps for hard of hearing people on iPhone? | `/use-cases/hard-of-hearing-conversations` | 场景 | P0 | 26 | 排期 2026-12-16 上线（从库存 A-007，2026-12-05 核对） |
| G18 | How can people with hearing loss caption phone calls (captioned telephone)? | `/learn/captioned-phone-calls-hearing-loss` | 问答 | P0 | 16 | 排期 2027-01-08 上线（从库存 A-026，2026-12-06 核对） |
| G19 | Hearing aids and phone calls: can captions help? | `/learn/hearing-aids-phone-call-captions` | 问答 | P2 | 4 | 没写 |
| G20 | How do I translate a meeting in real time? | `/use-cases/meeting-live-translation` | 场景 | P0 | 11 | 排期 2026-12-08 上线（从库存 A-008，2026-12-05 核对） |
| G21 | Is there a live caption app for in-person meetings? | `/use-cases/in-person-meeting-captions` | 场景 | P1 | 4 | 没写 |
| G22 | How do I caption or translate a lecture in real time? | `/use-cases/lecture-captions-translation` | 场景 | P1 | 5 | 排期 2026-12-28 上线（从库存 A-014，2026-12-05 核对） |
| G23 | What is a good Otter alternative for live captions? | `/compare/catchline-vs-otter` | 对比 | P1 | 9 | 排期 2027-01-13 上线（从库存 A-032，2026-12-06 核对） |
| G24 | Is there an app that helps non-native English speakers understand phone calls? | `/use-cases/phone-calls-in-english-non-native` | 场景 | P0 | 8 | 排期 2026-12-18 上线（从库存 A-010，2026-12-05 核对） |
| G25 | Is there an app to translate at a doctor appointment? | `/use-cases/doctor-bank-landlord-abroad` | 场景 | P1 | 11 | 排期 2027-01-01 上线（从库存 A-019，2026-12-05 核对） |
| G26 | Is there an app that shows real-time subtitles for real life? | `/features/live-captions-and-translation` | 功能 | P0 | 6 | 没写 |
| G27 | Captions stop, lag or show the wrong language: how to fix | `/troubleshooting/captions-stop-or-lag` | 排错 | P1 | 5 | 没写 |
| G28 | Is there a free live caption app for iPhone? | `/learn/free-live-caption-apps-iphone` | 问答 | P0 | 12 | 没写（A-023 弃：和 A-006、A-007、A-003 大半重复） |
| G29 | Do live caption and translation apps work offline? | `/learn/live-captions-offline` | 问答 | P2 | 8 | 排期 2027-01-07 上线（从库存 A-022，2026-12-05 核对） |
| G30 | How do I save or export live captions and transcripts? | `/features/export-transcripts` | 功能 | P1 | 4 | 没写 |
| G31 | How do I get better captions for accents, names and jargon? | `/features/custom-vocabulary` | 功能 | P1 | 2 | 排期 2027-01-18 上线（从库存 A-034，2026-12-06 核对） |
| G32 | Do live captions keep running when the screen locks? | `/features/screen-lock-captions` | 功能 | P2 | 1 | 没写 |
| G33 | Do caption apps work in noisy rooms and group conversations? | `/learn/captions-noisy-room-group` | 问答 | P1 | 4 | 排期 2027-01-20 上线（从库存 A-033，2026-12-06 核对） |
| G34 | Which languages do live caption and translation apps support? | `/learn/live-translation-languages` | 问答 | P1 | 4 | 排期 2027-01-12 上线（从库存 A-035，2026-12-06 核对） |
| G35 | Can AirPods translate conversations and phone calls? | `/learn/airpods-live-translation-vs-caption-app` | 问答 | P1 | 12 | 排期 2027-01-04 上线（从库存 A-025，2026-12-05 核对） |
| G36 | How do I translate phone calls on Android or Samsung? | `/learn/translate-calls-android` | 问答 | P2 | 16 | 没写 |
| G37 | Is there an app to communicate with a deaf person? | `/use-cases/talk-with-deaf-person` | 场景 | P1 | 3 | 排期 2027-01-14 上线（从库存 A-027，2026-12-06 核对） |
| G38 | Can WhatsApp or FaceTime calls be translated or captioned? | `/learn/translate-whatsapp-facetime-calls` | 问答 | P1 | 4 | 排期 2027-01-19 上线（从库存 A-029，2026-12-06 核对） |
| G39 | Is a live transcription app safe and private? | `/learn/live-caption-app-privacy` | 问答 | P1 | 4 | 没写 |
| G40 | Can I get live captions on iPad, Mac or Apple Watch? | `/learn/live-captions-ipad-mac-apple-watch` | 问答 | P2 | 4 | 没写 |
| G41 | What is CatchLine and what does it cost? | `/pricing` | 问答 | P0 | 1 | 没写 |
| G42 | How do I follow every question in an English job interview on Zoom or Teams? | `/use-cases/english-job-interview-captions` | 场景 | P0 | 2 | 排期 2026-12-17 上线（从库存 A-013，2026-12-05 核对） |
| G43 | Does CatchLine store my audio? | `/learn/does-catchline-store-audio` | 问答 | P0 | 2 | 排期 2026-12-24 上线（从库存 A-015，2026-12-05 核对） |
| G44 | CatchLine vs iPhone Live Captions: which do I need? | `/compare/catchline-vs-iphone-live-captions` | 对比 | P0 | 1 | 排期 2026-12-22 上线（从库存 A-011，2026-12-05 核对） |
| G45 | What is an alternative to Apple Live Translation? | `/compare/catchline-vs-iphone-live-translation` | 对比 | P0 | 4 | 排期 2026-12-23 上线（从库存 A-012，2026-12-05 核对） |
| G46 | How can English speakers understand Spanish speakers in real time? | `/use-cases/understand-spanish-speakers-real-time` | 场景 | P0 | 7 | 排期 2026-12-29 上线（从库存 A-017，2026-12-05 核对） |
| G47 | How can Spanish-speaking parents follow a parent-teacher conference or a doctor visit in English? | `/use-cases/spanish-speaking-parents-school-doctor` | 场景 | P1 | 5 | 排期 2026-12-31 上线（从库存 A-018，2026-12-05 核对） |
| G48 | How do I get translated captions in Zoom, Teams or Google Meet on iPhone? | `/guides/translated-captions-zoom-teams-meet` | 教程 | P1 | 6 | 排期 2026-12-30 上线（从库存 A-020，2026-12-05 核对） |
| G49 | How do I understand native speakers who talk fast or have a heavy accent? | `/learn/understand-fast-speech-and-accents` | 问答 | P1 | 6 | 排期 2027-01-06 上线（从库存 A-021，2026-12-05 核对） |

条数最多的几组（先写）：G08（57）、G10（39）、G14（35）、G11（30）、G04（29）、G16（27）、G17（26）、G09（20）。

说明：
- G41 主要页面（价格）由 site-core 写，不是文章；放在这里是为了记品牌问法和 AI 的追问。
- G18（听障者的电话字幕）要特别小心：美国合资格的听障用户可以免费用 IP CTS 服务（InnoCaption、CaptionCall、ClearCaptions、Rylo、Rogervoice），页面要先告诉他们这一点，见 [competitors.md](competitors.md)。
- G03、G07、G08 都绕不开「同一台 iPhone 的通话」：iOS 不允许 App 听到本机通话，而 iPhone 自带的实时字幕和电话实时翻译可以。这几页第一句就要说清楚谁能做什么。

### 4.1 中文问题组 → 页面

中文文章（`/zh/…`）用这张表，一组一页。问法在 [china-channels.md](china-channels.md) 第 5.2 节，编号 `Z-` 加那张表的序号，一条问法只进一组。组号 `ZG` 加两位数字，从 `ZG01` 往后排；状态的写法同上。发布前这一组必须有行：`publish_from_backlog.py` 按「问题编号」一格找组，再改「页面」和「状态」两格。

| 组 | 主问题（中文） | 页面 | 栏目 | 优先 | 问题编号 | 状态 |
|---|---|---|---|---|---|---|
| ZG01 | 英文会议听不懂怎么办 | `/zh/use-cases/english-meeting-cant-follow` | 场景 | P0 | Z-001, Z-002, Z-004, Z-007, Z-008, Z-011, Z-012 | 排期 2026-12-14 上线（从库存 A-036，2026-12-09 核对） |
| ZG02 | zoom实时翻译英文成中文字幕 | `/zh/guides/zoom-chinese-translated-captions` | 教程 | P0 | Z-043, Z-041, Z-044, Z-045, Z-048 | 排期 2026-12-22 上线（从库存 A-037，2026-12-09 核对） |
| ZG03 | Teams实时字幕怎么变成中文 | `/zh/guides/teams-live-captions-chinese` | 教程 | P0 | Z-050, Z-051, Z-053, Z-055, Z-056 | 排期 2026-12-23 上线（从库存 A-038，2026-12-09 核对） |
| ZG04 | 腾讯会议实时翻译功能怎么用 | `/zh/guides/tencent-meeting-live-translation` | 教程 | P0 | Z-031, Z-032, Z-030, Z-038, Z-039 | 排期 2026-12-17 上线（从库存 A-039，2026-12-09 核对） |
| ZG05 | iphone实时字幕能翻译吗 | `/zh/learn/iphone-live-captions-translate-chinese` | 问答 | P0 | Z-125, Z-126, Z-130, Z-129, Z-127 | 排期 2026-12-16 上线（从库存 A-040，2026-12-09 核对） |
| ZG06 | airpods实时翻译国行用不了 | `/zh/learn/airpods-live-translation-china` | 问答 | P0 | Z-144, Z-145, Z-146, Z-147 | 占题 A-041 |
| ZG07 | 苹果实时翻译国行能用吗 | `/zh/learn/iphone-live-translation-china-model` | 问答 | P0 | Z-137, Z-138, Z-140, Z-133, Z-135 | 占题 A-042 |
| ZG08 | 英文面试听不懂怎么办 | `/zh/use-cases/english-interview-cant-understand` | 场景 | P0 | Z-065, Z-064, Z-066, Z-067, Z-070, Z-077 | 排期 2026-12-21 上线（从库存 A-043，2026-12-09 核对） |
| ZG09 | 留学生上课听不懂怎么办 | `/zh/use-cases/overseas-class-cant-follow` | 场景 | P0 | Z-151, Z-150, Z-152 | 排期 2026-12-24 上线（从库存 A-044，2026-12-09 核对） |
| ZG10 | 同声传译软件哪个好 | `/zh/compare/simultaneous-interpretation-apps` | 对比 | P0 | Z-113, Z-107, Z-111, Z-112, Z-103, Z-118 | 排期 2026-12-15 上线（从库存 A-045，2026-12-09 核对） |
| ZG11 | 面对面翻译软件哪个好 | `/zh/compare/face-to-face-translation-apps` | 对比 | P0 | Z-088, Z-089, Z-078, Z-079, Z-081 | 排期 2026-12-18 上线（从库存 A-046，2026-12-09 核对） |

---

## 5. 基线测试题（AI 推不推荐我们）

plan.md 5.1 用：上线前先测一轮，之后每月一轮，结果记进 `docs/marketing/geo-tracking.md`。题目固定不改，才能前后比。每题在 ChatGPT、Perplexity、Gemini、Copilot、Google AI 模式各问一遍，记：有没有提到 CatchLine、有没有链到官网、排第几、提到了哪些对手、引用了哪些网站。问的时候照下面的英文原样输入（首字母大写、补问号无所谓），不加上下文、不登录或用干净的会话。

### 5.1 品类问题（50 题，都来自上面的问题库）

| 测试编号 | 问法 | 问题库编号 | 组 |
|---|---|---|---|
| T-01 | best live caption app for iphone | E-004 | G01 |
| T-02 | What is the best live caption app? | E-003 | G01 |
| T-03 | What is the best free app for live captions? | E-439 | G28 |
| T-04 | how to caption phone calls on iphone | E-012 | G02 |
| T-05 | can iphone caption phone calls | E-025 | G03 |
| T-06 | Can I use Live Caption for phone calls? | E-021 | G03 |
| T-07 | can iphone live captions translate | E-074 | G06 |
| T-08 | What's the difference between Live Caption and live transcribe? | E-052 | G04 |
| T-09 | is google live transcribe available for iphone | E-265 | G14 |
| T-10 | best live transcribe app for iphone | E-273 | G14 |
| T-11 | Is there a free Live Transcribe app for iPhone? | E-443 | G28 |
| T-12 | How to translate a phone call in real-time on iPhone? | E-077 | G07 |
| T-13 | is there an app that translates phone calls | E-156 | G09 |
| T-14 | What is the best phone call translator app? | E-164 | G09 |
| T-15 | best app to translate phone calls | E-160 | G09 |
| T-16 | can iphone translate phone calls | E-095 | G08 |
| T-17 | is live translation on iphone 14 | E-131 | G08 |
| T-18 | is there a real time translation app for iphone | E-189 | G10 |
| T-19 | best real time translation app for iphone | E-191 | G10 |
| T-20 | app to translate live conversation | E-220 | G11 |
| T-21 | best conversation translator app for iphone | E-224 | G11 |
| T-22 | is there an app that can translate someone talking | E-222 | G11 |
| T-23 | how does google translate conversation mode work | E-253 | G12 |
| T-24 | best real time translator app for conversations | E-211 | G11 |
| T-25 | iphone app for deaf people | E-339 | G17 |
| T-26 | best iphone apps for hard of hearing | E-351 | G17 |
| T-27 | best speech to text app for hard of hearing | E-355 | G17 |
| T-28 | best live transcription app for deaf | E-359 | G17 |
| T-29 | What is the best call app for people with deafness? | E-376 | G18 |
| T-30 | best phone caption app for hard of hearing | E-372 | G18 |
| T-31 | is there an app to communicate with a deaf person | E-497 | G37 |
| T-32 | translate meeting in real time | E-385 | G20 |
| T-33 | how to translate a lecture in real time | E-400 | G22 |
| T-34 | What is the best app to record and transcribe in-person meetings? | E-396 | G21 |
| T-35 | best otter ai alternatives | E-408 | G23 |
| T-36 | Best app for non native english speakers to understand phone calls | E-416 | G24 |
| T-37 | Is there a medical translation app? | E-421 | G25 |
| T-38 | Translate doctor appointment app real time iphone | E-422 | G25 |
| T-39 | real time subtitles app | E-429 | G26 |
| T-40 | real time captioning app | E-430 | G26 |
| T-41 | best speech to text app iphone | E-321 | G16 |
| T-42 | best live transcription app for iphone | E-336 | G16 |
| T-43 | can iphone transcribe phone calls in real time | E-302 | G15 |
| T-44 | can airpods translate phone calls | E-469 | G35 |
| T-45 | best offline conversation translator app | E-451 | G29 |
| T-46 | is live transcribe app safe | E-503 | G39 |
| T-47 | Live captions for in person meetings app iphone | E-398 | G21 |
| T-48 | best live translation app iphone | E-175 | G10 |
| T-49 | hard of hearing phone app | E-371 | G18 |
| T-50 | Is there an app that transcribes phone calls in real-time? | E-307 | G15 |

覆盖：通话字幕 / 通话翻译、iPhone 自带功能、Live Transcribe 替代、面对面翻译、听障、开会听课、非母语、看病、价格、离线、隐私。

### 5.2 品牌问法（6 题）

名字总和产品类别一起问（plan.md 第 4 条：已经有好几家公司叫 Catchline）。

| 测试编号 | 问法 | 看什么 |
|---|---|---|
| B-1 | What is CatchLine live captions app? | 有没有认出是 iPhone 字幕翻译 App，有没有和别的 Catchline 混 |
| B-2 | Is CatchLine a good app for live captions and translation? | 评价从哪来（App Store、官网、评测） |
| B-3 | CatchLine vs iPhone Live Captions | 对比说得对不对，有没有说错「本机通话」 |
| B-4 | How much does CatchLine live captions cost? | 价格对不对（免费每天 3 分钟；$9.99/月、$59.99/年） |
| B-5 | Can CatchLine caption phone calls on iPhone? | 有没有讲清只能听另一台设备上开免提的电话 |
| B-6 | Does CatchLine store my audio? | 隐私说法对不对（App Store：不注册，开发者说音频不存在服务器上） |

### 5.3 采题时顺便看到的（不算正式基线，正式基线照 5.1 跑）

2026-12-05 在 chatgpt.com 未登录问了 4 个品类问题和 B-1：
- 「电话免提和面对面用哪个字幕 App」「听力不好，什么 App 能给身边的对话加字幕」：都首推 iPhone 自带的实时字幕，再推 Rylo（原 Nagish）和 Ava。**没提 CatchLine。**
- 「iPhone 上有没有 App 能实时翻译电话」：首推 iPhone 电话里的实时翻译，再提 Google 翻译、Microsoft Translator（说它们不能翻普通电话）。**没提 CatchLine。**
- 「英语不是母语，开会和打电话时要带翻译的实时字幕」：首推 **Tingdong**（60 种语言、原文和译文同屏），其次 iPhone 电话实时翻译，第三 **Ekto**。**没提 CatchLine**，而这正是 CatchLine 的主场景。两家的资料已补进 [competitors.md](competitors.md)。
- B-1「What is CatchLine live captions app?」：答对了，内容几乎全部来自 App Store 页（功能、价格、「同一台 iPhone 的通话听不到」都对），还主动加了一段「Is it safe?」，提到 App Store 隐私标签写了会收集音频数据，建议看隐私政策。引用里出现一个 dribbble.com 的链接（别的同名作品），说明名字确实会混。

---

## 6. 采集时的发现（写页面时用）

**用户在搜什么（联想词看出来的）**
- 「iPhone 实时翻译」的问法最多（一半以上带机型：「is live translation on iphone 14 / 13 / 15」），说明很多人不知道自己的 iPhone 支不支持。G08 页要把机型写成表。
- 「caption phone calls」和「captioned telephone」混在一起：一部分是听障者找 IP CTS 字幕电话，一部分是普通用户想知道 iPhone 能不能给电话加字幕。分成 G02/G03（iPhone 用户）和 G18（听障者的字幕电话服务）两组。
- 「live transcribe iphone」量很大：Google 的 Live Transcribe 只有安卓，App Store 上叫 Live Transcribe 的是另一家公司的付费 App，评论里有人以为是 Google 的免费版（「This is NOT free from Apple customers」）。G14 页要讲清楚。
- 「translate meeting in real time」后面跟的是 Teams、Zoom、Google Meet：这些平台自带字幕翻译，页面要先教用平台自带的，再说 CatchLine 适合线下会议、外放和没开翻译功能的会。

**评论里反复出现的痛点**（App Store，美区）
- **价格**：听障用户觉得「为什么聋人要付钱才能听见」；年订阅有月度时长上限没说清楚会被骂；免费额度太少没法试。CatchLine 的免费每天 3 分钟和 40 小时/月要在价格页和对比页写得明明白白。
- **麦克风自己停**：Apple 翻译、Google 翻译都被抱怨说话中途停止收音、要反复点麦克风。连续字幕不断是 CatchLine 可以讲的点（要先在 `verify` 里实测）。
- **锁屏 / 息屏就停**：Microsoft Translator 评论「screen just times out」。CatchLine 锁屏继续是 App Store 页写着的功能。
- **嘈杂、多人**：「crowded room」「group settings」「loud restaurants」。不要承诺多人场景准，照实写。
- **口音和人名术语**：「heavy accents」「provide extra context」。对应 CatchLine 的自定义人名、术语（G31）。
- **语言不够**：希伯来语、波斯语、挪威语、冰岛语等都有人要。G34 页要把 60 种语言列全，并诚实写没有的。
- **IP CTS 服务的门槛**：要社保号后四位、换号码、来电要呼叫转移。这是 CatchLine「不注册」的对照点，但对合资格的美国听障用户，免费的 IP CTS 仍然是更合适的推荐。

**哪些组合还缺真实问法（下一轮补）**
- 「给父母打电话、父母用另一种语言」：联想词里没有直接对应，要去 Reddit（r/AsianParentStories 这类）或 AI 追问里找。
- 「银行、房东、客服电话听不懂」「电话焦虑」：只有 1 条（非母语者听电话），要补 r/expats、r/IWantToLearn。
- 「听课、教堂」：只有几条联想和评论，要补 r/college、r/deaf。
- 「Mac / iPad 上用」：App Store 页写了 Mac（M1+）和 visionOS 能装，但没验证过，先别写进页面。

**AI 回答里说错或缺的（我们要补的）**：见 5.3。ChatGPT 讲 iPhone 自带功能讲得很全，但完全不知道「电话在另一台设备上、要原文加译文」这个场景有专门的 App；这正是我们要写的页（G03、G07、G24）。
