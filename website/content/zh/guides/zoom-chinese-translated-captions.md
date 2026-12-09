---
id: zh-guides-zoom-chinese-translated-captions
type: guide
lang: zh
path: /guides/zoom-chinese-translated-captions
title: "Zoom 怎么把英文实时翻译成中文字幕？"
description: "Zoom 自带翻译字幕，支持简体中文，但要看主持人的套餐。电脑和手机在哪开、按钮叫什么、找不到翻译选项怎么办，都在这一页。"
primary_question: "zoom实时翻译英文成中文字幕"
question_ids: [Z-043, Z-041, Z-044, Z-045, Z-048]
answer: >-
  Zoom 自带翻译字幕，能把英文实时翻成中文，前提是主持人的账号有这个功能。电脑上点「显示字幕」旁边的向上箭头，打开 Translation（翻译），选简体中文，再保存。箭头里没有翻译选项，多半是主持人那边没有或没开，这时可以把 iPhone 放在电脑旁边，用 CatchLine 看中文字幕。
who_for: "用 Zoom 开英文会议、上英文网课，想看中文字幕的人。"
not_for: "你的 Zoom 里已经能选中文翻译：直接用自带的，它就在会议窗口里。"
schema: [TechArticle, HowTo, FAQPage, BreadcrumbList]
sources:
  - url: https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0060844
    title: "Zoom 帮助中心：Viewing captions in another language（英文）"
    checked: 2026-12-09
  - url: https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0059081
    title: "Zoom 帮助中心：Enabling and configuring translated captions（英文）"
    checked: 2026-12-09
  - url: https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0059762
    title: "Zoom 帮助中心：Viewing captions in a meeting or webinar（英文）"
    checked: 2026-12-09
  - url: https://www.zoom.com/zh-cn/blog/translated-captions/
    title: "Zoom 中文博客：Zoom 翻译字幕"
    checked: 2026-12-09
  - url: https://www.zoom.com/zh-cn/blog/zoom-auto-generated-captions/
    title: "Zoom 中文博客：自动生成字幕可供所有免费用户使用"
    checked: 2026-12-09
verify:
  - claim: "Zoom 中文界面的按钮名：除了「显示字幕」「发言语言」，其余只写了英文原名加中文意思"
    why: "2026-12-09 打开的几篇 Zoom 帮助文章，中文网址下正文也是英文；「显示字幕」「发言语言」来自 Zoom 中文博客（2024 年）。上线前在中文版 Zoom 里对一遍"
  - claim: "Zoom 手机 App 里怎么选翻译语言：文中写成到 Captions and translations 里找，找不到就换电脑"
    why: "官方只写了手机上开字幕和改发言语言的步骤；翻译字幕那篇的要求里只列了 Windows、macOS 客户端和网页版；但 KB0059762 的手机部分又有 Send request with translation 勾选项，两处对不上。上线前用 iPhone 和安卓各试一次"
  - claim: "CatchLine 能听清电脑外放的 Zoom 会议；戴耳机听不到；App 里的步骤和按钮名"
    why: "按麦克风收音的原理和 2.0.1 的中文文案写，没专门用 Zoom 会议在真机上测过"
related: [/features, /download, /faq]
updated: 2026-12-22
publish_on: 2026-12-22   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# Zoom 怎么把英文实时翻译成中文字幕？

Zoom 自带翻译字幕，能把英文实时翻成中文，前提是主持人的账号有这个功能。电脑上点「显示字幕」旁边的向上箭头，打开 Translation（翻译），选简体中文，再保存。箭头里没有翻译选项，多半是主持人那边没有或没开，这时可以把 iPhone 放在电脑旁边，用 CatchLine 看中文字幕。

**CatchLine 是一款 iPhone App，为你身边的语音实时显示字幕和翻译：会议、面试、开外放的电话、面对面交谈都能用。**

> **适合谁：** 用 Zoom 开英文会议、上英文网课，想看中文字幕的人。
> **不适合：** 你的 Zoom 里已经能选中文翻译。直接用自带的，它就在会议窗口里。

## 谁能用 Zoom 的翻译字幕？

看主持人的账号，不看你的。主持人那边有，参会的人就能自己开、自己选语言，不用主持人帮忙点。

2026 年 12 月 9 日，Zoom 帮助页写的条件是主持人满足其中一条：

- 账号是 Zoom Workplace Business Plus、Enterprise Essentials、Enterprise Plus 或 Enterprise Premier。
- 账号另外加购了 Translated Captions（翻译字幕）附加功能。

别把两种字幕搞混了：

| 字幕 | 显示什么 | 谁有 |
|---|---|---|
| 自动字幕 | 说英文就出英文 | 免费账号也有 |
| 翻译字幕 | 说英文，出中文 | 上面那几种付费账号，或加购了附加功能 |

中文是支持的：简体中文、繁体中文、粤语都在名单里，和英文可以互译。Zoom 也提醒，医疗、高校这类受监管行业的账号可能用不了。套餐名字常改，以 [Zoom 帮助页](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0059081)为准。

## 在电脑上怎么开中文翻译？

在会议底部的工具栏里开。Zoom 这几篇帮助页是英文的，所以下面保留英文按钮名，中文是意思，不一定是界面上的原字：

