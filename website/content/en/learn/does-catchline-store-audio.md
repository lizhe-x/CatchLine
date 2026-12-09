---
id: learn-does-catchline-store-audio
type: article
lang: en
path: /learn/does-catchline-store-audio
title: "Does CatchLine Record or Store My Audio?"
description: "No. CatchLine live captions doesn't store your audio, transcripts or translations on its servers. What it sends, what it keeps, and how to delete it."
primary_question: "Does CatchLine store my audio?"
question_ids: [E-524, E-525, E-506]
answer: >-
  No. CatchLine doesn't store your audio, transcripts or translations on its servers. While captioning is on,
  microphone audio streams from your iPhone to CatchLine's speech-recognition provider, which returns text in
  real time and, per CatchLine's privacy policy, keeps nothing afterward. Transcripts stay on your iPhone unless
  you export them, and deleting the app removes them.
who_for: "People who want to know what CatchLine live captions does with the sound and text from their meetings, calls and conversations before they use it."
not_for: "You need captions that never leave the device, for example under a strict workplace policy (use an app that states it processes speech entirely on the device, and follow your employer's rules)."
schema: [Article, FAQPage, BreadcrumbList]
sources:
  - url: https://catchline.deskfox.cn/privacy.html
    title: "CatchLine privacy policy (effective October 19, 2026)"
    checked: 2026-12-05
  - url: https://apps.apple.com/us/app/id6821463028
    title: "App Store: CatchLine (description and App Privacy section)"
    checked: 2026-12-05
verify:
  - claim: "Everything on this page about data handling matches the privacy policy effective October 19, 2026 and the App Store privacy label"
    why: "Quoted from both on 2026-12-05; re-read both on publish day in case either changed"
  - claim: "CatchLine doesn't save an audio recording on the iPhone, and Export saves text only"
    why: "The privacy policy names transcripts, not audio, as what stays on the device, and the App Store says export is timestamped text; confirm in the shipping app"
  - claim: "Audio is only sent while captioning is on; tapping Stop stops listening"
    why: "The privacy policy says audio streams 'while captioning is on'; confirm the microphone turns off on Stop in the shipping app"
  - claim: "The anonymous ID is shown in CatchLine's settings"
    why: "From the privacy policy and support page; confirm the label in the shipping app"
  - claim: "Face to Face reads your sentence aloud with the iPhone's built-in voice, on the device; the text isn't sent anywhere to make the speech"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
  - claim: "In Face to Face, audio streams for recognition and translation exactly as in Captions mode; nothing new leaves the phone"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
related: [/use-cases/meeting-live-translation, /features, /download, /faq, /pricing]
updated: 2026-12-24
publish_on: 2026-12-24   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# Does CatchLine Record or Store My Audio?

No. CatchLine doesn't store your audio, transcripts or translations on its servers. While captioning is on, microphone audio streams from your iPhone to CatchLine's speech-recognition provider, which returns text in real time and, per CatchLine's privacy policy, keeps nothing afterward. Transcripts stay on your iPhone unless you export them, and deleting the app removes them.

