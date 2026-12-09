---
id: troubleshooting-iphone-live-captions-not-working
type: troubleshooting
lang: en
path: /guides/troubleshooting/iphone-live-captions-not-working
title: "Live Captions Not Working on iPhone? Causes and Fixes"
description: "No Live Captions setting, nothing on calls or FaceTime, wrong language, captions that stop: what causes each on iPhone and how to fix it."
primary_question: "live captions not working on iphone"
question_ids: [E-060, E-056, E-057, E-058, E-065, E-600, E-601, E-602]
answer: >-
  When Live Captions isn't working on iPhone, the cause is usually one of five things: an iPhone older than
  iPhone 11, a language or region Apple doesn't cover, captions paused or set to the wrong audio source, a
  call setting that clears captions, or FaceTime captions not turned on inside the call. Check them in that
  order; each fix takes a minute or two. If you also need translation, CatchLine is a separate app that adds it.
who_for: "iPhone users whose built-in Live Captions is missing, blank, in the wrong language or stops, and who want the cause and the fix."
not_for: "You need a translation of the captions or your language isn't on Apple's list (a caption and translation app such as CatchLine fits better), or you're deaf or hard of hearing in the US and need dependable call captions (IP CTS services, free for eligible users, such as InnoCaption, CaptionCall, ClearCaptions, Rylo and Rogervoice)."
schema: [TechArticle, FAQPage, BreadcrumbList]
sources:
  - url: https://support.apple.com/guide/iphone/get-live-captions-of-spoken-audio-iphe0990f7bb/ios
    title: "iPhone User Guide: Get live captions of spoken audio"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/use-live-captions-and-live-translation-iphb41156356/ios
    title: "iPhone User Guide: Use Live Captions and Live Translation in FaceTime"
    checked: 2026-12-06
  - url: https://www.apple.com/ios/feature-availability/
    title: "Apple: iOS and iPadOS feature availability (Accessibility: Live Captions)"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/change-the-language-and-region-iphce20717a3/ios
    title: "iPhone User Guide: Change the language and region"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/update-ios-iph3e504502/ios
    title: "iPhone User Guide: Update iOS"
    checked: 2026-12-06
  - url: https://support.apple.com/guide/iphone/force-restart-iphone-iph8903c3ee6/ios
    title: "iPhone User Guide: Force restart iPhone"
    checked: 2026-12-06
  - url: https://apps.apple.com/us/app/id6821463028
    title: "App Store: CatchLine"
    checked: 2026-12-06
  - url: https://catchline.deskfox.cn/support.html
    title: "CatchLine help"
    checked: 2026-12-06
verify:
  - claim: "Live Captions: iPhone 11 or later; not available in all languages, countries or regions; Settings > Accessibility > Live Captions; Pause Listening, Microphone, iPhone Audio; window hides when no audio is detected; Keep Call Captions 1 Minute / 1 Hour and the two announcements"
    why: "From Apple's iPhone User Guide (iOS 27 version) on 2026-12-06; re-check on publish day"
  - claim: "Live Captions language list: 18 language regions on the feature availability page"
    why: "From apple.com/ios/feature-availability on 2026-12-06; Apple changes it with iOS updates"
  - claim: "FaceTime: Live Captions is turned on during a video call from the FaceTime controls; uses additional battery; not available in all languages or regions"
    why: "From Apple's FaceTime Live Captions guide on 2026-12-06; Apple's text shows an icon, not a button name, so the page avoids naming it"
  - claim: "Checking the iPhone's language and region (Settings > General > Language & Region) can matter for Live Captions"
    why: "Apple says Live Captions isn't available in all languages, countries or regions but doesn't say which iPhone setting decides it; this is a troubleshooting suggestion, not an Apple statement"
  - claim: "Another app using the microphone, or a call in progress, can interrupt Live Captions listening to the microphone"
    why: "Not documented by Apple and not tested on a real device; written as a step to try, not as a cause. Test before publishing or soften"
  - claim: "Resuming after Pause Listening is done by tapping Live Captions in the window again"
    why: "Apple's guide names Pause Listening but not the resume control; check on a real iPhone"
  - claim: "CatchLine: captions with a translation of each line in 60 languages, calls on speaker on another device, export with timestamps, free 3 minutes a day"
    why: "From the App Store description and help page; not tried on a real device for this page"
