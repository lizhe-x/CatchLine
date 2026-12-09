---
id: learn-translate-whatsapp-facetime-calls
type: article
lang: en
path: /learn/translate-whatsapp-facetime-calls
title: "Can WhatsApp or FaceTime Calls Be Translated or Captioned?"
description: "FaceTime has Live Captions and, on Apple Intelligence iPhones, Live Translation. WhatsApp translates messages, not calls. What works for each app."
primary_question: "can whatsapp translate phone calls"
question_ids: [E-500, E-502, E-585, E-586, E-587, E-499, E-588, E-589, E-590]
answer: >-
  FaceTime can do both: Live Captions shows captions during a FaceTime video call, and on an iPhone with Apple
  Intelligence, Live Translation shows translated captions in about 10 languages. WhatsApp translates messages,
  not calls. To translate a WhatsApp call, use Galaxy AI Live Translate on a supported Samsung phone, or play the
  call on speaker from a laptop or another phone and let CatchLine on your iPhone show captions with a
  translation.
who_for: "People who make FaceTime or WhatsApp calls with someone who speaks another language, or who need captions to follow those calls."
not_for: "The call is a regular phone call on your own iPhone (use Live Captions or Live Translation in the Phone app), or you're deaf or hard of hearing in the US and mostly need captions on phone calls (if you qualify, free IP CTS caption apps such as InnoCaption, CaptionCall, ClearCaptions, Rylo and Rogervoice fit better)."
schema: [Article, FAQPage, BreadcrumbList]
sources:
  - url: https://support.apple.com/guide/iphone/iphb41156356/ios
    title: "iPhone User Guide: Use Live Captions and Live Translation in FaceTime"
    checked: 2026-12-06
  - url: https://support.apple.com/en-us/123720
    title: "Apple: Use Live Translation on your iPhone"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/get-live-captions-of-spoken-audio-iphe0990f7bb/ios
    title: "iPhone User Guide: Get live captions of spoken audio"
    checked: 2026-12-06
  - url: https://developer.apple.com/documentation/callkit/cxsettranslatingcallaction
    title: "Apple Developer: CXSetTranslatingCallAction (call translation for calling apps, iOS 26)"
    checked: 2026-12-06
  - url: https://blog.whatsapp.com/introducing-message-translations
    title: "WhatsApp blog: Introducing message translations"
    checked: 2026-12-06
  - url: https://www.samsung.com/us/support/answer/ANS10000935
    title: "Samsung US: Live translate with Galaxy AI"
    checked: 2026-12-06
  - url: https://apps.apple.com/us/app/id6821463028
    title: "App Store: CatchLine"
    checked: 2026-12-06
  - url: https://catchline.deskfox.cn/support.html
    title: "CatchLine help"
    checked: 2026-12-06