**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.** This page is about the CatchLine live captions app on the App Store, made by Lengjie (Beijing) Technology Co., Ltd. Other products with similar names, such as CatchLine AI, are unrelated. Everything below comes from the [CatchLine privacy policy](https://catchline.deskfox.cn/privacy.html) and the App Store listing, checked Dec 5, 2026.

> **Who this is for:** People who want to know what CatchLine live captions does with the sound and text from their meetings, calls and conversations before they use it.
> **Not for you if:** You need captions that never leave the device, for example under a strict workplace policy. Use an app that states it processes speech entirely on the device instead, and follow your employer's rules.

## What happens to my audio while CatchLine is captioning?

Your audio is sent for recognition and then discarded. While captioning is on, audio from the iPhone's microphone streams over an encrypted connection straight to CatchLine's speech-recognition provider in the United States. It doesn't pass through CatchLine's own servers. The provider returns the transcript and translation in real time, doesn't keep the audio or text afterward and doesn't use them to train its models.

Audio is only sent while captioning is on. When you tap Stop, CatchLine stops listening.

Keywords and background notes you type in to improve accuracy are sent along with the audio, for the same purpose.

## Does Face to Face mode send anything extra?

No. In Face to Face mode, audio is sent for recognition and translation exactly as in Captions mode. When CatchLine reads your sentence aloud in the other person's language, it uses the iPhone's built-in voice on the device. The text isn't sent anywhere to make the speech, so nothing new leaves your iPhone.

## Where are my transcripts kept?

On your iPhone. The privacy policy says transcripts stay on your device and are only shared if you export them yourself. CatchLine's servers don't store transcripts or translations. Deleting the app removes the transcripts on your iPhone; anything you exported, such as a file you saved or sent, is yours to keep or delete. Exporting is the only way a transcript leaves the app, and only when you choose to. Because CatchLine's servers never hold a copy, CatchLine can't recover a transcript for you after you delete the app, so export anything you want to keep first.

## What does CatchLine keep on its servers?

Only these records, per the privacy policy:

| What | What it's for |
|---|---|
| An anonymous ID, created on your device | Ties your usage and plan to you without an account; not linked to your name, email or Apple ID |
| A device key from Apple's App Attest | Proves requests come from the genuine app |
| Usage time and your time zone | Counts minutes and resets the daily limit at your midnight |
| Subscription status from Apple | Applies your plan; payment details stay with Apple |
| Standard server logs | Kept 30 days for security and troubleshooting |

There are no accounts, no ads and no tracking. CatchLine doesn't sell or share personal data.

## Why does the App Store label say CatchLine collects audio data?

Because audio leaves your iPhone to be turned into text, and Apple's label counts that as collection. The App Privacy section lists Audio Data under User Content, along with Purchase History, User ID and Product Interaction, all as Data Not Linked to You and used for App Functionality. No data is listed as used to track you.

"Collected" there means sent for processing. It doesn't mean kept: the privacy policy says audio isn't stored on CatchLine's servers, and the App Store description says the same.

## Can I delete my data?

Yes. Deleting the app removes your local transcripts. To see, copy, correct or delete your usage records, email lengjie@getbot.me with the anonymous ID shown in CatchLine's settings; the company replies within 15 working days. There's no audio or text held by the speech-recognition provider to request, because it keeps nothing after returning results.

If you downloaded CatchLine from the China mainland App Store, CatchLine asks for your separate consent to the data transfer before captioning starts, and you can withdraw it in Settings.

## Frequently asked questions

**Does CatchLine store my audio?**
No. Audio is streamed for recognition while captioning is on and isn't stored on CatchLine's servers. The speech-recognition provider returns results in real time and doesn't keep the audio.

**Does CatchLine record conversations?**
CatchLine doesn't make audio recordings to keep: it turns speech into text, and Export saves a timestamped transcript, not an audio file. Transcripts stay on your iPhone unless you export them.

**Is CatchLine safe to use?**
For everyday conversations, yes, with one caveat: your audio leaves the iPhone to be turned into text. CatchLine needs no account, shows no ads, doesn't track you, and keeps only the few records listed above on its servers, none of them your audio or transcripts. For confidential meetings, follow your workplace's rules.

**Is CatchLine the same as CatchLine AI?**
No. CatchLine is an iPhone live captions and translation app from Lengjie (Beijing) Technology Co., Ltd. CatchLine AI and other businesses with similar names are separate companies.

## Next steps

- [How to Translate English Meetings in Real Time](/use-cases/meeting-live-translation)
- [Read the CatchLine privacy policy](https://catchline.deskfox.cn/privacy.html)
- [See what CatchLine does](/features)
- [Common questions about CatchLine](/faq)
- [Download CatchLine](/download)
