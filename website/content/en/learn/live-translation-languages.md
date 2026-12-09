---
id: learn-live-translation-languages
type: article
lang: en
path: /learn/live-translation-languages
title: "Which Languages Do Caption and Translation Apps Support?"
description: "Languages in iPhone Live Captions, Live Translation, Apple Translate, Google Translate live translate and CatchLine, side by side, with dates."
primary_question: "live translation app languages"
question_ids: [E-644, E-645, E-646, E-647, E-648, E-649, E-465, E-467]
answer: >-
  As of Dec 6, 2026, iPhone Live Captions covers 8 languages (18 regional versions), Live Translation in Phone and
  FaceTime 9 languages, and Apple's Translate app 19. Google Translate's live translate lists 70. CatchLine listens
  to and translates 60, including Arabic, Hebrew, Persian, Hindi and Vietnamese. Lists change with app and iOS
  updates, so check the official page before you rely on one.
who_for: "People who need captions or a translation in a specific language and want to know which iPhone feature or app actually supports it."
not_for: "You need sign language (these apps don't handle it; book a qualified sign language interpreter), or text and camera translation only (Google Translate covers far more languages for text)."
schema: [Article, FAQPage, BreadcrumbList]
sources:
  - url: https://www.apple.com/ios/feature-availability/
    title: "Apple: iOS feature availability (Live Captions, Live Translation, Translate app languages)"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/get-live-captions-of-spoken-audio-iphe0990f7bb/ios
    title: "iPhone User Guide: Get live captions of spoken audio"
    checked: 2026-12-06
  - url: https://support.google.com/translate/answer/6142474?hl=en&co=GENIE.Platform%3DiOS
    title: "Google Translate Help: Live translate on iPhone and iPad (supported languages)"
    checked: 2026-12-06
  - url: https://apps.apple.com/us/app/google-translate/id414706506
    title: "App Store: Google Translate (up to 249 languages, feature support varies)"
    checked: 2026-12-06
  - url: https://apps.apple.com/us/app/id6821463028
    title: "App Store: CatchLine (60 languages)"
    checked: 2026-12-06
verify:
  - claim: "CatchLine listens to and translates into the same 60 languages listed on this page (Afrikaans to Welsh), any pair, including Arabic, Hebrew, Persian, Hindi and Vietnamese"
    why: "List read from ios/Catchline/Views/Languages.swift on 2026-12-06 and the count from the App Store description; not tried for each language on a real device"
  - claim: "CatchLine shows each language by its English name in the picker (for example Persian, Tagalog, Norwegian, Chinese)"
    why: "Names come from iOS locale names in the app; confirm the English labels in the shipping app"
  - claim: "CatchLine's Chinese covers Mandarin; Cantonese isn't listed separately"
    why: "The app has one 'Chinese' entry; whether Cantonese speech is recognized hasn't been tested"
  - claim: "In Captions mode, choosing the same language for Their language and Your language gives captions only"
    why: "From CaptionScreen.swift ('Captions only'); not tried on a real device"
  - claim: "The same 60 languages work in both Captions mode and Face to Face mode"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
  - claim: "A few language pairs can't translate both ways in Face to Face; CatchLine then falls back to one-way captions"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
  - claim: "Face to Face settings are named Their language (Auto or a picked language) and Your language, and need two different languages; the iPhone reads your sentence aloud in their language"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
  - claim: "CatchLine shows the translation in large text with the original in small grey text underneath"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
  - claim: "Apple lists: Live Captions 18 language regions (8 languages); Live Translation in Phone and FaceTime 12 entries (9 languages); AirPods 11 entries; Messages 15 languages; Translate app 21 entries (19 languages)"
    why: "Counted from Apple's feature availability page on 2026-12-06; Apple updates it with each iOS release, re-count on publish day"
  - claim: "Google Translate live translate on iOS lists 73 entries (70 languages); App Store says up to 249 languages with feature support varying"
    why: "From Google's help page and App Store page on 2026-12-06; re-check on publish day"
