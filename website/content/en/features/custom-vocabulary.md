---
id: features-custom-vocabulary
type: feature
lang: en
path: /features/custom-vocabulary
title: "How to Get Better Captions for Names, Jargon and Accents"
description: "Add names and terms to CatchLine's Keywords before you start, describe the conversation, and use tips that help any caption app get words right."
primary_question: "add words to improve transcription accuracy"
question_ids: [E-640, E-641, E-642, E-643, E-458, E-459]
answer: >-
  Add the names and terms you expect to hear before you start. In CatchLine, open Settings, type them under
  Keywords, separated by commas or new lines, and describe the conversation in one sentence under Background
  (optional). Then put the iPhone close to the person speaking and choose the language you'll hear instead of
  Auto-detect. Keywords help with specific words; they don't remove every mistake, so check names and numbers that
  matter.
who_for: "People whose captions keep getting names, company names, product names or field jargon wrong, in meetings, classes, interviews or calls on speaker."
not_for: "You need a transcript you can rely on word for word, such as for a court record (book a human captioner, known as CART, instead; automatic captions can always make mistakes)."
schema: [Article, HowTo, FAQPage, BreadcrumbList]
sources:
  - url: https://apps.apple.com/us/app/id6821463028
    title: "App Store: CatchLine (add names, companies and jargon)"
    checked: 2026-12-06
  - url: https://catchline.deskfox.cn/
    title: "CatchLine Support: Getting started (Keywords)"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/get-live-captions-of-spoken-audio-iphe0990f7bb/ios
    title: "iPhone User Guide: Get live captions of spoken audio"
    checked: 2026-12-06
  - url: https://otter.ai/pricing
    title: "Otter.ai pricing (custom vocabulary limits per plan)"
    checked: 2026-12-06
  - url: https://support.google.com/accessibility/android/answer/9158064?hl=en
    title: "Google Accessibility Help: Use Live Transcribe (custom words)"
    checked: 2026-12-06
verify:
  - claim: "Settings has a Keywords section (placeholder 'Mark Johnson, Acme Corp, W-2') and a Background (optional) section; footer text 'Names, companies, jargon. Separate with commas or new lines.'"
    why: "Read from ios/Catchline/Views/SettingsSheet.swift on 2026-12-06; confirm in the shipping app"
  - claim: "Keywords and Background are sent with the audio when a session starts and help recognize names and terms"
    why: "From the app's own footer text and Captioner.swift; the effect on recognition hasn't been measured"
  - claim: "The Settings button is disabled while captions are running, so Keywords can't be changed mid-session; tap Stop first"
    why: "From CaptionScreen.swift (Settings disabled while active) and the footer text; not tried on a real device"
  - claim: "Starting a new session clears the current captions, and the app offers to let you export first"
    why: "From the 'Clear and Start' dialog in CaptionScreen.swift; not tried on a real device"
  - claim: "Keywords stay saved on the iPhone between sessions until you change them; duplicate keywords are ignored"
    why: "Stored with @AppStorage and de-duplicated in Captioner.swift; not tried on a real device"
  - claim: "After a session in Auto-detect, CatchLine may suggest the language it mostly heard ('Use <language>')"
    why: "From the source tip in CaptionScreen.swift; not tried on a real device"
  - claim: "Keywords also help the translation, not only the captions"
    why: "Not stated in the app or on the App Store; the page avoids claiming it, keep it that way unless confirmed"
  - claim: "Otter Basic includes 5 custom vocabulary terms; Google Live Transcribe (Android) has Custom words; iPhone Live Captions has no custom word setting"
    why: "From the official pages on 2026-12-06; re-check on publish day"
related: [/features, /download, /faq]
updated: 2027-01-18
publish_on: 2027-01-18   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# How to Get Better Captions for Names, Jargon and Accents

Add the names and terms you expect to hear before you start. In CatchLine, open Settings, type them under Keywords, separated by commas or new lines, and describe the conversation in one sentence under Background (optional). Then put the iPhone close to the person speaking and choose the language you'll hear instead of Auto-detect. Keywords help with specific words; they don't remove every mistake, so check names and numbers that matter.

**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.**

> **Who this is for:** People whose captions keep getting names, company names, product names or field jargon wrong, in meetings, classes, interviews or calls on speaker.
> **Not for you if:** You need a transcript you can rely on word for word, such as for a court record. Book a human captioner (CART) instead; automatic captions can always make mistakes.

## What does the Keywords setting do?

Keywords tells CatchLine which unusual words to expect, so names and terms are more likely to come out spelled the way you wrote them. A caption engine guesses each word from the sound and from what usually comes next. Common words are easy. A colleague's surname, a brand like "Acme Corp", a form name like "W-2" or a drug name sounds like something more common, and the engine picks the common word.

When you tap Start, CatchLine sends your Keywords and Background along with the audio for that session. Background is a short sentence about the conversation, such as "Call with my landlord about renewing the lease and repairs." It gives the context that a single word list can't.