verify:
  - claim: "FaceTime Live Captions: during a video call tap the screen, tap the More button, then Live Captions; shows who's speaking; not available in all languages or regions"
    why: "From Apple's iPhone User Guide on 2026-12-06; the button is an icon on Apple's page, re-check the wording on publish day"
  - claim: "FaceTime Live Translation: Apple Intelligence iPhone (iPhone 15 Pro or later), one-on-one calls, 10 languages (English UK/US, French, German, Italian, Brazilian Portuguese, Spanish, Chinese simplified and traditional, Japanese, Korean), translated captions"
    why: "From Apple's iPhone User Guide and support.apple.com/123720 on 2026-12-06; re-check on publish day"
  - claim: "WhatsApp has no built-in call translation; its translation feature covers messages in chats, groups and Channels"
    why: "From the WhatsApp blog (2025-09-23) on 2026-12-06; the help center page wasn't reachable; re-check WhatsApp's help center and release notes on publish day"
  - claim: "iPhone Live Captions transcribes spoken audio in any app, so it may caption a WhatsApp call"
    why: "Apple says 'any app, such as FaceTime or Podcasts' but doesn't name WhatsApp; not tested on a real device"
  - claim: "Since iOS 26, Apple lets calling apps offer system call translation (CallKit CXSetTranslatingCallAction); whether a given app supports it is up to the app"
    why: "From Apple's developer documentation on 2026-12-06; no app other than Apple's was checked"
  - claim: "Samsung Live Translate works in WhatsApp, Messenger, Instagram, Signal, Line, WeChat, Telegram, Meet and KakaoTalk calls; select Galaxy devices on One UI 6.1 or later; Settings > Galaxy AI > Call assist > Live translate in other apps"
    why: "From Samsung US support on 2026-12-06; the menu path is from Samsung's regional pages, re-check on publish day"
  - claim: "CatchLine can't hear a FaceTime or WhatsApp call on the iPhone it runs on"
    why: "Follows from the help page (iOS doesn't let apps hear call audio); not tested with FaceTime or WhatsApp on a real device"
  - claim: "CatchLine captions a call played on speaker from a laptop or another phone in Captions mode, with the translation in large text and the original in small grey text underneath, in 60 languages; button names Settings, Keywords, Start, Stop, Export"
    why: "From the App Store description and the help page; not tried on a real device for this page"
  - claim: "CatchLine doesn't speak into calls; for in-person conversations, Face to Face mode reads your sentence aloud in the other person's language"
    why: "Checked 2026-12-09 against the 2.0.1 release code; not tried on a real device for this page"
related: [/features, /download, /faq, /pricing]
updated: 2027-01-19
publish_on: 2027-01-19   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# Can WhatsApp or FaceTime Calls Be Translated or Captioned?

FaceTime can do both: Live Captions shows captions during a FaceTime video call, and on an iPhone with Apple Intelligence, Live Translation shows translated captions in about 10 languages. WhatsApp translates messages, not calls. To translate a WhatsApp call, use Galaxy AI Live Translate on a supported Samsung phone, or play the call on speaker from a laptop or another phone and let CatchLine on your iPhone show captions with a translation.

**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.** CatchLine is an independent app; Apple, Meta and Samsung don't make or endorse it. Facts about their features come from their own pages, checked Dec 6, 2026.

> **Who this is for:** People who make FaceTime or WhatsApp calls with someone who speaks another language, or who need captions to follow those calls.
> **Not for you if:** The call is a regular phone call on your own iPhone; use Live Captions or Live Translation in the Phone app instead. If you're deaf or hard of hearing in the US and mostly need captions on phone calls, free IP CTS caption apps such as InnoCaption, CaptionCall, ClearCaptions, Rylo and Rogervoice fit better if you qualify.

## Can each app caption or translate calls?

FaceTime has both captions and translation built in; WhatsApp has neither for calls.

| Call app | Captions | Translation |
|---|---|---|
| FaceTime on iPhone | Yes, Live Captions during video calls | Yes, Live Translation on Apple Intelligence iPhones, one-on-one calls, 10 languages |
| Phone app on iPhone | Yes, Live Captions | Yes, Live Translation on Apple Intelligence iPhones |
| WhatsApp on iPhone | Not from WhatsApp itself | No; WhatsApp translates messages only |
| WhatsApp on a Galaxy phone | Not from WhatsApp itself | Yes, through Galaxy AI Live Translate on supported phones |
| Any call on another device, on speaker | Yes, with CatchLine on your iPhone | Yes, with CatchLine, 60 languages |

## How do I turn on captions in FaceTime?

FaceTime has Live Captions built in. Apple's steps:

1. During a video call in the FaceTime app, tap the screen to show the controls.
2. Tap the More button, then tap Live Captions.
3. A window near the top of the screen shows the call as text, with who's speaking.
4. To stop, tap the screen, tap the More button, then tap Stop next to Live Captions.

Live Captions isn't available in every language or region. Apple says its accuracy may vary and it shouldn't be relied on in high-risk or emergency situations. It also uses more battery.

Captions show the language being spoken. They don't translate on their own; that's what Live Translation adds.

