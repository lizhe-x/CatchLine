---
# ===== 文件头：每一项都要填。写法规则见 .claude/skills/website-article/SKILL.md 和 docs/marketing/plan.md「先记住的规矩」 =====
id: learn-caption-speakerphone-calls-on-iphone   # 栏目-网址最后一段，全站唯一
type: guide            # feature / use-case / guide / troubleshooting / compare / article / glossary
lang: en               # 中文文章用 _template.zh.md
path: /guides/caption-speakerphone-calls-on-iphone   # 网址；文件放 website/content/en/<栏目>/<网址名>.md，库存放 website/content/backlog/en/ 同样的路径
title: "How to Get Live Captions for a Speakerphone Call on iPhone"   # 60 个字符以内
description: "Put the call on speaker on another phone and let CatchLine on your iPhone show live captions and a translation, line by line."   # 150 个字符以内
primary_question: "How do I get live captions for a phone call on my iPhone?"   # 用户原话，问题库里有出处的那句
question_ids: [E-001, E-002]   # docs/marketing/questions.md 的编号，主问题放第一个
answer: >-             # 开头那段直接答案（40～80 个英文词），原样也用在 llms.txt 和结构化数据里
  ……
who_for: "……"         # 适合谁
not_for: "……"         # 不适合谁，以及该用什么
schema: [HowTo, FAQPage, BreadcrumbList]
sources:               # 讲 iOS、对手或任何外部事实，每条一个官方出处
  - url: https://……
    title: "……"
    checked: 2026-12-05
verify:                # 没实测的说法，上线前对着 App Store 正式版核对（发布时汇总进 docs/marketing/launch-checks.md）
  - claim: "……"
    why: "没在真机上试过"   # 或：要看正式版界面 / 要核对 Apple 当时的文档
related: [/features, /download]   # 至少 1 个功能页（/features 或 /features/xxx）和下载页；只链已上线的页
updated: 2026-12-05
# publish_on: 2026-12-15   # 可选：排期上线的日子，这天以前 build_site.py 不发这页（见 skill 第 7 步）
status: draft          # draft / backlog（库存）/ approved（上线或排期）
---

# How to Get Live Captions for a Speakerphone Call on iPhone

<!-- 开头 2～3 句直接答完（40～80 个英文词），和 answer 一字不差。写全名 CatchLine，不用 It / This 开头。 -->
……

<!-- 一句话定义，原样，每页一次（plan.md 第 4 条）。代码里的唯一定义是 website/tools/build_site.py 的 DEFINITION，lint_article.py 照它查 -->
**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.**

> **Who this is for:** ……
> **Not for you if:** …… (use …… instead)

## <小标题写成用户会问的问句，例如：Can CatchLine caption a call on the same iPhone?>

<!-- 第一句就是答案。一节只讲一件事，80～250 个英文词。做不到的照实写 can't，再说该怎么办。 -->
……

## <怎么做：编号步骤，按钮名照 App 原文>

1. ……
2. ……

## <对比或限制：表格，别家的长处照写，带出处和核对日期>

| | CatchLine | …… |
|---|---|---|
| …… | …… | …… |

## Frequently asked questions

<!-- 3～6 条，问题用问题库里的原话；和 FAQPage 结构化数据一字不差 -->

**……?**
……

## Next steps

- [……](/features)
- [Download CatchLine](/download)

<!-- 页面底部自动加：Last updated、来源列表。不用自己写。 -->