Your keywords stay saved in the app for the next session, so you only add them once for a regular meeting or class. Delete the ones that no longer apply; a short, accurate list is better than a long one.

## How do I add keywords in CatchLine?

Add them before you start; Keywords can't be changed once a session starts.

1. Open CatchLine. If captions are running, tap Stop.
2. Tap the Settings button (the sliders icon at the top right).
3. Under Languages, set **Their language** and **Your language**. If you know the language people will speak, pick it rather than Auto-detect.
4. Under **Keywords**, type names, companies and jargon. Separate them with commas or new lines, for example: `Priya Raman, Northwind, SOC 2, onboarding`.
5. Under **Background (optional)**, write one sentence about the conversation.
6. Tap **Done**, then tap **Start**.

To change keywords partway through, tap Stop, edit them in Settings, then tap New Session. A new session clears the current captions, so tap Export first if you want to keep them.

## What should I put in Keywords and Background?

Put in the words that matter most and are least common:

- **People's names**, spelled the way they spell them: first and last names of the people speaking and people they'll mention.
- **Company, product and place names**: your employer, clients, the street or the clinic name.
- **Jargon and abbreviations**: course terms, legal or financial terms, model numbers, acronyms written the way you want them shown.
- **Words in another language** that will come up, such as a dish name or a city.

For Background, say who is talking and about what: "Weekly design review for the mobile app with Priya and Tom" or "Biology 101 lecture on cell respiration." Keep it to a sentence or two.

Leave out everyday words and anything private you don't need. Like the audio, keywords and background leave your iPhone to produce the captions.

## Can keywords fix accents?

No. Keywords help with specific words, not with how a person sounds. A strong accent, fast speech or a quiet voice can all cause mistakes, and no word list removes them. What helps with accents:

- **Choose the language you'll hear** instead of Auto-detect. If you used Auto-detect, CatchLine may suggest the language it mostly heard after you tap Stop; tap **Use** and the language name to set it.
- **Move the iPhone closer** to the person, or next to the computer or phone speaker on a call.
- **Add the names and terms** that speaker uses, since those are the words most often lost in an accent.
- **Confirm key points** out loud: "Just to check, you said the 14th?"

CatchLine shows captions and a translation; it doesn't learn a particular voice over time.

## What helps with any caption app?

These habits help Live Captions, Otter, Live Transcribe and CatchLine alike:

1. **Get the microphone close.** Distance and room echo are among the biggest causes of errors you can control.
2. **Cut background noise.** Close the door, turn off music, move away from fans and kitchens.
3. **One person at a time.** Overlapping speech is hard for every caption app. Ask people to take turns.
4. **Ask for spellings** of names and terms in chat or email, and add them to the app's word list for next time.
5. **Check numbers, dates, doses and amounts** with the speaker. Write them down or ask for them in writing.
6. **Review the transcript afterward**, while you still remember what was said, and fix names in your notes.

## Which caption apps let you add custom words?

Several do, with different limits (official pages, checked Dec 6, 2026):

| App | Custom word setting | Notes |
|---|---|---|
| CatchLine (iPhone) | Keywords, plus Background (optional) | Set before a session starts; stays saved for the next session |
| iPhone Live Captions | None listed in Apple's iPhone User Guide | Free and built in; captions calls on the iPhone itself |
| Otter.ai | Custom vocabulary for names, jargon and acronyms | 5 terms on the free Basic plan; more on paid plans |
| Live Transcribe (Google) | Custom words, under Additional settings | Android only |

If your iPhone's Live Captions keeps missing a name, you can't teach it new words; spell the name out to yourself and confirm with the speaker. CatchLine lets you add them, but you'll still need to check important details.

## Frequently asked questions

**How to improve transcription accuracy?**
Get the microphone close to the speaker, reduce background noise, ask people to take turns, choose the spoken language instead of auto-detect, and add names and jargon to the app's custom word list before you start. No setting makes automatic captions error-free.

**Does Otter AI have custom vocabulary?**
Yes. Otter's pricing page lists custom vocabulary for names, jargon and acronyms: 5 terms on the free Basic plan and more on paid plans (checked Dec 6, 2026).

**Is there a custom vocabulary app for live captions on iPhone?**
Yes. CatchLine has a Keywords field in Settings for names, companies and jargon, plus a Background field to describe the conversation. iPhone's built-in Live Captions has no custom word setting.

**Can I change keywords during a session?**
No. Keywords and Background can't be changed once a session starts. Tap Stop, edit them in Settings, export the captions if you want to keep them, then tap New Session.

## Next steps

- [How to Understand Native Speakers Who Talk Fast](/learn/understand-fast-speech-and-accents)
- [See what CatchLine does](/features)
- [Common questions about CatchLine](/faq)
- [CatchLine support and getting started](https://catchline.deskfox.cn/)
- [Download CatchLine](/download)