related: [/features, /faq, /download]
updated: 2027-01-21
publish_on: 2027-01-21   # 排期：这天以前 build_site.py 不发这篇
status: approved
---

# Live Captions Not Working on iPhone? Causes and Fixes

When Live Captions isn't working on iPhone, the cause is usually one of five things: an iPhone older than iPhone 11, a language or region Apple doesn't cover, captions paused or set to the wrong audio source, a call setting that clears captions, or FaceTime captions not turned on inside the call. Check them in that order; each fix takes a minute or two. If you also need translation, CatchLine is a separate app that adds it.

**CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.** CatchLine is an independent app; Apple doesn't make or endorse it. Everything below about Live Captions comes from Apple's iPhone User Guide and feature availability page, checked Dec 6, 2026.

> **Who this is for:** iPhone users whose built-in Live Captions is missing, blank, in the wrong language or stops, and who want the cause and the fix.
> **Not for you if:** You need a translation of the captions or your language isn't on Apple's list; a caption and translation app such as CatchLine fits better. If you're deaf or hard of hearing in the US and need dependable call captions, IP CTS services, free for eligible users, such as InnoCaption, CaptionCall, ClearCaptions, Rylo and Rogervoice, are built for that.

## Which fix matches my problem?

Find your symptom, then jump to the section below it.

| Symptom | Most likely cause | Fix |
|---|---|---|
| No Live Captions option in Settings | iPhone older than iPhone 11, or language or region not covered | Check your model, language and region; update iOS |
| Caption window is empty | Listening paused, wrong audio source, or no audio detected | Resume, then pick Microphone or iPhone Audio |
| Nothing on a phone call | Live Captions off before the call, or 1 Minute call setting | Turn it on first; choose 1 Hour to keep captions |
| Nothing on FaceTime | Captions not turned on inside the call | Turn on Live Captions from the FaceTime controls |
| Wrong words or wrong language | Language not on Apple's list, or noise | Check the list; move closer to the speaker |
| Captions stop after a while | Paused, or window hidden | Resume and restore the window; then try closing other audio apps |

## Why is there no Live Captions setting on my iPhone?

The setting only appears where Apple supports it. Apple says Live Captions is available on iPhone 11 or later and isn't available in all languages, countries or regions.

1. Check your model. Apple lists iPhone 11 or later, so earlier models don't have Live Captions.
2. Update iOS: open Settings, tap General, then tap Software Update.
3. Check your language and region: open Settings, tap General, then tap Language & Region. Apple doesn't say which of these settings decides availability, so compare them with the list in the language section below.
4. Look again in Settings, Accessibility, Live Captions.

If your iPhone is older than iPhone 11, no setting will add Live Captions. A caption app from the App Store is the way to get captions on that phone.

## Why is the Live Captions window empty?

An empty window usually means Live Captions is paused, is listening to the wrong source, or hears nothing. Apple's guide says the window hides itself when no audio is detected.

- **Paused:** Apple's pause control is in the window: tap Live Captions, then Pause Listening. If it was paused, tap Live Captions in the window again to resume listening.
- **Wrong source:** for people talking near you, tap Live Captions, then tap Microphone. For sound from a video, podcast or other app, tap Live Captions, then tap iPhone Audio.
- **Window hidden:** if you swiped the window away, tap the button Apple shows on screen to bring it back.
- **Too far away:** put the iPhone closer to the person talking, with the microphone uncovered.

Still nothing? Turn Live Captions off and on again in Settings, Accessibility, Live Captions, then restart the iPhone. If the iPhone isn't responding, Apple's force restart is: press and release volume up, press and release volume down, then hold the side button until the Apple logo appears.

## Why aren't Live Captions showing on my phone calls?

Turn on Live Captions before the call starts, then check the Keep Call Captions setting, because it decides what you can keep.