## Can FaceTime translate a call?

Yes, on an iPhone with Apple Intelligence (iPhone 15 Pro or later). Apple's Live Translation shows the other person's words as translated captions on your screen as they speak.

Apple lists it for one-on-one FaceTime calls in English (UK, US), French, German, Italian, Brazilian Portuguese, Spanish (Spain), Chinese (simplified and traditional), Japanese and Korean. You need to download the two languages first. Apple says Live Translation runs entirely on the device.

During a FaceTime call, tap More, then Live Translation, choose the language to translate from, and tap Start Translation. Apple's FaceTime guide also says that with Live Captions on during the call, captions are translated automatically into your preferred language when the caller speaks another language.

If your iPhone doesn't support Apple Intelligence, or your language isn't on the list, FaceTime can't translate the call itself.

## Can WhatsApp translate calls?

No. WhatsApp's translation feature, announced in September 2025, translates messages in chats, groups and Channels, not voice or video calls. Translations happen on your phone.

For a WhatsApp call, the options come from your phone or a second device:

- **Galaxy phones:** Samsung says Galaxy AI Live Translate works in WhatsApp calls on select phones with One UI 6.1 or later, along with Messenger, Instagram, Signal, Line, WeChat, Telegram, Meet and KakaoTalk. Turn it on under Settings, Galaxy AI, Call assist, Live translate in other apps.
- **iPhone captions:** Apple says Live Captions transcribes spoken audio in any app, using the iPhone Audio option. Apple doesn't name WhatsApp, so test it on a short call. It doesn't translate.
- **Other calling apps on iPhone:** since iOS 26, Apple lets calling apps plug into its call translation. Whether an app offers it is up to that app.
- **A second device:** play the call on speaker and use CatchLine, below.

## How do I use CatchLine with a WhatsApp or FaceTime call?

Run the call on another device with the sound on speaker, and let CatchLine on your iPhone listen:

1. Start the WhatsApp or FaceTime call on a laptop, a tablet or another phone, and turn the volume up.
2. Open CatchLine on your iPhone and choose Captions at the top. In Settings, choose the language you're listening to and the language to translate into. Add names under Keywords.
3. Put your iPhone near the speaker and tap Start.
4. Read each line in your language in large text, with the original in small grey text underneath, and talk into the other device as usual.
5. Tap Stop when the call ends, then Export if you want the text with timestamps.

CatchLine can't hear a FaceTime or WhatsApp call on the iPhone it runs on, because iOS keeps call audio away from apps. On calls, CatchLine shows text only: the other person doesn't hear a translation. For talking with someone in person, CatchLine's [Face to Face mode](/face-to-face-translation) reads your sentence aloud in their language. It's free for 3 minutes a day; longer calls need CatchLine Pro.

## Frequently asked questions

**Does WhatsApp translate phone calls?**
No. WhatsApp translates messages, not voice or video calls. On select Galaxy phones, Samsung's Live Translate works in WhatsApp calls. On iPhone, play the call on speaker from another device and use CatchLine for captions with a translation.

**Does FaceTime have live captions?**
Yes. During a FaceTime video call, tap the screen, tap the More button, then tap Live Captions. Live Captions isn't available in every language or region.

**Can FaceTime live captions translate?**
Yes, on an iPhone with Apple Intelligence. Live Translation in FaceTime shows translated captions in one-on-one calls in 10 languages. On other iPhones, FaceTime captions show only the language being spoken.

**What is the best WhatsApp video call translator?**
On a supported Galaxy phone, Galaxy AI Live Translate is built in and works in WhatsApp calls. On iPhone, WhatsApp has no call translation; run the call on a laptop or another phone on speaker and use CatchLine on your iPhone to read a translation.

## Next steps

- [Best Apps to Translate Phone Calls, Compared](/compare/best-phone-call-translation-apps)
- [See what CatchLine does](/features)
- [Common questions about CatchLine](/faq)
- [CatchLine pricing](/pricing)
- [Download CatchLine](/download)