related: [/features, /download, /faq]
updated: 2027-01-12
publish_on: 2027-01-12   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# Which Languages Do Caption and Translation Apps Support?

As of Dec 6, 2026, iPhone Live Captions covers 8 languages (18 regional versions), Live Translation in Phone and FaceTime 9 languages, and Apple's Translate app 19. Google Translate's live translate lists 70. CatchLine listens to and translates 60, including Arabic, Hebrew, Persian, Hindi and Vietnamese. Lists change with app and iOS updates, so check the official page before you rely on one.

**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.** We make CatchLine. Every fact about Apple and Google below comes from their own pages, checked Dec 6, 2026.

> **Who this is for:** People who need captions or a translation in a specific language and want to know which iPhone feature or app actually supports it.
> **Not for you if:** You need sign language (these apps don't handle it; book a qualified sign language interpreter), or text and camera translation only. Google Translate covers far more languages for text.

## How many languages does each one support?

The counts differ a lot, and so does what each one does with the language:

| Feature or app | Languages (as of Dec 6, 2026) | What it does | Needs |
|---|---|---|---|
| iPhone Live Captions | 8 languages, 18 regional versions | Captions in the language spoken; no translation | iPhone 11 or later |
| Live Translation in Phone and FaceTime | 9 languages (12 entries) | Translates calls on that iPhone | iPhone with Apple Intelligence (iPhone 15 Pro or later) |
| Live Translation with AirPods | 9 languages (11 entries) | Translates face-to-face speech into your AirPods | Apple Intelligence iPhone and supported AirPods |
| Apple Translate app | 19 languages (21 entries) | Text and conversation translation | iPhone |
| Google Translate, live translate | 70 languages (73 entries) | Conversation, listening and text-only modes | iPhone or iPad; text translation covers up to 249 languages |
| CatchLine | 60 languages | Live translated captions with the original underneath; two-way Face to Face conversation | iPhone with iOS 18 or later |

Apple and Google count regional versions separately (for example English (US) and English (UK)), so we give both numbers.

## Which languages does iPhone Live Captions support?

Live Captions supports Cantonese, English, French, German, Japanese, Korean, Mandarin and Spanish. Apple's page lists 18 regional versions: Cantonese (China mainland, Hong Kong), English (Australia, Canada, India, Singapore, UK, US), French (Canada, France), German (Germany), Japanese, Korean, Mandarin Chinese (China mainland, Taiwan) and Spanish (Mexico, Spain, US).

If the speaker uses any other language, Live Captions can't caption them. It never translates; captions appear in the language being spoken.

## Which languages does Apple's Live Translation support?

Phone and FaceTime calls support Chinese (Mandarin, simplified and traditional; simplified isn't available in China mainland), English (UK, US), French (France), German, Italian (including Switzerland), Japanese, Korean, Portuguese (Brazil) and Spanish (Spain). AirPods use the same list without Italian (Switzerland).

Live Translation in Messages covers more: it adds Danish, Dutch, Norwegian, Swedish, Turkish and Vietnamese, but that's for text messages, not speech.

Apple's Translate app lists Arabic, Dutch, English, French, German, Hindi, Indonesian, Italian, Japanese, Korean, Mandarin Chinese, Polish, Portuguese (Brazil), Russian, Spanish, Thai, Turkish, Ukrainian and Vietnamese.

## Which languages does CatchLine support?

CatchLine supports 60 languages, both for the language you hear and the language you translate into:

Afrikaans, Albanian, Arabic, Azerbaijani, Basque, Belarusian, Bengali, Bosnian, Bulgarian, Catalan, Chinese, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, Galician, German, Greek, Gujarati, Hebrew, Hindi, Hungarian, Indonesian, Italian, Japanese, Kannada, Kazakh, Korean, Latvian, Lithuanian, Macedonian, Malay, Malayalam, Marathi, Norwegian, Persian, Polish, Portuguese, Punjabi, Romanian, Russian, Serbian, Slovak, Slovenian, Spanish, Swahili, Swedish, Tagalog, Tamil, Telugu, Thai, Turkish, Ukrainian, Urdu, Vietnamese and Welsh.

The same 60 languages work in both of CatchLine's modes:

Both modes use the same two settings: **Their language** (or Auto-detect) and **Your language**.

- **Captions mode** (listening): everything is translated into Your language. If both are the same language, CatchLine shows captions only.
- **Face to Face mode** (two-way talk in person): the two languages must be different. Their speech appears in your language, and when you hold the bar and speak, your iPhone reads your sentence aloud in their language.

A few language pairs can't be translated both ways. For those, Face to Face falls back to one-way captions, translating into your language only.

CatchLine doesn't support Amharic, Armenian, Burmese, Georgian, Icelandic, Khmer, Lao, Mongolian, Nepali, Sinhala, Uzbek or Zulu, which Google Translate's live translate does. Cantonese isn't listed separately; CatchLine has one Chinese option.

## Which app supports my language?

Find your language in the row, then pick by situation (Yes means it's on the official list on Dec 6, 2026):

| Language | Live Captions | Live Translation (calls) | Apple Translate | Google live translate | CatchLine |
|---|---|---|---|---|---|
| Arabic | No | No | Yes | Yes | Yes |
| Hebrew | No | No | No | Yes | Yes |
| Persian (Farsi) | No | No | No | Yes | Yes |
| Hindi | No | No | Yes | Yes | Yes |
| Urdu | No | No | No | Yes | Yes |
| Bengali | No | No | No | Yes | Yes |
| Tamil | No | No | No | Yes | Yes |
| Vietnamese | No | No | Yes | Yes | Yes |
| Tagalog | No | No | No | Yes | Yes |
| Russian | No | No | Yes | Yes | Yes |
| Ukrainian | No | No | Yes | Yes | Yes |
| Swahili | No | No | No | Yes | Yes |
| Cantonese | Yes | No | No | Not listed | Not listed |
| Icelandic | No | No | No | Yes | No |
| Amharic | No | No | No | Yes | No |

Google Translate covers the most languages, so it's the better pick if your language isn't on CatchLine's list. CatchLine fits longer listening, such as a meeting, a class or a call on speaker on another device, when you want the translation in large text with the original underneath. For two-way talk in person, CatchLine's [Face to Face mode](/face-to-face-translation) uses the same 60 languages.

## Frequently asked questions

**What languages does Apple Live Translate support?**
As of Dec 6, 2026, Live Translation in Phone and FaceTime supports Chinese (Mandarin), English, French, German, Italian, Japanese, Korean, Portuguese (Brazil) and Spanish (Spain). Messages supports more languages for text. Apple updates the list with iOS releases.

**What languages does the Apple Translate app support?**
Apple's feature availability page lists 19 languages: Arabic, Dutch, English, French, German, Hindi, Indonesian, Italian, Japanese, Korean, Mandarin Chinese, Polish, Portuguese, Russian, Spanish, Thai, Turkish, Ukrainian and Vietnamese (Dec 6, 2026).

**Is there a translation app for all languages?**
No app covers every language. Google Translate comes closest, with up to 249 languages for text and 70 for live speech translation. CatchLine covers 60 languages for live captions with a translation.

**What is the best translator app for Indian languages?**
For live speech, Google Translate's live translate and CatchLine both support Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Punjabi, Tamil, Telugu and Urdu. Apple's Translate app lists only Hindi among these.

**Does CatchLine support Farsi and Hebrew?**
Yes. Persian (Farsi) and Hebrew are both among CatchLine's 60 languages, for listening and for translation, in both Captions and Face to Face mode.

**Why does the App Store say CatchLine has 16 languages?**
The App Store "Languages" field lists the languages of CatchLine's own menus and buttons. Captions and translations work in 60 languages.

## Next steps

- [Which iPhones Have Live Translation for Phone Calls?](/learn/which-iphones-have-live-translation)
- [See what CatchLine does](/features)
- [Common questions about CatchLine](/faq)
- [CatchLine support and getting started](https://catchline.deskfox.cn/)
- [Download CatchLine](/download)
