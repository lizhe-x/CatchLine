"""从 App 自己的语言包抄出占位手机画面要用的界面字，写成 kit/appui.js（剧本第五版第 4 节：界面文字全部从 Localizable.xcstrings 抄，不自己翻）。

    python3 -I assets/video/tools/appui.py          重写 kit/appui.js
    python3 -I assets/video/tools/appui.py --check  只核对 kit/appui.js 和语言包一致（不一致退出码 1）

KEYS 是要用的键（App 源码里 String(localized:) 的英文原文，英文界面就用它本身）。语言名不在语言包里：App 用
Locale.localizedString(forLanguageCode:)（Languages.swift 的 name 再 localizedCapitalized，inlineName 原样），这里照 iOS 的输出写死在 NAMES。
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
XC = os.path.join(REPO, 'ios', 'Catchline', 'Resources', 'Localizable.xcstrings')
OUT = os.path.normpath(os.path.join(HERE, '..', 'kit', 'appui.js'))
UI = ['zh-Hans', 'es', 'en']

# 短名 → 语言包的键
KEYS = {
    'captions': 'Captions', 'f2f': 'Face to Face',                                   # 顶部切换（CaptionScreen.modePicker）
    'live': 'Live', 'ready': 'Ready', 'connecting': 'Connecting…',                   # 状态行（Captioner.Status.label）
    'auto': 'Auto', 'autoDetected': 'Auto · %@',                                     # 语言栏（LanguagePairDisplay、FaceToFace.theirLanguageLabel）
    'start': 'Start', 'stop': 'Stop',
    'capTitle': 'Listen to others', 'f2fTitle': 'Talk with someone in front of you',  # 空白区（ModeIntro）
    'capBody': 'Meetings, classes, videos, calls. Shows captions and translation only; the phone stays silent.',
    'f2fBody': 'You each speak your own language. Hold to speak, and the phone reads it aloud to them.',
    'capHow': 'Tap Start to begin listening.', 'capHowLive': 'Listening… start talking',
    'f2fHow': 'Hold the bar below and speak, or tap it to start listening.',
    'f2fHowLive': 'Hold the bar while you speak to have it read aloud. Their replies appear here.',
    'hold': 'Hold and Speak', 'tapListen': 'or tap to just listen',                  # 说话条（TalkBarLabel.make）
    'release': 'Release to say it aloud', 'releaseIn': 'Release to say it aloud in %@',
    'listening': 'Listening…', 'releaseSay': 'Release to say it', 'releaseSayIn': 'Release to say it in %@',
    'preparing': 'Preparing…', 'saying': 'Saying It Aloud…',
    'chooser': 'What do you want to do?',                                            # B 版的「你想做什么？」卡片（ModeChooser）
}
# Locale 给的语言名：name（语言栏，首字母大写）、inline（句子里，原样）
NAMES = {
    'zh-Hans': {'en': ('英语', '英语'), 'zh': ('中文', '中文'), 'es': ('西班牙语', '西班牙语')},
    'es': {'en': ('Inglés', 'inglés'), 'zh': ('Chino', 'chino'), 'es': ('Español', 'español')},
    'en': {'en': ('English', 'English'), 'zh': ('Chinese', 'Chinese'), 'es': ('Spanish', 'Spanish')},
}


def table():
    d = json.load(open(XC, encoding='utf-8'))['strings']
    out = {u: {} for u in UI}
    for short, key in KEYS.items():
        if key not in d:
            sys.exit(f'语言包里没有「{key}」：App 改了文案？先改 KEYS')
        loc = d[key].get('localizations', {})
        for u in UI:
            v = loc.get(u, {}).get('stringUnit', {}).get('value')
            if v is None and u == 'en':
                v = key                               # 英文界面：键本身就是原文
            if v is None:
                sys.exit(f'「{key}」没有 {u} 的译文')
            out[u][short] = v
    for u in UI:
        out[u]['names'] = {k: {'name': n, 'inline': i} for k, (n, i) in NAMES[u].items()}
    return out


def render(t):
    return ('/* 由 tools/appui.py 从 ios/Catchline/Resources/Localizable.xcstrings 抄出来的 App 界面字，别手改（改了跑 appui.py 重写）。\n'
            ' * 语言名不在语言包里，是 iOS Locale 的输出（appui.py 的 NAMES）。kit/phone.js 的占位画面用。 */\n'
            'window.APPUI = ' + json.dumps(t, ensure_ascii=False, indent=1) + ';\n')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); a = ap.parse_args()
    s = render(table())
    if a.check:
        ok = os.path.exists(OUT) and open(OUT, encoding='utf-8').read() == s
        print('kit/appui.js 和语言包一致' if ok else 'kit/appui.js 和语言包不一致：跑 python3 -I tools/appui.py'); sys.exit(0 if ok else 1)
    open(OUT, 'w', encoding='utf-8').write(s); print(f'{OUT}：{len(KEYS)} 个键 × {len(UI)} 种界面')


if __name__ == '__main__':
    main()