1. 进入会议，在底部工具栏点「显示字幕」（Show captions）。没看到就先点「更多」（More）。
2. 点它旁边的向上箭头。
3. 先看 Caption language（发言语言）是不是英语。这里选的是会上的人在说什么语言，选错了，后面的翻译也会跟着错。
4. 打开 Translation（翻译），语言选简体中文。
5. 点 Save（保存）。

第 3 步和第 4 步别弄反。发言语言会影响所有参会者的字幕，想看中文，要改的是翻译那一项，别把发言语言改成中文。翻译语言只管你自己的字幕，选过一次，下次开会还会记得。

字幕太小的话，在同一个箭头里点 Caption settings（字幕设置），拖动滑块调大。用浏览器开 Zoom 网页版，也支持翻译字幕。

## 手机上的 Zoom 能看中文字幕吗？

手机上能开字幕，这一点帮助页写得很清楚；能不能选中文翻译，它没有写明。查看翻译字幕的那篇，只列了 Windows、macOS 客户端和网页版。

手机上开字幕的步骤，苹果和安卓一样：

1. 进会后点底部工具栏的「更多」（More）。
2. 点 Show CC（显示字幕）。
3. 要改语言，再点「更多」 → Settings（设置）→ Captions and translations（字幕和翻译）。
4. 点 Caption language（发言语言），选会上的人说的语言，再点 Save（保存）。

打开第 3 步那一页时，顺便看看有没有翻译选项。帮助页提到，手机上向主持人请求字幕时可以勾选连翻译一起请求，所以值得找一下。有就选简体中文；没有的话，重要的会建议改用电脑参加，别等开会了再找。

## 我是主持人，翻译字幕在哪打开？

在 Zoom 网页后台，不在会议窗口里。这一步要在开会前做好：

1. 用浏览器登录 Zoom 网页后台，点右上角头像，进 My account（我的账户）。
2. 点左侧 Settings（设置），再点 Meeting（会议）。
3. 找到 In Meeting (Advanced)，也就是会议中的高级设置。
4. 先确认 Automated captions（自动字幕）是开的，再打开 Translated captions（翻译字幕）。
5. 点 Edit translation languages（编辑翻译语言），确认勾了英语到简体中文。默认是全选的。

开关是灰色的，说明公司管理员锁住了，要找他改。管理员在 Admin Center（管理中心）里能给全公司或某个小组统一打开。

## 为什么找不到翻译选项？

先查主持人，再查自己。按这个顺序来：

1. **主持人没有这个功能。** 你自己是付费账号也没用，要看开会的那个人。
2. **主持人没打开。** 有套餐，但网页后台的开关是关着的。
3. **没有勾中文。** 主持人可以只留几种语言，没勾英语到简体中文，你就选不到。
4. **按钮是 Request captions（请求字幕）。** 说明主持人限制了谁能开字幕。点它，勾上 Send request with translation（连翻译一起请求），再发送，等主持人同意。
5. **Zoom 版本太旧。** 更新以后重新进会。

开会前一天给主持人发一句就行：「能不能在 Zoom 网页后台打开 Translated captions，并勾上中文？」对方如果没有这个套餐，就只能用别的办法。

## Zoom 里开不了，怎么看到中文字幕？

拿 iPhone 当第二块屏幕。CatchLine 用手机麦克风听电脑放出来的声音，翻成中文显示在手机上，和主持人买了什么套餐没关系。

1. 在电脑上进 Zoom 会议，声音用扬声器放出来。戴着耳机，手机就听不到了。
2. 打开 CatchLine，在「设置」里把「我的语言」选成中文。「对方说的语言」可以留在「自动」。
3. 在「关键词」里填上同事的名字、产品名和项目代号。
4. 手机放在电脑扬声器旁边，点「开始」。中文是大字，英文原文在下面。
5. 开完点「停止」，要留文字就点「导出」。

会议要在电脑或另一台设备上开，CatchLine 听不到同一台 iPhone 上 Zoom 的声音。它要联网，声音会发出去做识别和翻译，涉及保密内容的会，先问公司能不能用。字幕是自动生成的，数字和日期要再确认一遍。

## 常见问题

**zoom有实时翻译功能吗？**
有，叫翻译字幕（Translated captions），支持中文。主持人要有对应的付费套餐或附加功能，免费账号主持的会只有自动字幕，说英文就显示英文。

**zoom实时翻译功能在哪？**
开会时，点「显示字幕」旁边的向上箭头，里面的 Translation 就是。主持人的总开关在 Zoom 网页后台的 Settings → Meeting → In Meeting (Advanced)。

**Zoom翻译怎么设置成中英文一起看？**
Zoom 帮助页只写了怎么选翻译语言，没写双语对照，可以在字幕设置里看看你的版本有没有。CatchLine 是中文大字在上、英文小字在下，一起显示。

**zoom字幕实时翻译不准怎么办？**
先看发言语言选得对不对。会上的人说英语，这里就要是英语。再请说话的人靠近麦克风、一个一个说。Zoom 自己也写明，翻译字幕可能不准确。

## 下一步

- [会议实时翻译：各种会场手机怎么摆](/meeting-translation)
- [英文会议听不懂怎么办：会前会中会后照着做](/use-cases/english-meeting-cant-follow)
- [看看 CatchLine 的全部功能](/features)
- [下载 CatchLine](/download)
- [用之前想先弄清楚的问题](/faq)