- **1 Minute:** captions are kept for up to one minute during the call and cleared when the call ends. You can't copy, screenshot or screen-record them. If your call captions vanish when you hang up, this is why.
- **1 Hour:** captions are kept for up to an hour after the call, and you can copy, screenshot and screen-record them. Everyone on the call hears "This call is being transcribed" at the start.

If you pause Live Captions or switch from 1 Hour to 1 Minute during a call, everyone hears "This call is no longer being transcribed." That isn't a fault; Apple designed it that way. To change the setting, open Settings, tap Accessibility, tap Live Captions, then tap Keep Call Captions.

## Why don't Live Captions work in FaceTime?

In FaceTime, you turn Live Captions on inside the call, not only in Settings. Apple's steps are for a video call:

1. During the FaceTime video call, tap the screen to show the FaceTime controls.
2. Open the controls menu and tap Live Captions.
3. A window near the top of the screen shows the words and who's speaking.

To hide it, tap the screen, open the same menu, then tap Stop next to Live Captions. Apple notes that FaceTime Live Captions isn't available in all languages or regions and uses additional battery, so a low battery is worth ruling out too.

## Why are the captions in the wrong language or full of mistakes?

Live Captions only transcribes the languages Apple lists, and it doesn't translate. Apple's feature availability page lists 18 language regions (checked Dec 6, 2026):

- Cantonese (China mainland, Hong Kong)
- English (Australia, Canada, India, Singapore, UK, US)
- French (Canada, France)
- German
- Japanese
- Korean
- Mandarin Chinese (China mainland, Taiwan)
- Spanish (Mexico, Spain, US)

If people are speaking Italian, Portuguese, Arabic or Hindi, for example, Live Captions isn't built for it. Apple's guide doesn't describe a way to add names or jargon either. For better results with a supported language, cut background noise, move closer to the speaker and use iPhone Audio for sound that plays on the iPhone. Apple also says the accuracy of Live Captions may vary and shouldn't be relied upon in high-risk or emergency situations.

## Why do Live Captions keep stopping?

Captions that stop are usually paused or hidden, not broken. Check the window for Pause Listening, and restore the window if you swiped it away. Apple hides the window when it detects no audio, so captions also pause in silences.

If captions stop when another app starts using sound, such as a voice recorder, a video call app or another caption app, close that app and try again. Apple doesn't document how Live Captions shares the microphone with other apps, so treat this as a step to try. If captions still stop, update iOS and restart the iPhone.

## When does a separate caption app help?

Live Captions is free and built in, so fix it first. A separate app helps only when Live Captions can't do the job: the speaker's language isn't on Apple's list, you need a translation of each line, or the conversation is on another device. CatchLine shows a translation of each line with the original underneath, in 60 languages, and can export the text with timestamps. CatchLine can't hear calls on the same iPhone, because iOS doesn't allow it; for a call, put it on speaker on another phone, a landline or a computer. CatchLine is free for 3 minutes a day.

## Frequently asked questions

**Why is live captions not working?**
Usually because the iPhone is older than iPhone 11, the language or region isn't supported, listening is paused, or the wrong source is selected. Check those in Settings, Accessibility, Live Captions, then update iOS and restart.

**Why are Live Captions not working on FaceTime?**
In FaceTime you turn captions on during the video call: tap the screen to show the controls, open the menu, then tap Live Captions. Apple says FaceTime Live Captions isn't available in all languages or regions.

**Why did my call captions disappear after the call?**
Keep Call Captions is set to 1 Minute, which clears captions when the call ends. Choose 1 Hour to keep them for up to an hour; everyone on the call then hears that it's being transcribed.

**Does Live Captions work in every language?**
No. Apple lists 18 language regions, including English, Spanish, French, German, Japanese, Korean, Mandarin and Cantonese. Live Captions doesn't translate.

## Next steps

- [How to Turn On iPhone Live Captions, and Their Limits](/guides/iphone-live-captions)
- [See what CatchLine does](/features)
- [Common questions about CatchLine](/faq)
- [CatchLine help](https://catchline.deskfox.cn/support.html)
- [Download CatchLine](/download)
