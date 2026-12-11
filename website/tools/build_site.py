"""Build the whole catchlineapp.com site into one folder, ready to upload.

Usage (from anywhere):  python3 -I website/tools/build_site.py --out <folder> [--as-of YYYY-MM-DD]
  A content page with publish_on: <day> in its front matter is built only from that day on (US Eastern; --as-of,
  or CATCHLINE_AS_OF, builds the site as it will be on another day). The daily publish rebuilds the site every
  weekday, so a scheduled article goes live by itself.

What it reads (all in this repo):
  website/pages/en|zh|es/*.html                      the 8 main pages (home, features, face-to-face-translation, pricing, download, faq,
                                                     about, website-privacy): English at /, Simplified Chinese at /zh/,
                                                     Spanish at /es/ (no articles there yet). Core keyword pages
                                                     (PILLARS below) are here too, each only in the languages that
                                                     have the file
  website/static/                                    styles, icons, App Store badges, share images
  website/content/en/<section>/<name>.md             published articles (Markdown + front matter, see
                                                     website/content/_template.md)
  website/content/zh/<section>/<name>.md             Chinese articles (_template.zh.md), at /zh/<section>/<name>. A
                                                     page may exist in one language only; the same <section>/<name>
                                                     in two languages is one page in two languages (hreflang pairs them)
  docs/marketing/website-sitemap.md                  page order (optional)
  infra/cdk.json                                     free / trial / paid allowances (optional, checked against
                                                     ALLOWANCE below when it is there)
website/content/backlog/ is never read: articles there are stock, not published.

What it writes: every page as HTML, a .md copy of every page, section home pages for sections that have articles
but no home page of their own, /sitemap pages, sitemap.xml (index) + sitemap-en.xml + sitemap-zh.xml + sitemap-es.xml,
llms.txt, /zh/llms.txt, /es/llms.txt, llms-full.txt, robots.txt, the IndexNow key file, a real 404 page.
Rules followed: docs/marketing/website-seo.md.

The main pages are HTML fragments: a <title>, a <meta name="description"> and a <main>. This script wraps them in
the shared head, top bar and footer, and fills in these placeholders:
  {{store}}        App Store link with this page's campaign tag (ct=site-<page>; ct=site-zh-<page> on /zh/,
                   ct=site-es-<page> on /es/)
  {{store:NAME}}   App Store link with ct=site-NAME
  {{badge}}        the official "Download on the App Store" badge, linking to {{store}}
  {{get}}          the download block (get): QR code + badge on a computer, one wide "Download free" button on a
                   phone or iPad (CSS only, works without JavaScript); links to {{store}}, the QR code to ct=…qr
  {{shot:NAME}}    address of the app screenshot static/shots/NAME.jpg (with its version, like asset_url)
  {{definition}}   the one-sentence definition (DEFINITION), in the page's language
  {{price_monthly}} {{price_yearly}} {{price_yearly_per_month}}
  {{free_daily_minutes}} {{trial_days}} {{trial_hours}} {{paid_monthly_hours}}
  {{privacy}} {{fair_use}} {{help}} {{email}}   links(): the app's own pages (APP_PAGES; zh: catchline.deskfox.cn)
  {{company}}      the seller name (COMPANY)
  {{try_demo}}     the "Try it" block (demo_block; empty until DEMO_API and TURNSTILE_SITE_KEY are set)
  {{try_link}}     the hero's "Try it here" button down to #try (try_link; empty when {{try_demo}} is)
  {{hero_video}}   the promo film under the home headline (hero_video; needs static/video/home-<lang>.mp4 and .jpg)
The build stops when a placeholder is left, when an English or Spanish page shows Chinese text, or when a QR code in
static/qr/ no longer encodes what store_url() gives (run website/tools/make_qr.py).
Standard library only.
"""
import argparse, datetime, hashlib, html, html.parser, json, os, pathlib, re, shutil, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parents[2]
WEB = REPO / 'website'
PAGES = WEB / 'pages'
STATIC = WEB / 'static'
CONTENT = WEB / 'content'
SITEMAP_MD = REPO / 'docs' / 'marketing' / 'website-sitemap.md'
CDK_JSON = REPO / 'infra' / 'cdk.json'
SITE = 'https://catchlineapp.com'
NAME = 'CatchLine'


def today_et():
    """Today on the US East Coast, the date scheduled articles go live by."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo('America/New_York')).date().isoformat()
    except Exception:
        return (datetime.datetime.utcnow() - datetime.timedelta(hours=5)).date().isoformat()


# A page whose front matter has publish_on: YYYY-MM-DD later than this date is left out everywhere
# (page, lists, sitemaps, llms.txt). --as-of or CATCHLINE_AS_OF overrides, for checking a future day.
AS_OF = os.environ.get('CATCHLINE_AS_OF') or today_et()

# code, url prefix, main page folder (website/pages/<x>), content folder (website/content/<x>)
LANGS = [('en', '', 'en', 'en'), ('zh-Hans', '/zh', 'zh', 'zh'), ('es', '/es', 'es', 'es')]
# Campaign tag start per language (plan.md 2.8): ct=site-<page>, site-zh-<page>, site-es-<page>.
CT = {'en': 'site-', 'zh-Hans': 'site-zh-', 'es': 'site-es-'}
CORE = ['home', 'features', 'face-to-face-translation', 'pricing', 'download', 'faq', 'about', 'website-privacy']
# face-to-face-translation: core keyword page K3 (docs/marketing/keywords.md), added with app 2.0.1 (Face to Face mode).
# More core keyword pages: website/pages/<en|zh|es>/<slug>.html, built like a main page but only in the languages that
# have the file (owner, 2026-12-09: Chinese first). Slug -> short name for the footer; a new one needs a line here.
PILLARS = {
    'live-translation-app': {'en': 'Live translation', 'zh-Hans': '实时翻译', 'es': 'Traducción en vivo'},  # K1
    'live-captions-app': {'en': 'Live captions', 'zh-Hans': '实时字幕', 'es': 'Subtítulos en vivo'},  # K2
    'meeting-translation': {'en': 'Meeting translation', 'zh-Hans': '会议翻译', 'es': 'Traducción de reuniones'},  # K4
}  # Spanish: AI translation (website-seo.md 4)
# The app's own support, privacy and fair use pages (owner, 2026-12): English and Chinese on one page, so each has one
# address. The app (2.0.3 on) and the App Store link to them: never rename them.
APP_PAGES = ['support', 'privacy', 'fair-use']

# ---------------------------------------------------------------- facts (only from the sources in website-seo.md 1)

COMPANY = 'Lengjie (Beijing) Technology Co., Ltd.'  # the seller; the App Store shows a lower-case b, the website uses B (2026-12-05)
# COMPANY already ends with a full stop: never put another one after it (the footer said "Ltd.." until 2026-12-05).
COMPANY_ZH = '棱界（北京）科技有限公司'  # the registered Chinese name (web/public/privacy.html), for Chinese pages
EMAIL = 'lengjie@getbot.me'                          # support address on catchline.deskfox.cn/support.html
APP_ID = '6821463028'
APP_STORE_PAGE = 'https://apps.apple.com/us/app/catchline-live-translator/id6821463028'
DEVELOPER_PAGE = 'https://apps.apple.com/us/developer/lengjie-beijing-technology-co-ltd/id6773654466'
# Campaign links (plan.md 2.8): App Store Connect › App Analytics › Acquisition › Campaigns counts downloads by ct=.
# Apple's link generator also adds pt=<provider token> (the same number for every app of the team; read from
# App Store Connect › App Analytics › Campaigns › Generate a Campaign Link on 2026-12-06).
APP_STORE_PT = '128959488'
OLD_SITE = 'https://catchline.deskfox.cn'           # stays, with the same three pages (plan.md 已定的事)
# Help, privacy policy and fair use of the app: APP_PAGES, but Chinese pages keep linking to catchline.deskfox.cn, the
# address in the app's China filing (owner, 2026-12).
APP_LINKS = {'help': '/support', 'privacy': '/privacy', 'fair_use': '/fair-use'}


def links(lang):
    old = {k: f'{OLD_SITE}{v}.html' for k, v in APP_LINKS.items()}
    return {**(old if lang == 'zh-Hans' else APP_LINKS), 'email': EMAIL}


# CatchLine's own social accounts (docs/marketing/social-accounts.md). Empty = nothing on the site. Once an account
# exists and has its first post, put its full https address here: it goes into the footer of every page and into
# Organization.sameAs, which is how search engines and AI connect the account to the app.
SOCIALS = {'YouTube': 'https://www.youtube.com/@catchlineapp', 'X': 'https://x.com/catchlineapp', 'Instagram': 'https://www.instagram.com/catchlineapp/', 'TikTok': 'https://www.tiktok.com/@catchlineapp', 'Facebook': 'https://www.facebook.com/catchlineapp'}
FOLLOW_LABEL = {'en': 'Follow', 'zh-Hans': '关注我们', 'es': 'Síguenos'}
# US App Store prices of the in-app purchases, read from the App Store page on 2026-12-05. Other storefronts
# have their own prices; every page that shows these says so.
PRICES = {'monthly': '9.99', 'yearly': '59.99', 'currency': 'USD', 'checked': '2026-12-05'}
# Allowances (infra/cdk.json catchline:appStore; fair-use.html). Checked against cdk.json when the repo has it.
ALLOWANCE = {'freeDailySeconds': 180, 'trialSeconds': 10800, 'paidMonthlySeconds': 144000, 'trialDays': 7}
MIN_OS = 'iOS 18'

# "Try it" block on the home pages (website/README.md, 试用功能). Until both are set: no block, no try-demo.js, the
# site builds as before. DEMO_API is the CatchlineWebsiteDemo stack's DemoApiUrl output; TURNSTILE_SITE_KEY is the
# Turnstile widget's site key (public by design: it is in every page). The Turnstile secret never comes here: it
# lives in SSM (/catchline/turnstile-secret). For a local preview, CATCHLINE_DEMO_API and CATCHLINE_TURNSTILE_SITE_KEY
# override these (TURNSTILE_SITE_KEY "fake" skips Turnstile; tools/fake_demo_api.py is a fake endpoint).
DEMO_API = 'https://ffequpm7hietjjmtei23eo6w3m0anbrt.lambda-url.us-east-1.on.aws/'  # CatchlineWebsiteDemo.DemoApiUrl (deployed 2026-12-05)
TURNSTILE_SITE_KEY = '0x4AAAAAAGhkzHX3yvY1htAv'  # widget for catchlineapp.com, Invisible (2026-12-05)
DEMO_MAX_SECONDS = 30  # infra/cdk.json catchline:websiteDemo.maxSeconds
# Translation targets offered in the block (Soniox language codes), in the page's language (en, zh-Hans, es).
DEMO_TARGETS = [('zh', 'Chinese', '中文', 'chino'), ('en', 'English', '英语', 'inglés'),
                ('es', 'Spanish', '西班牙语', 'español'), ('ja', 'Japanese', '日语', 'japonés'),
                ('ko', 'Korean', '韩语', 'coreano'), ('fr', 'French', '法语', 'francés'), ('de', 'German', '德语', 'alemán'),
                ('pt', 'Portuguese', '葡萄牙语', 'portugués'), ('it', 'Italian', '意大利语', 'italiano'),
                ('ru', 'Russian', '俄语', 'ruso'), ('ar', 'Arabic', '阿拉伯语', 'árabe'), ('hi', 'Hindi', '印地语', 'hindi'),
                ('vi', 'Vietnamese', '越南语', 'vietnamita'), ('th', 'Thai', '泰语', 'tailandés'),
                ('id', 'Indonesian', '印尼语', 'indonesio'), ('tr', 'Turkish', '土耳其语', 'turco')]
# The target selected in the HTML: Chinese on / and /zh/, Spanish on /es/. On / try-demo.js then follows the
# browser language.
DEMO_DEFAULT = {'en': 'zh', 'zh-Hans': 'zh', 'es': 'es'}


def demo_config():
    """(api, site key) when the block is switched on, else None."""
    api = os.environ.get('CATCHLINE_DEMO_API') or DEMO_API
    key = os.environ.get('CATCHLINE_TURNSTILE_SITE_KEY') or TURNSTILE_SITE_KEY
    return (api, key) if api and key else None


def demo_block(lang):
    """The "Try it" section for a home page, or '' when it is not configured. Hidden until try-demo.js runs, so
    the .md copy and visitors without JavaScript don't get a button that can't work."""
    cfg = demo_config()
    if not cfg:
        return ''
    zh, es = lang == 'zh-Hans', lang == 'es'
    sec = DEMO_MAX_SECONDS
    col = {'en': 1, 'zh-Hans': 2, 'es': 3}[lang]
    opts = ''.join(f'<option value="{t[0]}"' + (' selected' if t[0] == DEMO_DEFAULT[lang] else '') + f'>{t[col]}</option>'
                   for t in DEMO_TARGETS)
    privacy = ('<a href="/website-privacy">'  # /zh or /es is added with the rest of the page's links
               + {'en': 'Website privacy notice', 'zh-Hans': '网站隐私说明', 'es': 'Aviso de privacidad del sitio web'}[lang]
               + '</a>')
    if zh:
        head = ('<h2>用你自己的声音试一试</h2>'
                f'<p class="sub">对着电脑或手机说几句话，最长 {sec} 秒，看字幕和翻译出得有多快。英文、中文都行。</p>')
        consent = (f'<p class="try-note">你的声音会发送到美国的语音识别服务处理。CatchLine 不保存音频，最长 {sec} 秒。'
                   f'{privacy}</p>'
                   '<label class="try-agree-row"><input type="checkbox" class="try-agree"> '
                   '我已了解并同意：把这段声音发送到美国的语音识别服务处理。</label>')
        label, start, src_h, tgt_h = '翻译成', '开始', '原文', '翻译'
        done = (f'<p><strong>这就是 CatchLine。</strong>App 里没有 {sec} 秒的限制，每天免费 '
                f'{ALLOWANCE["freeDailySeconds"] // 60} 分钟，锁屏也能继续出字幕。</p>')
    elif es:  # like the English block: no tick box (only /zh/ asks for separate consent)
        head = ('<h2>Pruébalo con tu propia voz</h2>'
                f'<p class="sub">Di unas frases, hasta {sec} segundos, y mira qué tan rápido aparecen los subtítulos y '
                'la traducción. Habla en inglés o en otro idioma que conozcas.</p>')
        consent = (f'<p class="try-note">Tu voz se envía a un servicio de reconocimiento de voz en Estados Unidos '
                   f'para procesarla. CatchLine no guarda el audio. Hasta {sec} segundos. {privacy}</p>')
        label, start, src_h, tgt_h = 'Traducir al', 'Empezar', 'Lo que dijiste', 'Traducción'
        done = (f'<p><strong>Eso fue CatchLine.</strong> La app no tiene el límite de {sec} segundos: '
                f'{ALLOWANCE["freeDailySeconds"] // 60} minutos gratis cada día, y sigue funcionando con la pantalla '
                'bloqueada.</p>')
    else:
        head = ('<h2>Try it with your own voice</h2>'
                f'<p class="sub">Say a few sentences, up to {sec} seconds, and see how fast the captions and '
                'translation appear. Speak English or another language you know.</p>')
        consent = (f'<p class="try-note">Your voice is sent to a speech recognition service in the United States '
                   f'to be processed. CatchLine does not store the audio. Up to {sec} seconds. {privacy}</p>')
        label, start, src_h, tgt_h = 'Translate into', 'Start', 'What you said', 'Translation'
        done = (f'<p><strong>That was CatchLine.</strong> The app has no {sec}-second limit: '
                f'{ALLOWANCE["freeDailySeconds"] // 60} free minutes every day, and it keeps going with the screen '
                'locked.</p>')
    api, key = cfg
    store = get(lang, store_url(CT[lang] + 'try'), 'try')
    return (f'<section class="band try" id="try" hidden data-try-api="{esc(api)}" data-try-sitekey="{esc(key)}" '
            f'data-try-lang="{lang.split("-")[0]}">\n<div class="wrap">\n{head}\n'
            '<div class="try-box">\n'
            f'<div class="try-controls"><label class="try-lang">{label} <select class="try-target">{opts}</select></label>'
            f'<button type="button" class="try-start">{start}</button>'
            '<span class="try-timer" aria-live="off"></span></div>\n'
            f'{consent}\n'
            '<div class="try-turnstile"></div>\n'
            '<p class="try-status" role="status" aria-live="polite"></p>\n'
            '<div class="try-screen" aria-live="polite">'
            f'<div class="try-src"><span class="try-label">{src_h}</span><span class="f"></span><span class="p"></span></div>'
            f'<div class="try-tgt"><span class="try-label">{tgt_h}</span><span class="f"></span><span class="p"></span></div>'
            '</div>\n'
            f'<div class="try-done" hidden>{done}{store}</div>\n'
            '</div>\n</div>\n</section>\n'
            f'<script src="{asset_url("try-demo.js")}" defer></script>')

def try_link(lang):
    """The hero's "Try it here" button, a link down to the "Try it" block (#try), or '' when the block is not
    configured. Hidden like the block: try-demo.js shows both, so it never points at a hidden section."""
    if not demo_config():
        return ''
    text = {'en': f'Try it here for {DEMO_MAX_SECONDS} seconds', 'zh-Hans': f'在网页上试 {DEMO_MAX_SECONDS} 秒',
            'es': f'Pruébalo aquí {DEMO_MAX_SECONDS} segundos'}[lang]  # Spanish: AI translation (website-seo.md 4)
    return f'<a class="btn light try-jump" href="#try" hidden>{text}</a>'


# The promo film under the home page headline: version B of film v5 (docs/marketing/video/script-v5.md 2.5), with
# narration; the owner picked it for the home page on 2026-12-09. The owner (2026-12-06): like apple.com, the film
# must be on the first screen; a language gets it once its render exists and keeps the drawn phone until then. A home
# page that uses {{hero_video}} needs static/video/home-<lang>.mp4 and .jpg (the first frame, shown until the film
# plays).
HERO_VIDEO_LABEL = {
    'en': 'Promo film: in an English video meeting she stands her iPhone by the screen, and each line appears as '
          'captions with the translation. The phone stays silent and she answers herself. At a restaurant she switches '
          'to Face to Face, holds the button and speaks her own language; the iPhone says it aloud in English, and the '
          'reply appears in her language. The other person does not need the app. 60 languages, recognized automatically.',
    'zh-Hans': '宣传片：英文视频会议里，她把 iPhone 立在屏幕前，对方说的每句话变成字幕和中文翻译；手机不出声，她自己回答。'
               '到了餐厅切到面对面，按住说中文，iPhone 用英语读给服务员听，服务员的回答变成她的中文字幕。'
               '对方不用装 App。60 种语言，自动认出来。',
    'es': 'Vídeo: en una reunión en inglés, ella pone el iPhone frente a la pantalla y cada frase aparece como subtítulo '
          'con la traducción. El teléfono no emite sonido y responde ella misma. En un restaurante cambia a Cara a cara, '
          'mantiene pulsado el botón y habla en su idioma; el iPhone lo dice en inglés y la respuesta aparece en su idioma. '
          'La otra persona no necesita la app. 60 idiomas, reconocidos automáticamente.',  # AI translation (website-seo.md 4)
}


SOUND_LABEL = {  # the speaker button on the film: (turn sound on, turn sound off, note shown while the sound is on)
    # The note: the owner wants AI voices declared (2026-12-05); the end card says it too, but someone who turns
    # the sound on midway may never reach the end card. Film v5 (2026-12-09) has Chinese and Spanish voices too.
    'en': ('Turn sound on', 'Turn sound off', 'All voices are AI-generated'),
    'zh-Hans': ('打开声音', '关闭声音', '配音均为 AI 合成'),
    'es': ('Activar sonido', 'Silenciar', 'Voces generadas con IA'),  # AI translation (website-seo.md 4)
}
WATCH_LABEL = {  # the big button on the film while it is silent; two parts, one under the other on a phone
    'en': ('Watch with', 'sound (1 min)'),
    'zh-Hans': ('开声音，', '看 1 分钟讲解'),
    'es': ('Ver con sonido', '(1 min)'),  # AI translation (website-seo.md 4)
}
PLAYER_LABEL = {  # (play, pause, seek, full screen) for the film's control bar (owner, 2026-12-09)
    'en': ('Play', 'Pause', 'Seek', 'Full screen'),
    'zh-Hans': ('播放', '暂停', '进度', '全屏'),
    'es': ('Reproducir', 'Pausar', 'Progreso', 'Pantalla completa'),  # AI translation (website-seo.md 4)
}
SPEAKER = ('<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
           'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 5 6 9H3v6h3l5 4z" '
           'fill="currentColor"/><g class="on"><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/>'
           '</g><g class="off"><path d="m16 9 6 6"/><path d="m22 9-6 6"/></g></svg>')
PLAY_ICON = ('<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="currentColor">'
             '<path class="on" d="M7 4.5v15l13-7.5z"/><g class="off"><rect x="6" y="4.5" width="4" height="15" rx="1"/>'
             '<rect x="14" y="4.5" width="4" height="15" rx="1"/></g></svg>')
FULL_ICON = ('<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5'
             'M9 20H4v-5"/></svg>')


def has_audio(path):
    """True when an MP4 has a sound track: a 'hdlr' box whose handler type is 'soun'."""
    return re.search(rb'hdlr.{8}soun', path.read_bytes(), re.S) is not None


# The film's player script. Muted + playsinline + loop: iPhone Safari autoplays it. The owner (2026-12-09) wants a
# progress bar, pause and full screen: a small control bar along the bottom (play/pause, seek, time, sound, full
# screen), always shown on touch screens and on hover / focus / pause with a mouse. With "reduce motion" on, the film
# waits on its first frame for the play button. Sound (owner, 2026-12-06): silent by default; the first time the
# speaker is turned on, the film starts from the beginning so the whole conversation is heard. The big "watch with
# sound" button (owner, 2026-12-10: most people never found the speaker) always starts from the beginning. It is there
# whenever the film is silent and gone while it has sound, also when paused. With sound the film plays once, then goes
# back to the silent loop, so the narration doesn't repeat on and on. Full screen: the
# figure itself (our bar stays); iPhone Safari can only put the <video> in its own player, so it uses that.
HERO_PLAYER_JS = """<script>(function(){var f=document.querySelector(".hero-video"),v=f&&f.querySelector("video");
if(!v)return;var q=function(s){return f.querySelector(s)},pb=q(".hv-play"),sk=q(".hv-seek"),tm=q(".hv-time"),
sb=q(".hv-sound"),wb=q(".hv-watch"),fb=q(".hv-full"),heard=false;
function play(){var p=v.play();if(p&&p.catch)p.catch(function(){});}
function mmss(t){t=Math.max(0,Math.floor(t||0));return Math.floor(t/60)+":"+("0"+t%60).slice(-2);}
function paint(){var on=!v.paused;f.classList.toggle("is-paused",!on);pb.setAttribute("aria-pressed",on?"true":"false");
pb.setAttribute("aria-label",on?pb.dataset.off:pb.dataset.on);}
function tick(){var d=v.duration||0,r=d?v.currentTime/d:0;sk.value=Math.round(r*1000);sk.style.setProperty("--p",(r*100)+"%");
tm.textContent=mmss(v.currentTime)+" / "+mmss(d);}
if(matchMedia("(prefers-reduced-motion: reduce)").matches){v.removeAttribute("autoplay");v.pause();}
v.addEventListener("play",paint);v.addEventListener("pause",paint);v.addEventListener("timeupdate",tick);
v.addEventListener("loadedmetadata",tick);paint();tick();
pb.addEventListener("click",function(){if(v.paused)play();else v.pause();});
v.addEventListener("click",function(){if(v.paused)play();else v.pause();});
sk.addEventListener("input",function(){if(v.duration)v.currentTime=sk.value/1000*v.duration;tick();});
function snd(){var on=!v.muted;v.loop=!on;sb.setAttribute("aria-pressed",on?"true":"false");
sb.setAttribute("aria-label",on?sb.dataset.off:sb.dataset.on);wb.hidden=on;}
function loud(first){heard=true;v.muted=false;if(first)v.currentTime=0;snd();play();}
if(sb){snd();v.addEventListener("volumechange",snd);
sb.addEventListener("click",function(){if(v.muted)loud(!heard);else{v.muted=true;snd();}});
wb.addEventListener("click",function(e){loud(true);if(!e.detail)pb.focus({preventScroll:true});});
v.addEventListener("ended",function(){v.muted=true;snd();v.currentTime=0;play();});}
fb.addEventListener("click",function(){var d=document;if(d.fullscreenElement||d.webkitFullscreenElement){
(d.exitFullscreen||d.webkitExitFullscreen).call(d);return;}
var r=f.requestFullscreen||f.webkitRequestFullscreen;if(r){var p=r.call(f);if(p&&p.catch)p.catch(function(){});}
else if(v.webkitEnterFullscreen){v.webkitEnterFullscreen();}});})();</script>""".replace('\n', '')


def hero_video(lang):
    code = {'en': 'en', 'zh-Hans': 'zh', 'es': 'es'}[lang]
    mp4, jpg = f'video/home-{code}.mp4', f'video/home-{code}.jpg'
    missing = [n for n in (mp4, jpg) if not (STATIC / n).is_file()]
    if missing:
        problems.append(f'{{{{hero_video}}}} on the {lang} home page needs static/{", static/".join(missing)}')
        return ''
    play, pause, seek, full = PLAYER_LABEL[lang]
    snd = note = watch = ''
    if has_audio(STATIC / mp4):
        on, off, nt = SOUND_LABEL[lang]
        snd = (f'<button type="button" class="hv-btn hv-sound" aria-pressed="false" aria-label="{esc(on)}" '
               f'data-on="{esc(on)}" data-off="{esc(off)}">{SPEAKER}</button>')
        note = f'<span class="hv-note">{esc(nt)}</span>'
        a, b = WATCH_LABEL[lang]
        gap = '' if lang == 'zh-Hans' else ' '
        watch = f'<button type="button" class="hv-watch" hidden>{SPEAKER}<span><span>{esc(a)}</span>{gap}<span>{esc(b)}</span></span></button>'
    bar = (f'<div class="hv-bar">'
           f'<button type="button" class="hv-btn hv-play" aria-pressed="true" aria-label="{esc(pause)}" '
           f'data-on="{esc(play)}" data-off="{esc(pause)}">{PLAY_ICON}</button>'
           f'<input type="range" class="hv-seek" min="0" max="1000" step="1" value="0" aria-label="{esc(seek)}">'
           f'<span class="hv-time">0:00 / 0:00</span>{snd}'
           f'<button type="button" class="hv-btn hv-full" aria-label="{esc(full)}">{FULL_ICON}</button></div>')
    # role="img" + label: screen readers and the .md copy get one line about it.
    return (f'<figure class="hero-video"><div role="img" aria-label="{esc(HERO_VIDEO_LABEL[lang])}">'
            f'<video src="{asset_url(mp4)}" poster="{asset_url(jpg)}" width="1920" height="1080" '
            f'autoplay muted loop playsinline preload="auto"></video></div>{watch}{note}{bar}</figure>\n' + HERO_PLAYER_JS)


# The one-sentence definition (website-seo.md 5.2). The English sentence is the single source for code:
# lint_article.py imports it from here. The same sentence, word for word, is in website/content/_template.md,
# .claude/skills/website-article/SKILL.md and docs/marketing/website-seo.md; lint_article.py stops when one of
# them differs. To change it: grep -rl for the old sentence and replace it in every file the grep lists.
DEFINITION = {
    'en': 'CatchLine is an iPhone app that shows live captions and translations of the speech around you: meetings, interviews, calls on speaker, and face-to-face conversations.',  # noqa: E501 (one line, so a grep finds it)
    'zh-Hans': 'CatchLine 是一款 iPhone App，为你身边的语音实时显示字幕和翻译：会议、面试、开外放的电话、面对面交谈都能用。',
    # Spanish: AI translation of the English sentence, to be checked by a native speaker before going live (website-seo.md 4).
    'es': 'CatchLine es una app para iPhone que muestra subtítulos y traducciones en tiempo real de lo que se habla a tu alrededor: reuniones, entrevistas, llamadas en altavoz y conversaciones cara a cara.',  # noqa: E501
}
KEY_FACTS = {
    'en': ['CatchLine listens through the iPhone microphone and shows captions within a second or two, translated into your language: the translation in large text, the original in small text underneath.',
           '60 languages to listen to or translate into.',
           'For iPhone. Requires iOS 18 or later.',
           'Best for English meetings (in person or remote), interviews, calls on speaker and face-to-face conversations: set the iPhone beside you.',
           'Two modes. Captions mode is silent: captions and a translation into your language. Face to Face reads your words aloud in the other person\'s language (hold to speak, the iPhone\'s built-in voice through the loudspeaker); their replies appear as captions in yours. It never suggests answers.',
           'iOS does not let apps hear phone-call audio on the same iPhone: put the call on speaker on another phone, or run CatchLine on a second device.',
           'Free: 3 minutes a day. CatchLine Pro, monthly or yearly: 40 hours a month (fair use), with a 7-day free trial that includes 3 hours. US prices: $9.99 a month or $59.99 a year; prices differ by country or region.',
           'No account, no sign-up, no ads. Audio is not stored on our servers.',
           f'CatchLine is made by {COMPANY} It is an independent app, not made by Apple.'],
    'zh-Hans': ['CatchLine 用 iPhone 的麦克风收音，一两秒内出字幕，翻成你的语言：译文是大字，原文是下面的小字。',
                '能听、能翻译的语言共 60 种。',
                '用于 iPhone。需要 iOS 18 或更高版本。',
                '最适合英文开会（现场或远程）、面试、开外放的电话和面对面交谈：把手机放在旁边。',
                '两种模式。字幕模式不出声：显示字幕和翻译成你的语言。面对面模式把你的话用对方的语言读出来（按住说话，用 iPhone 自带的语音从扬声器读出），对方的回答翻成你的语言显示成字幕。它从不提示答案。',
                'iOS 不允许 App 获取同一台 iPhone 上的通话声音：请在另一台手机上开外放，或者在第二台设备上用 CatchLine。',
                '免费版每天 3 分钟。CatchLine Pro 月付或年付，每月 40 小时（合理使用），新订阅有 7 天免费试用，含 3 小时。美国区价格：每月 9.99 美元或每年 59.99 美元，各国家和地区价格不同。',
                '不用注册账号，没有广告。音频不保存在我们的服务器上。',
                f'CatchLine 由 {COMPANY} 开发，是独立 App，不是 Apple 出品。'],
    'es': ['CatchLine escucha con el micrófono del iPhone y muestra subtítulos en uno o dos segundos, traducidos a tu idioma: la traducción en letra grande y el original en letra pequeña debajo.',
           '60 idiomas para escuchar o traducir.',
           'Para iPhone. Requiere iOS 18 o posterior.',
           'Ideal para reuniones en inglés (en persona o a distancia), entrevistas, llamadas en altavoz y conversaciones cara a cara: deja el iPhone a tu lado.',
           'Dos modos. El modo Subtítulos no emite sonido: muestra subtítulos y la traducción a tu idioma. Cara a cara lee tus palabras en voz alta en el idioma de la otra persona (mantén pulsado para hablar; voz integrada del iPhone por el altavoz) y sus respuestas aparecen como subtítulos en el tuyo. Nunca sugiere respuestas.',
           'iOS no permite que las apps oigan el audio de una llamada en el mismo iPhone: pon la llamada en altavoz en otro teléfono o usa CatchLine en un segundo dispositivo.',
           'Gratis: 3 minutos al día. CatchLine Pro, mensual o anual: 40 horas al mes (uso justo), con una prueba gratis de 7 días que incluye 3 horas. Precios en EE. UU.: US$9.99 al mes o US$59.99 al año; los precios varían según el país o la región.',
           'Sin cuenta, sin registro y sin anuncios. El audio no se guarda en nuestros servidores.',
           f'CatchLine es de {COMPANY}, y es una app independiente: no está hecha por Apple.'],
}

# sections: first path segment -> (label, one line about it). Order = order on /sitemap and in llms.txt.
SECTION_KEYS = ['', 'use-cases', 'guides', 'guides/troubleshooting', 'compare', 'learn', 'glossary']
SECTION_TEXT = {
    'en': {'': ('Product', 'The main pages: what CatchLine is, features, pricing, download, FAQ and about.'),
           'use-cases': ('Use cases', 'Situations where live captions and translation help, and how to set CatchLine up for each.'),
           'guides': ('Guides', 'Step-by-step how-tos for CatchLine.'),
           'guides/troubleshooting': ('Troubleshooting', 'What to do when captions are missing, late or in the wrong language.'),
           'compare': ('Compare', 'Honest comparisons of CatchLine with other ways to get live captions and translation.'),
           'learn': ('Learn', 'Answers to common questions about live captions and translation on iPhone.'),
           'glossary': ('Glossary', 'Short definitions of the terms used on this site.')},
    'zh-Hans': {'': ('产品', '主要的几页：CatchLine 是什么、功能、价格、下载、常见问题、关于。'),
                'use-cases': ('用法', '哪些场合用得上实时字幕和翻译，每种场合怎么用 CatchLine。'),
                'guides': ('教程', '一步一步用好 CatchLine。'),
                'guides/troubleshooting': ('排错', '没有字幕、字幕慢、识别错语言时怎么办。'),
                'compare': ('对比', '和其他实时字幕、翻译办法老实比一比。'),
                'learn': ('问答', '关于 iPhone 上实时字幕和翻译的常见问题。'),
                'glossary': ('名词解释', '这个网站上用到的词，一个一个说清楚。')},
    'es': {'': ('Producto', 'Las páginas principales: qué es CatchLine, funciones, precios, descarga, preguntas frecuentes y acerca de.'),
           'use-cases': ('Casos de uso', 'Situaciones en las que ayudan los subtítulos y la traducción en tiempo real, y cómo preparar CatchLine para cada una.'),
           'guides': ('Guías', 'Instrucciones paso a paso para CatchLine.'),
           'guides/troubleshooting': ('Solución de problemas', 'Qué hacer cuando los subtítulos no aparecen, llegan tarde o salen en otro idioma.'),
           'compare': ('Comparativas', 'Comparaciones honestas de CatchLine con otras formas de tener subtítulos y traducción en tiempo real.'),
           'learn': ('Aprende', 'Respuestas a preguntas comunes sobre subtítulos y traducción en tiempo real en el iPhone.'),
           'glossary': ('Glosario', 'Definiciones breves de los términos que usa este sitio.')},
}

UI = {
    'en': {'home': 'Home', 'updated': 'Last updated', 'team': 'CatchLine team', 'sources': 'Sources',
           'checked': 'checked', 'sitemap': 'Site map', 'sitemap_lede': 'Every page on the CatchLine website.',
           'faq_h': 'Frequently asked questions', 'locale': 'en_US', 'facts': 'Key facts:',
           'features': 'Features', 'pricing': 'Pricing', 'download': 'Download', 'faq': 'FAQ', 'about': 'About',
           'website-privacy': 'Website privacy', 'face-to-face-translation': 'Face to face translation',
           'help': 'Help', 'privacy': 'Privacy policy', 'fair_use': 'Fair use', 'contact': 'Contact',
           'product': 'Product', 'learn_col': 'Learn', 'company': 'Company', 'get': 'Get the app',
           'menu': 'Main', 'lang_name': 'English', 'lang_label': 'English', 'lang_menu': 'Language',
           'share_alt': 'CatchLine: Catch every line. Live captions and translation on iPhone.',
           'badge_alt': 'Download on the App Store', 'in_section': 'Pages in this section',
           'legal': (f'© 2026 {COMPANY} CatchLine is an independent app and is not made by Apple. '
                     'Apple, iPhone and App Store are trademarks of Apple Inc., registered in the U.S. and other countries. '
                     'App Store is a service mark of Apple Inc.'),
           'nf_title': 'Page not found', 'nf_text': "This page doesn't exist. It may have moved. Try one of these:"},
    'zh-Hans': {'home': '主页', 'updated': '最后更新', 'team': 'CatchLine 团队', 'sources': '来源',
                'checked': '核对于', 'sitemap': '网站地图', 'sitemap_lede': 'CatchLine 官网的所有页面。',
                'faq_h': '常见问题', 'locale': 'zh_CN', 'facts': '关键事实：',
                'features': '功能', 'pricing': '价格', 'download': '下载', 'faq': '常见问题', 'about': '关于',
                'website-privacy': '网站隐私说明', 'face-to-face-translation': '面对面翻译',
                'help': '帮助', 'privacy': '隐私政策', 'fair_use': '合理使用', 'contact': '联系我们',
                'product': '产品', 'learn_col': '了解更多', 'company': '公司', 'get': '下载 App',
                'menu': '主菜单', 'lang_name': '简体中文', 'lang_label': '中文', 'lang_menu': '语言',
                'share_alt': 'CatchLine：每一句都跟得上。iPhone 上的实时字幕和翻译。',
                'badge_alt': '在 App Store 下载', 'in_section': '这一栏的所有页面',
                'legal': (f'© 2026 {COMPANY_ZH}。CatchLine 是独立 App，不是 Apple 出品。'
                          'Apple、iPhone 和 App Store 是 Apple Inc. 在美国和其他国家和地区注册的商标。'),
                'nf_title': '找不到这一页', 'nf_text': '这一页不存在，可能换了地址。可以从这里接着看：'},
    'es': {'home': 'Inicio', 'updated': 'Última actualización', 'team': 'Equipo de CatchLine', 'sources': 'Fuentes',
           'checked': 'consultado el', 'sitemap': 'Mapa del sitio', 'sitemap_lede': 'Todas las páginas del sitio web de CatchLine.',
           'faq_h': 'Preguntas frecuentes', 'locale': 'es_US', 'facts': 'Datos clave:',
           'features': 'Funciones', 'pricing': 'Precios', 'download': 'Descargar', 'faq': 'Preguntas', 'about': 'Acerca de',
           'website-privacy': 'Privacidad del sitio web', 'face-to-face-translation': 'Traducción cara a cara',
           'help': 'Ayuda', 'privacy': 'Política de privacidad', 'fair_use': 'Uso justo', 'contact': 'Contacto',
           'product': 'Producto', 'learn_col': 'Aprende', 'company': 'Empresa', 'get': 'Descárgala',
           'menu': 'Principal', 'lang_name': 'Español', 'lang_label': 'Español', 'lang_menu': 'Idioma',
           'share_alt': 'CatchLine: Catch every line. Subtítulos y traducción en tiempo real en el iPhone.',
           'badge_alt': 'Descárgalo en el App Store', 'in_section': 'Páginas de esta sección',
           'legal': (f'© 2026 {COMPANY} CatchLine es una app independiente y no está hecha por Apple. '
                     'Apple, iPhone y App Store son marcas comerciales de Apple Inc., registradas en EE. UU. y otros países. '
                     'App Store es una marca de servicio de Apple Inc.'),
           'nf_title': 'Página no encontrada', 'nf_text': 'Esta página no existe. Puede que haya cambiado de dirección. Prueba con una de estas:'},
}
AI_BOTS = ['Googlebot', 'Bingbot', 'Applebot', 'Applebot-Extended', 'Google-Extended', 'GPTBot', 'OAI-SearchBot',
           'ChatGPT-User', 'ClaudeBot', 'Claude-SearchBot', 'Claude-User', 'PerplexityBot', 'Perplexity-User',
           'CCBot', 'Amazonbot', 'Amzn-SearchBot', 'DuckAssistBot', 'meta-externalagent', 'meta-webindexer',
           'meta-externalfetcher', 'MistralAI-User', 'MistralAI-Index']
# Names as CouchShip checked them against each vendor's crawler page on 2026-11-12. Re-check monthly: names change.

# IndexNow (indexnow.org): after each publish, indexnow.py tells Bing, Yandex, Naver, Seznam… which pages changed.
# The key is public by design (served as /<key>.txt); it only proves the ping comes from the site owner.
# 百度搜索资源平台 (ziyuan.baidu.com) site ownership tag, on the home pages only (added 2026-12-09; site there is
# https://www.catchlineapp.com, which redirects here). Public by design. Keep it: Baidu re-checks it.
BAIDU_VERIFY = 'codeva-u315lzShgq'
INDEXNOW_KEY = '3c0f2b7e9a5d4c18b6e1f07a92d4c5e3'  # gitleaks:allow (public by design, served as /<key>.txt)

LOGO = '/icon/catchline-512.png'
problems = []


def esc(s):
    return html.escape(s, quote=True)


def asset_url(name):
    """'/assets/site.css?v=<10 hex of its SHA-256>': the address changes whenever the file does, so a browser still
    holding the old copy (deploy.sh lets browsers keep .css and .js for a day) fetches the new one at once. The
    CloudFront functions and the S3 origin ignore the query; the build stays deterministic."""
    return f'/assets/{name}?v={hashlib.sha256((STATIC / name).read_bytes()).hexdigest()[:10]}'


def url_of(prefix, path):
    """'/zh', '/guides/x' -> '/zh/guides/x'; '' + '/' -> '/'."""
    return (prefix + path) if path != '/' else (prefix + '/')


def core_path(page):
    return '/' if page == 'home' else f'/{page}'


def pillars(lang):
    """The core keyword pages this language has, in PILLARS order."""
    folder = next(f for c, _, f, _ in LANGS if c == lang)
    return [p for p in PILLARS if (PAGES / folder / f'{p}.html').is_file()]


def default_url(lang_urls):
    """x-default: the English page, or for a page without one the first language of LANGS that has it."""
    return next(lang_urls[c] for c, _, _, _ in LANGS if c in lang_urls)


def width(s):
    """Display width the way search results cut titles: a CJK character or full-width punctuation counts 2."""
    return sum(2 if re.match(r'[ᄀ-ᅟ⺀-꓏가-힣豈-﫿︰-﹏＀-｠￠-￦]', ch) else 1
               for ch in s)


def store_url(ct):
    """App Store link with a campaign tag (plan.md 2.8). ct is at most 40 characters (Apple's limit)."""
    ct = re.sub(r'[^a-z0-9-]+', '-', ct.lower()).strip('-')[:40]
    pt = f'pt={APP_STORE_PT}&' if APP_STORE_PT else ''
    return f'https://apps.apple.com/app/apple-store/id{APP_ID}?{pt}ct={ct}&mt=8'


def allowance():
    """Allowances from infra/cdk.json when the repo has it, else ALLOWANCE. A difference stops the build: the site
    must say what the app does."""
    a = dict(ALLOWANCE)
    if CDK_JSON.is_file():
        store = json.loads(CDK_JSON.read_text(encoding='utf-8'))['context']['catchline:appStore']
        for k in ('freeDailySeconds', 'trialSeconds', 'paidMonthlySeconds'):
            if store.get(k) != a[k]:
                problems.append(f'infra/cdk.json {k} is {store.get(k)}, ALLOWANCE says {a[k]}: update the pages and ALLOWANCE')
    return a


def check_legal_text():
    """The privacy policy and the fair use policy also stay on catchline.deskfox.cn (web/public): both copies must say
    the same. Checked when the repo has that folder (the daily publish doesn't)."""
    def words(t):
        t = re.sub(r'<!--.*?-->|<head>.*?</head>|<title>.*?</title>|<header>.*?</header>|<footer.*?</footer>'
                   r'|<p><a href="#zh".*?</p>', ' ', t, flags=re.S)
        return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip()
    for page in ('privacy', 'fair-use'):
        old, new = REPO / 'web' / 'public' / f'{page}.html', PAGES / 'en' / f'{page}.html'
        if old.is_file() and new.is_file() and words(old.read_text(encoding='utf-8')) != words(new.read_text(encoding='utf-8')):
            problems.append(f'{new.relative_to(REPO)} and {old.relative_to(REPO)} say different things: legal text, keep them the same')


def fill(t, lang, page):
    """Replace the {{…}} placeholders of a main page or a content page."""
    a = allowance()
    ct = CT[lang] + page
    per_month = f'{float(PRICES["yearly"]) / 12:.2f}'.removesuffix('.00')  # 59.99 / 12 -> '5'
    vals = {'store': store_url(ct), 'definition': esc(DEFINITION[lang]),
            'price_monthly': PRICES['monthly'], 'price_yearly': PRICES['yearly'], 'price_yearly_per_month': per_month,
            'free_daily_minutes': str(a['freeDailySeconds'] // 60), 'trial_days': str(a['trialDays']),
            'trial_hours': str(a['trialSeconds'] // 3600), 'paid_monthly_hours': str(a['paidMonthlySeconds'] // 3600),
            'company': esc(COMPANY), **links(lang)}
    vals['badge'] = badge(lang, vals['store'])
    vals['get'] = get(lang, vals['store'])
    if '{{try_demo}}' in t:
        vals['try_demo'] = demo_block(lang)
    if '{{try_link}}' in t:
        vals['try_link'] = try_link(lang)
    if '{{hero_video}}' in t:
        vals['hero_video'] = hero_video(lang)
    t = re.sub(r'\{\{store:([a-z0-9-]+)\}\}', lambda m: store_url('site-' + m.group(1)), t)
    t = re.sub(r'\{\{shot:([a-z0-9-]+)\}\}', lambda m: shot_url(m.group(1)), t)
    return re.sub(r'\{\{([a-z_]+)\}\}', lambda m: vals.get(m.group(1), m.group(0)), t)


def badge(lang, href):
    """Apple's badge, unmodified artwork (static/badges, from Apple's marketing tools), black, at least 40 px tall,
    linking straight to the App Store page."""
    f = 'app-store-zh-Hans.svg' if lang == 'zh-Hans' else 'app-store-en.svg'
    return (f'<a class="store-badge" href="{esc(href)}"><img src="/assets/badges/{f}" alt="{UI[lang]["badge_alt"]}" '
            'width="150" height="50"></a>')


# The download block, {{get}} (owner, 2026-12-06, after maosika.com/app): a computer visitor scans a QR code with the
# iPhone camera, a phone (or iPad) visitor taps one wide button straight to the App Store. Which half shows is decided
# by CSS alone (site.css, "download block"): @media (hover: hover) and (pointer: fine) is a computer. Works without
# JavaScript. Spanish: AI translation, to be checked by a native speaker (website-seo.md 4).
GET = {
    'en': {'scan': 'Scan with your iPhone camera to download', 'btn': 'Download free', 'sub': 'Opens the App Store',
           'qr_alt': 'QR code: CatchLine on the App Store', 'bar_sub': 'Free for {m} minutes a day'},
    'zh-Hans': {'scan': '用 iPhone 相机扫码下载', 'btn': '免费下载', 'sub': '会打开 App Store',
                'qr_alt': '二维码：在 App Store 下载 CatchLine', 'bar_sub': '每天免费 {m} 分钟'},
    'es': {'scan': 'Escanea con la cámara del iPhone para descargarla', 'btn': 'Descargar gratis',
           'sub': 'Se abre el App Store', 'qr_alt': 'Código QR: CatchLine en el App Store',
           'bar_sub': 'Gratis {m} minutos al día'},
}
QR_MARK = 'encodes:'  # make_qr.py starts every SVG with "<!-- encodes: <address> -->"
_qr_checked = set()


def qr_src(lang):
    """Address of the pre-made QR code for this language (static/qr/app-<en|zh|es>.svg, made by make_qr.py because
    the daily publish Lambda has no QR library). Stops the build when the code no longer encodes
    store_url(CT[lang] + 'qr')."""
    name = 'qr/app-' + {'en': 'en', 'zh-Hans': 'zh', 'es': 'es'}[lang] + '.svg'
    f = STATIC / name
    if lang not in _qr_checked:
        _qr_checked.add(lang)
        want = store_url(CT[lang] + 'qr')
        m = re.search(r'<!-- ' + re.escape(QR_MARK) + r' (\S+) -->', f.read_text(encoding='utf-8')) if f.is_file() else None
        if not f.is_file():
            problems.append(f'static/{name} is missing: run website/tools/make_qr.py (needs segno)')
        elif not m or m.group(1) != want:
            problems.append(f'static/{name} encodes {m.group(1) if m else "(no address noted)"} but store_url() gives '
                            f'{want}: run website/tools/make_qr.py (needs segno)')
    return asset_url(name) if f.is_file() else ''


def get(lang, href, where=''):
    """The download block. Computer: the QR code on a white card, "scan with your iPhone camera", Apple's badge (not in
    the footer, where='foot'). Phone and iPad: one wide button to href with "opens the App Store" under its label.
    where ('hero', 'foot', 'try', ...) only adds a class for the layout."""
    g = GET[lang]
    size = 88 if where == 'foot' else 120
    desk = (f'<div class="get-desk"><span class="get-qr"><img src="{qr_src(lang)}" alt="{esc(g["qr_alt"])}" '
            f'width="{size}" height="{size}"></span>'
            f'<div class="get-desk-text"><p class="get-scan">{g["scan"]}</p>'
            + ('' if where == 'foot' else badge(lang, href)) + '</div></div>')
    btn = (f'<a class="get-btn" href="{esc(href)}"><span class="get-btn-main">{g["btn"]}</span> '
           f'<span class="get-btn-sub">{g["sub"]}</span></a>')
    return '<div class="get' + (f' get-{where}' if where else '') + f'">{desk}{btn}</div>'


def shot_url(name):
    """{{shot:NAME}}: static/shots/NAME.jpg, a real app screenshot (598 x 1300; tools/website-shots)."""
    if not (STATIC / 'shots' / f'{name}.jpg').is_file():
        problems.append(f'{{{{shot:{name}}}}} needs static/shots/{name}.jpg')
        return ''
    return asset_url(f'shots/{name}.jpg')


def fmt_date(d, lang):
    y, m, dd = (int(x) for x in d.split('-'))
    if lang == 'zh-Hans':
        return f'{y} 年 {m} 月 {dd} 日'
    if lang == 'es':
        return f'{dd} de ' + ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
                              'octubre', 'noviembre', 'diciembre'][m - 1] + f' de {y}'
    return datetime.date(y, m, dd).strftime('%b ') + f'{dd}, {y}'


# ---------------------------------------------------------------- front matter (the YAML subset the articles use)

def parse_front(text, where):
    if not text.startswith('---\n'):
        raise SystemExit(f'{where}: no front matter')
    end = text.index('\n---\n', 4)
    lines, body = text[4:end].split('\n'), text[end + 5:]
    data, i = {}, 0

    def uncomment(v):
        """Drop a trailing '   # note' (website/content/_template.md has them), also after a quoted value."""
        v = v.strip()
        if v.startswith('"'):
            q = re.match(r'"(?:[^"\\]|\\.)*"', v)
            return q.group(0) if q else v
        return re.sub(r'\s+#.*$', '', v)

    def scalar(v):
        v = uncomment(v)
        if v.startswith('"') and v.endswith('"'):
            return json.loads(v)
        if v.startswith('[') and v.endswith(']'):
            return [x.strip().strip('"') for x in v[1:-1].split(',') if x.strip()]
        return v

    while i < len(lines):
        m = re.match(r'^([a-z_]+):\s*(.*?)\s*$', lines[i])
        if not m:
            i += 1
            continue
        key, v = m.group(1), m.group(2)
        v = uncomment(v)
        i += 1
        if v in ('>-', '>', '|'):
            buf = []
            while i < len(lines) and (lines[i].startswith(' ') or not lines[i].strip()):
                buf.append(lines[i].strip())
                i += 1
            data[key] = join_lines([b for b in buf if b])
        elif v == '':
            items = []
            while i < len(lines) and lines[i].startswith(' '):
                im = re.match(r'^\s*-\s+([a-z_]+):\s*(.*)$', lines[i])
                if im:
                    items.append({im.group(1): scalar(im.group(2))})
                else:
                    km = re.match(r'^\s+([a-z_]+):\s*(.*)$', lines[i])
                    if km and items:
                        items[-1][km.group(1)] = scalar(km.group(2))
                i += 1
            data[key] = items
        else:
            data[key] = scalar(v)
    return data, body


# ---------------------------------------------------------------- Markdown -> HTML (the subset the articles use)

CJK = re.compile(r'[　-ヿ㐀-鿿＀-￯‘-”]')


def join_lines(parts):
    out = ''
    for p in parts:
        if out and not (CJK.match(out[-1]) and CJK.match(p[0])):
            out += ' '
        out += p
    return out


def slug(s, used):
    base = re.sub(r'[^a-z0-9]+', '-', re.sub(r'<[^>]+>', '', s).lower()).strip('-')[:60] or 's'
    if not re.search(r'[a-z]', base):
        base = 's'
    n, cand = 1, base
    while cand in used:
        n += 1
        cand = f'{base}-{n}'
    used.add(cand)
    return cand


class Md:
    def __init__(self, fix_link):
        self.fix_link = fix_link
        self.faq = []        # (question, answer) inside the FAQ section, for FAQPage
        self.steps = []      # first ordered list, for HowTo
        self.ids = set()

    def inline(self, s):
        codes = []

        def keep(m):
            codes.append(m.group(1))
            return f'\x00{len(codes) - 1}\x00'
        s = re.sub(r'`([^`]+)`', keep, s)
        s = html.escape(s, quote=False)
        s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)',
                   lambda m: f'<a href="{esc(self.fix_link(html.unescape(m.group(2))))}">{m.group(1)}</a>', s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<![\w*])\*(?![\s*])(.+?)(?<![\s*])\*(?![\w*])', r'<em>\1</em>', s)
        return re.sub('\x00(\\d+)\x00', lambda m: '<code>' + html.escape(codes[int(m.group(1))]) + '</code>', s)

    @staticmethod
    def plain(s):
        s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
        return re.sub(r'\*\*|`', '', s).strip()

    def render(self, md, in_faq=False):
        lines, out, i = md.split('\n'), [], 0
        item_re = re.compile(r'^(\s*)([-*]|\d+\.)\s+(.*)$')

        def starts_block(l):
            return (l.startswith(('#', '>', '|', '```')) or item_re.match(l)) is not None and l.strip() != ''

        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            if line.startswith('```'):
                j, buf = i + 1, []
                while j < len(lines) and not lines[j].startswith('```'):
                    buf.append(lines[j])
                    j += 1
                out.append('<pre><code>' + html.escape('\n'.join(buf)) + '</code></pre>')
                i = j + 1
                continue
            m = re.match(r'^(#{1,6})\s+(.*)$', line)
            if m:
                n, text = len(m.group(1)), m.group(2).strip()
                if n == 2:
                    in_faq = text in {u['faq_h'] for u in UI.values()}
                hid = slug(text, self.ids)
                out.append(f'<h{n} id="{hid}">{self.inline(text)}</h{n}>' if n > 1 else f'<h1>{self.inline(text)}</h1>')
                i += 1
                continue
            if re.match(r'^\s*(---|\*\*\*)\s*$', line):
                out.append('<hr>')
                i += 1
                continue
            if line.startswith('>'):
                buf = []
                while i < len(lines) and lines[i].startswith('>'):
                    buf.append(re.sub(r'^>\s?', '', lines[i]))
                    i += 1
                out.append('<blockquote>' + self.render('\n'.join(buf)) + '</blockquote>')
                continue
            if line.startswith('|') and i + 1 < len(lines) and re.match(r'^\|?\s*:?-{2,}', lines[i + 1]):
                rows = []
                while i < len(lines) and lines[i].startswith('|'):
                    rows.append(lines[i])
                    i += 1

                def cells(r):
                    return [c.strip() for c in r.strip().strip('|').split('|')]
                head = ''.join(f'<th>{self.inline(c)}</th>' for c in cells(rows[0]))
                body = ''.join('<tr>' + ''.join(f'<td>{self.inline(c)}</td>' for c in cells(r)) + '</tr>' for r in rows[2:])
                out.append(f'<div class="tbl"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
                continue
            if item_re.match(line):
                block = []
                while i < len(lines) and lines[i].strip() and (item_re.match(lines[i]) or lines[i].startswith(' ')):
                    block.append(lines[i])
                    i += 1
                out.append(self.list_html(block))
                continue
            buf = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not starts_block(lines[i]) and not (
                    lines[i].startswith('**') and buf[0].startswith('**') and not in_faq):
                buf.append(lines[i].strip())
                i += 1
            if len(buf) > 1 and re.fullmatch(r'\*\*[^*].*\*\*', buf[0]):
                q, a = buf[0][2:-2], join_lines(buf[1:])
                if in_faq:
                    self.faq.append((self.plain(q), self.plain(a)))
                    out.append(f'<div class="qa"><h3>{self.inline(q)}</h3><p>{self.inline(a)}</p></div>')
                else:
                    out.append(f'<p><strong>{self.inline(q)}</strong><br>{self.inline(a)}</p>')
            else:
                out.append(f'<p>{self.inline(join_lines(buf))}</p>')
        return '\n'.join(out)

    def list_html(self, block):
        items = []
        for l in block:
            m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', l)
            if m:
                items.append([len(m.group(1)), m.group(2).endswith('.'), m.group(3).strip()])
            else:
                items[-1][2] = join_lines([items[-1][2], l.strip()])
        if items[0][1] and not self.steps:
            self.steps = [self.plain(t) for ind, o, t in items if ind == items[0][0]]

        def render(idx, indent):
            tag = 'ol' if items[idx][1] else 'ul'
            parts = [f'<{tag}>']
            while idx < len(items) and items[idx][0] >= indent:
                if items[idx][0] > indent:
                    sub, idx = render(idx, items[idx][0])
                    parts[-1] = parts[-1][:-5] + sub + '</li>'
                    continue
                parts.append(f'<li>{self.inline(items[idx][2])}</li>')
                idx += 1
            parts.append(f'</{tag}>')
            return ''.join(parts), idx
        return render(0, items[0][0])[0]


def clean_md(body):
    """Drop HTML comments and picture placeholders; returns (markdown, how many placeholders dropped)."""
    body = re.sub(r'<!--.*?-->\n?', '', body, flags=re.S)
    n = len(re.findall(r'^【(?:图|Image)[:：][^】]*】\s*$', body, flags=re.M))
    body = re.sub(r'^【(?:图|Image)[:：][^】]*】\s*\n?', '', body, flags=re.M)
    return re.sub(r'\n{3,}', '\n\n', body).strip() + '\n', n


# ---------------------------------------------------------------- shared page parts

def head_links(lang_urls, canonical, md_url):
    h = ''.join(f'<link rel="alternate" hreflang="{c}" href="{SITE}{u}">\n' for c, u in lang_urls.items())
    h += f'<link rel="alternate" hreflang="x-default" href="{SITE}{default_url(lang_urls)}">\n'
    h += f'<link rel="canonical" href="{SITE}{canonical}">\n'
    if md_url:
        h += f'<link rel="alternate" type="text/markdown" href="{SITE}{md_url}">\n'
    h += '<link rel="icon" href="/favicon.ico" sizes="48x48">\n'
    h += '<link rel="icon" href="/icon/catchline.svg" type="image/svg+xml">\n'
    h += '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
    h += '<meta name="theme-color" content="#123236">\n'
    # "this page is also in …" line, added by JavaScript only (website-seo.md 4). On every page, even English-only
    # ones, because it also remembers which language the visitor clicks in the language strip.
    h += f'<script src="{asset_url("lang-hint.js")}" defer></script>\n'
    return h


def share_img(lang):
    key = lang.split('-')[0]  # og-es.png does not exist yet: /es/ pages use og-en.png
    for k in (key, 'en'):
        if (STATIC / 'share' / f'og-{k}.png').exists():
            return f'/share/og-{k}.png'
    return None


def share_meta(lang, title, desc, url, kind='website'):
    """Open Graph and X card tags, with the share image."""
    h = (f'<meta property="og:type" content="{kind}">\n<meta property="og:site_name" content="{NAME}">\n'
         f'<meta property="og:title" content="{esc(title)}">\n')
    if desc:
        h += f'<meta property="og:description" content="{esc(desc)}">\n'
    h += f'<meta property="og:url" content="{SITE}{url}">\n<meta property="og:locale" content="{UI[lang]["locale"]}">\n'
    img = share_img(lang)
    if img:
        h += (f'<meta property="og:image" content="{SITE}{img}">\n<meta property="og:image:width" content="1200">\n'
              f'<meta property="og:image:height" content="630">\n'
              f'<meta property="og:image:alt" content="{esc(UI[lang]["share_alt"])}">\n'
              '<meta name="twitter:card" content="summary_large_image">\n')
    else:
        h += '<meta name="twitter:card" content="summary">\n'
    return h


def org_ld():
    return {'@type': 'Organization', '@id': SITE + '/#org', 'name': COMPANY, 'url': SITE + '/', 'logo': SITE + LOGO,
            'email': EMAIL, 'sameAs': [DEVELOPER_PAGE, *(u for u in SOCIALS.values() if u)]}


def site_ld(lang, prefix):
    """The Organization and WebSite every page carries."""
    return [org_ld(),
            {'@type': 'WebSite', 'name': NAME, 'url': SITE + url_of(prefix, '/'), 'inLanguage': lang,
             'description': DEFINITION[lang], 'publisher': {'@id': SITE + '/#org'}}]


def app_ld(lang, prefix):
    """SoftwareApplication: free download, the two Pro subscriptions at US prices. No ratings (website-seo.md 3)."""
    free = {'en': 'CatchLine (free: 3 minutes a day)', 'zh-Hans': 'CatchLine 免费版（每天 3 分钟）',
            'es': 'CatchLine (gratis: 3 minutos al día)'}[lang]
    offers = [{'@type': 'Offer', 'name': free,
               'price': '0', 'priceCurrency': 'USD', 'url': APP_STORE_PAGE},
              {'@type': 'Offer', 'name': 'CatchLine Pro Monthly', 'price': PRICES['monthly'], 'priceCurrency': 'USD',
               'url': APP_STORE_PAGE, 'eligibleRegion': {'@type': 'Country', 'name': 'US'}},
              {'@type': 'Offer', 'name': 'CatchLine Pro Yearly', 'price': PRICES['yearly'], 'priceCurrency': 'USD',
               'url': APP_STORE_PAGE, 'eligibleRegion': {'@type': 'Country', 'name': 'US'}}]
    return {'@type': 'SoftwareApplication', '@id': SITE + '/#app', 'name': NAME, 'alternateName': 'CatchLine: Live Translator',
            'description': DEFINITION[lang], 'applicationCategory': 'UtilitiesApplication',
            'operatingSystem': f'{MIN_OS} or later', 'url': SITE + url_of(prefix, '/'), 'inLanguage': lang,
            'downloadUrl': APP_STORE_PAGE, 'installUrl': APP_STORE_PAGE, 'sameAs': [APP_STORE_PAGE],
            'image': SITE + LOGO, 'offers': offers,
            'author': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'}}


def strip_tags(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def crumbs_ld(items):
    return {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n + 1, 'name': nm, 'item': SITE + uu} for n, (nm, uu) in enumerate(items)]}


def ld_script(graph):
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/ld+json">{ld}</script>\n'


# Languages that have articles today (set by build() from the content it publishes). A language without any links to
# the English /articles page until it has its own (Spanish today; Chinese until its first article is live).
ARTICLE_LANGS = set()
ARTICLES_TEXT = {
    'en': {'title': 'Articles', 'lede': 'Every article on the CatchLine website, newest first.', 'by_section': 'By section',
           'link': 'Articles', 'link_other': 'Articles'},
    'zh-Hans': {'title': '文章', 'lede': 'CatchLine 官网的所有文章，最新的在前。', 'by_section': '按栏目看',
                'link': '文章', 'link_other': '文章（英文）'},
    'es': {'title': 'Artículos', 'lede': 'Todos los artículos del sitio web de CatchLine, los más nuevos primero.',
           'by_section': 'Por sección', 'link': 'Artículos', 'link_other': 'Artículos (en inglés)'},  # AI translation
}


def articles_link(lang, prefix):
    """(href, text) of the articles page for this language's pages, or None while no article is live."""
    if lang in ARTICLE_LANGS:
        return url_of(prefix, '/articles'), ARTICLES_TEXT[lang]['link']
    if 'en' in ARTICLE_LANGS:
        return '/articles', ARTICLES_TEXT[lang]['link_other']
    return None


# Friend links in the footer (owner, 2026-12-06): the same row maosika.com has, plus maosika.com itself.
FRIENDS_LABEL = {'en': 'Friends', 'zh-Hans': '友情链接', 'es': 'Sitios amigos'}  # Spanish: AI translation
FRIENDS = [  # (url, name on Chinese pages, name elsewhere)
    ('https://www.maosika.com/', '猫斯卡', 'Maosika'),
    ('https://couchship.com/', 'CouchShip', 'CouchShip'),
    ('https://deskfox.cn/foxtake/', 'FoxTake', 'FoxTake'),
    ('https://deskfox.ai/', 'DeskFox', 'DeskFox'),
]


# The home page's top links: (section id in pages/*/home.html, label). Section ids are the same in every language.
HOME_NAV = {
    'en': [('uses', 'Uses'), ('how', 'How it works'), ('features', 'Features'), ('pricing', 'Pricing'), ('faq', 'FAQ')],
    'zh-Hans': [('uses', '场景'), ('how', '怎么用'), ('features', '功能'), ('pricing', '价格'), ('faq', '常见问题')],
    'es': [('uses', 'Usos'), ('how', 'Cómo funciona'), ('features', 'Funciones'), ('pricing', 'Precios'),
           ('faq', 'Preguntas')],  # AI translation (website-seo.md 4)
}


def top_bar(lang, prefix, page_ct, cur=None):
    """The language strip, then the sticky top bar: brand, main pages, download button. No "Download" among the text
    links: the button says it already (owner, 2026-12-06). The button goes to this language's /download page (QR code)
    on a computer and straight to the App Store on a phone or iPad: two links, site.css shows one (no JavaScript)."""
    u = UI[lang]
    if cur == 'home':
        # The home page is one long page: its links jump to its own sections (owner, 2026-12-06), and lang-hint.js
        # marks the section on screen. Every other page links to the full pages (they carry the search traffic).
        links = ''.join(f'<a href="#{k}">{v}</a>' for k, v in HOME_NAV[lang])
    else:
        links = ''.join(f'<a href="{url_of(prefix, core_path(k))}"' + (' aria-current="page"' if k == cur else '')
                        + f'>{u[k]}</a>' for k in ('features', 'pricing', 'faq'))
        if lang in ARTICLE_LANGS:  # only where the articles are in this page's language
            links += (f'<a href="{url_of(prefix, "/articles")}"' + (' aria-current="page"' if cur == 'articles' else '')
                      + f'>{ARTICLES_TEXT[lang]["link"]}</a>')
    return (lang_bar(lang) +
            f'<header class="top"><nav class="bar" aria-label="{u["menu"]}">'
            f'<a class="brand" href="{url_of(prefix, "/")}"><img src="/icon/catchline-192.png" alt="CatchLine icon" width="32" height="32">'
            f'<span>{NAME}</span></a>'
            f'<div class="links">{links}</div>'
            f'<a class="cta cta-desk" href="{url_of(prefix, "/download")}"'
            + (' aria-current="page"' if cur == 'download' else '') + f'>{u["get"]}</a>'
            f'<a class="cta cta-touch" href="{esc(store_url(page_ct + "-nav"))}">{u["get"]}</a>'
            '</nav></header>\n')


GLOBE = ('<svg class="globe" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/>'
         '<path d="M3 12h18M12 3c2.4 2.6 3.6 5.6 3.6 9s-1.2 6.4-3.6 9c-2.4-2.6-3.6-5.6-3.6-9S9.6 5.6 12 3z"/></svg>')


def lang_bar(lang):
    """The language switch: a thin strip above the top bar that names every language in its own words
    (English · 中文 · Español), the current one highlighted, so a visitor on the wrong language sees at once how to
    switch (owner, 2026-12-05; the small "EN ▾" menu before it was easy to miss). It scrolls away with the page and
    the footer lists the languages again. lang_links() points each link at the same page in that language when it
    exists; lang-hint.js remembers the click. Fits a 320 px phone up to about five languages; past that, use a menu."""
    u = UI[lang]
    items = ''.join(f'<a lang="{c}" hreflang="{c}" href="{url_of(p, "/")}"' + (' aria-current="true"' if c == lang else '')
                    + f'>{UI[c]["lang_label"]}</a>' for c, p, _, _ in LANGS)
    return (f'<nav class="langbar" aria-label="{u["lang_menu"]}" data-nosnippet>'
            f'<div class="wrap">{GLOBE}{items}</div></nav>\n')


def home_redirect():
    """A first visit to the English home page from outside the site goes to the visitor's language, once (owner,
    2026-12-05; website-seo.md 4). Only "/" does this: every other page just shows lang-hint.js's one-line hint.
    - Language: the one the visitor picked before (lang-hint.js keeps it in localStorage 'catchline-lang'), else the
      first browser language the site has. Traditional Chinese counts as none (same as lang-hint.js).
    - Never when the visitor came from a page of this site, so "English" in the language strip always works.
    - Search engines crawl with English, so they stay on "/" (x-default).
    - Keeps ?query and #hash (campaign tags). location.replace, so Back doesn't bounce.
    Inline in <head> so the English page doesn't flash first. If a CSP is ever added (website/README.md), allow it."""
    homes = json.dumps({c: url_of(p, '/') for c, p, _, _ in LANGS if c != 'en'}, separators=(',', ':'))
    bases = json.dumps({c: c for c, _, _, _ in LANGS if not c.startswith('zh')}, separators=(',', ':'))
    return ('<script>(function(){try{'
            'var r=document.referrer;if(r&&new URL(r).host===location.host)return;'
            "var w=null;try{w=localStorage.getItem('catchline-lang')}catch(e){}"
            'if(!w){var l=navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language];'
            "for(var i=0;i<l.length&&!w;i++){var t=String(l[i]||'').toLowerCase();"
            "w=t.indexOf('zh')===0?(/hant|-tw|-hk|-mo/.test(t)?null:'zh-Hans'):" + bases + "[t.split('-')[0]]||null}}"
            'var to=' + homes + '[w];if(to)location.replace(to+location.search+location.hash)'
            '}catch(e){}})();</script>\n')


def footer(lang, prefix, sections_here, page_ct='site'):
    """Footer: product pages, the section homes this language has, the app's own pages (links), the download
    block (small QR code on a computer, the button on a phone), languages."""
    u = UI[lang]
    names = {**u, **{k: v[lang] for k, v in PILLARS.items()}}
    prod = ''.join(f'<a href="{url_of(prefix, core_path(k))}">{names[k]}</a>'
                   for k in ('features', 'face-to-face-translation', *pillars(lang), 'pricing', 'download', 'faq'))
    learn = ''.join(f'<a href="{url_of(prefix, "/" + s + "/")}">{SECTION_TEXT[lang][s][0]}</a>'
                    for s in SECTION_KEYS if s and s in sections_here)
    art = articles_link(lang, prefix)
    if art:
        learn = f'<a href="{art[0]}">{art[1]}</a>' + learn
    learn += f'<a href="{url_of(prefix, "/sitemap")}">{u["sitemap"]}</a>'
    friends = ''.join(f'<a href="{url}" target="_blank" rel="noopener">{esc(zh if lang == "zh-Hans" else other)}</a>'
                      for url, zh, other in FRIENDS)
    social = ''.join(f'<a href="{url}" target="_blank" rel="me noopener">{name}</a>' for name, url in SOCIALS.items() if url)
    social = f'<div class="friends social"><span>{FOLLOW_LABEL[lang]}</span>{social}</div>' if social else ''
    comp = (f'<a href="{url_of(prefix, "/about")}">{u["about"]}</a><a href="{links(lang)["help"]}">{u["help"]}</a>'
            f'<a href="{links(lang)["privacy"]}">{u["privacy"]}</a>'
            f'<a href="{url_of(prefix, "/website-privacy")}">{u["website-privacy"]}</a>'
            f'<a href="{links(lang)["fair_use"]}">{u["fair_use"]}</a>'
            f'<a href="mailto:{EMAIL}">{u["contact"]}</a>')
    langs = ''.join(f'<a lang="{c}" hreflang="{c}" href="{url_of(p, "/")}"' + (' aria-current="true"' if c == lang else '')
                    + f'>{UI[c]["lang_name"]}</a>' for c, p, _, _ in LANGS)
    return (f'<footer class="site-foot"><div class="cols">'
            f'<div><b>{u["product"]}</b>{prod}</div><div><b>{u["learn_col"]}</b>{learn}</div>'
            f'<div><b>{u["company"]}</b>{comp}</div>'
            f'<div class="foot-get"><b>{u["get"]}</b>{get(lang, store_url(page_ct + "-foot"), "foot")}</div></div>'
            f'<div class="langs">{langs}</div>{social}'
            f'<div class="friends"><span>{FRIENDS_LABEL[lang]}</span>{friends}</div>'
            f'<p class="legal">{esc(u["legal"])}</p></footer>\n')


def get_bar(lang, page_ct):
    """The download bar fixed to the bottom of a phone's screen (owner, 2026-12-06). Hidden in the HTML: lang-hint.js
    shows it on a phone or iPad once the visitor has scrolled past the first screen and no other download button is in
    view. No JavaScript, or a computer: never shown."""
    g = GET[lang]
    sub = g['bar_sub'].format(m=ALLOWANCE['freeDailySeconds'] // 60)
    return (f'<div class="getbar" hidden data-nosnippet><img src="/icon/catchline-192.png" alt="" width="40" height="40">'
            f'<span class="getbar-name"><b>{NAME}</b><span>{sub}</span></span>'
            f'<a class="getbar-btn" href="{esc(store_url(page_ct + "-bar"))}">{g["btn"]}</a></div>\n')


def lang_links(t, lang_urls):
    """Point the language links at the same page in the other language when it exists, else its home page."""
    for code, prefix, _, _ in LANGS:
        u = lang_urls.get(code) or url_of(prefix, '/')
        t = re.sub(rf'(<a [^>]*\bhreflang="{code}"[^>]*href=")[^"]*(")', lambda m: m.group(1) + u + m.group(2), t)
    return t


def page_html(lang, title, desc, canonical, lang_urls, md_url, graph, body, kind='website', page_ct='site',
              cur=None, sections_here=(), prefix='', head_first=''):
    """One whole page: head, top bar, body, footer. head_first goes right after the viewport tag (home_redirect)."""
    t = (f'<!doctype html>\n<html lang="{lang}">\n<head>\n<meta charset="utf-8">\n'
         '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
         + head_first
         + (f'<meta name="baidu-site-verification" content="{BAIDU_VERIFY}">\n'
            if canonical in {url_of(p, '/') for _, p, _, _ in LANGS} else '') +
         f'<title>{esc(title)}</title>\n'
         + (f'<meta name="description" content="{esc(desc)}">\n' if desc else '')
         + head_links(lang_urls, canonical, md_url)
         + share_meta(lang, title, desc, canonical, kind)
         + f'<link rel="stylesheet" href="{asset_url("site.css")}">\n'
         + ld_script(graph)
         + '</head>\n<body>\n'
         + top_bar(lang, prefix, page_ct, cur)
         + body.strip() + '\n'
         + footer(lang, prefix, sections_here, page_ct)
         + get_bar(lang, page_ct)
         + '</body>\n</html>\n')
    return lang_links(t, lang_urls)


# ---------------------------------------------------------------- main pages as Markdown

class ToMd(html.parser.HTMLParser):
    """A main page's <main> as Markdown (every page gets a .md, without top bar and footer). Pictures (aria-hidden,
    or role="img" with a label) become one line with their description."""
    SKIP = {'script', 'style', 'nav', 'footer', 'svg', 'button', 'template', 'noscript'}
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
    BLOCK = ('p', 'div', 'section', 'header', 'main', 'article', 'blockquote', 'figure', 'figcaption', 'aside')

    def __init__(self, picture_word):
        super().__init__(convert_charrefs=True)
        self.word, self.stack, self.blocks, self.buf = picture_word, [], [], ''
        self.lists, self.links, self.row, self.rows = [], [], None, None

    def skipping(self):
        return any(s for _, s in self.stack)

    def flush(self, prefix=''):
        txt = re.sub(r'\s+', ' ', self.buf).strip()
        self.buf = ''
        if txt:
            self.blocks.append(prefix + txt)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.VOID:
            if tag == 'br' and not self.skipping():
                self.buf += ' '
            if tag == 'img' and a.get('alt') and not self.skipping() and not self.links:
                self.flush()
                self.blocks.append(f'*{self.word}{a["alt"].strip()}*')
            return
        pic = a.get('role') == 'img'
        skip = tag in self.SKIP or 'hidden' in a or a.get('aria-hidden') == 'true' or pic
        if pic and a.get('aria-label') and not self.skipping():
            self.flush()
            self.blocks.append(f'*{self.word}{a["aria-label"].strip()}*')
        self.stack.append((tag, skip))
        if self.skipping():
            return
        if tag in self.BLOCK or re.fullmatch(r'h[1-6]', tag):
            self.flush()
        elif tag in ('ul', 'ol'):
            self.flush()
            self.lists.append([tag, 0])
        elif tag == 'li':
            self.flush()
        elif tag == 'a':
            self.links.append((a.get('href') or '', len(self.buf)))
        elif tag in ('strong', 'b'):
            self.buf += '**'
        elif tag == 'code':
            self.buf += '`'
        elif tag == 'table':
            self.flush()
            self.rows = []
        elif tag == 'tr' and self.rows is not None:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.buf = ''

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        while self.stack:
            t, s = self.stack.pop()
            if t == tag:
                break
        if self.skipping() or tag in self.SKIP:
            return
        if re.fullmatch(r'h[1-6]', tag):
            self.flush('#' * int(tag[1]) + ' ')
        elif tag == 'li' and self.lists:
            self.lists[-1][1] += 1
            mark = f'{self.lists[-1][1]}. ' if self.lists[-1][0] == 'ol' else '- '
            self.flush('  ' * (len(self.lists) - 1) + mark)
        elif tag in ('ul', 'ol') and self.lists:
            self.flush()
            self.lists.pop()
        elif tag == 'a' and self.links:
            href, at = self.links.pop()
            text = self.buf[at:].strip()
            if href.startswith('/'):
                href = SITE + href
            if text and href.startswith(('http://', 'https://', 'mailto:')):
                self.buf = self.buf[:at] + f'[{text}]({href})'
        elif tag in ('strong', 'b'):
            self.buf += '** '
        elif tag == 'code':
            self.buf += '`'
        elif tag in ('td', 'th') and self.row is not None:
            self.row.append(re.sub(r'\s+', ' ', self.buf).strip().replace('|', '\\|'))
            self.buf = ''
        elif tag == 'tr' and self.row is not None and self.rows is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == 'table' and self.rows is not None:
            if self.rows:
                n = max(len(r) for r in self.rows)
                rows = [r + [''] * (n - len(r)) for r in self.rows]
                self.blocks.append('\n'.join(['| ' + ' | '.join(rows[0]) + ' |', '|' + ' --- |' * n]
                                             + ['| ' + ' | '.join(r) + ' |' for r in rows[1:]]))
            self.rows = None
        elif tag in self.BLOCK:
            self.flush()

    def handle_data(self, d):
        if not self.skipping():
            self.buf += d


def main_md(main_html, lang, me):
    c = ToMd({'en': 'Picture: ', 'zh-Hans': '图：', 'es': 'Imagen: '}[lang])
    c.feed(main_html)
    c.flush()
    blocks = [re.sub(r'\*\* ([,.;:!?)，。；：！？）])', r'**\1', b.replace('****', '')) for b in c.blocks if b.strip('*').strip()]
    return '\n\n'.join(blocks) + f'\n\n---\n\n{NAME} · {SITE}{me}\n'


def check(t, where, lang):
    left = re.findall(r'\{\{[a-z_:0-9-]+\}\}|【[^】]*】|\[(?:TBD|TO FILL|To fill)[^\]]*\]', t)
    if left:
        problems.append(f'{where} still has placeholders: {left[:5]}')
    visible = re.sub(r'<(script|style)[^>]*>.*?</\1>|<!--.*?-->|简体中文|中文', '', t, flags=re.S)
    # the app's own pages (APP_PAGES) have a Chinese part, marked as Chinese
    visible = re.sub(r'<(section|a)\b[^>]* lang="zh-Hans"[^>]*>.*?</\1>', '', visible, flags=re.S)
    if lang in ('en', 'es') and re.search(r'>[^<]*[一-鿿][^<]*<', visible):
        problems.append(f'{where} has Chinese text')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def out_file(dst, url, ext):
    rel = url.lstrip('/')
    if url.endswith('/'):
        rel += 'index'
    return dst / (rel + ext)


def md_url_of(me):
    return (me + 'index.md') if me.endswith('/') else (me + '.md')


def git_date(*paths):
    """Date of the last commit that touched these files, for sitemap lastmod. Where there is no git (the daily
    publish), CATCHLINE_GIT_DATES names a JSON file {repo path: date}. Not committed yet: the file's own date."""
    dates_file = os.environ.get('CATCHLINE_GIT_DATES')
    if dates_file:
        known = json.loads(pathlib.Path(dates_file).read_text(encoding='utf-8'))
        got = [known.get(str(pathlib.Path(p).resolve().relative_to(REPO))) for p in paths]
        got = [d for d in got if d]
        if got:
            return max(got)
    try:
        r = subprocess.run(['git', '-C', str(REPO), 'log', '-1', '--format=%cs', '--', *map(str, paths)],
                           capture_output=True, text=True, timeout=20)
        if r.stdout.strip():
            return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return max(datetime.date.fromtimestamp(pathlib.Path(p).stat().st_mtime).isoformat() for p in paths)


# ---------------------------------------------------------------- the build

def sitemap_order():
    """Path -> position in docs/marketing/website-sitemap.md (rows look like | `/path` | …)."""
    if not SITEMAP_MD.is_file():
        return {}
    rows = re.findall(r'^\| `([^`]+)` \|', SITEMAP_MD.read_text(encoding='utf-8'), re.M)
    order = {}
    for n, p in enumerate(rows):  # a Chinese article has a row of its own, /zh/...; pages here are keyed without /zh
        order.setdefault(re.sub(r'^/zh(?=/)', '', p), n)
    return order


def section_of(path):
    """'/guides/troubleshooting/x' -> 'guides/troubleshooting', '/guides/x' -> 'guides', '/about' -> ''."""
    segs = path.strip('/').split('/')
    two = '/'.join(segs[:2])
    if len(segs) >= 2 and two in SECTION_TEXT['en'] and path.startswith('/' + two + '/'):
        return two
    return segs[0] if segs[0] in SECTION_TEXT['en'] else ''


def read_content():
    """{path: {lang: (front matter, body, file)}} of the articles that are live on AS_OF."""
    pages = {}
    for lang, prefix, _, folder in LANGS:
        root = CONTENT / folder
        if not root.is_dir():
            continue
        for f in sorted(root.rglob('*.md')):
            if f.name.startswith(('_', '.')) or f.name.upper() == 'README.MD':
                continue
            fm, body = parse_front(f.read_text(encoding='utf-8'), f)
            if fm.get('publish_on') and str(fm['publish_on']) > AS_OF:
                continue  # scheduled: goes live on that day
            rel = f.relative_to(root).with_suffix('').as_posix()
            derived = '/' + (rel[:-len('index')] if rel.endswith('index') else rel)
            path = fm.get('path') or derived
            if path != derived:
                problems.append(f'{f.relative_to(REPO)}: path {path} does not match where the file is ({derived})')
            if 'title' not in fm or 'description' not in fm or 'updated' not in fm:
                problems.append(f'{f.relative_to(REPO)}: front matter needs title, description and updated')
                continue
            pages.setdefault(path, {})[lang] = (fm, body, f)
    return pages


def content_page(fm, body, lang, prefix, lang_urls, path, sections_here):
    u = UI[lang]
    me = lang_urls[lang]

    def fix(link):
        if link.startswith('/') and not link.startswith('//') and prefix and not link.startswith(prefix + '/'):
            return url_of(prefix, link)
        return link
    md, dropped = clean_md(fill(body, lang, 'a-' + path.strip('/').split('/')[-1]))
    r = Md(fix)
    body_html = r.render(md)
    if 'FAQPage' in fm.get('schema', []) and not r.faq:
        problems.append(f'{lang} {path}: schema says FAQPage but no questions found under "{u["faq_h"]}"')

    crumbs = [(u['home'], url_of(prefix, '/'))]
    segs = path.strip('/').split('/')
    for k in range(1, len(segs)):
        sec = '/'.join(segs[:k])
        if sec in SECTION_TEXT[lang] and ('/' + sec + '/') != path:
            crumbs.append((SECTION_TEXT[lang][sec][0], url_of(prefix, '/' + sec + '/')))
    title = fm['title']
    full_title = title if (NAME in title or width(title) + 12 > 60) else f'{title} | {NAME}'
    md_url = md_url_of(me)

    graph = site_ld(lang, prefix)
    kinds = list(fm.get('schema', []) or [])
    # website-seo.md 3: every guide, use case, comparison and Q&A page is a TechArticle (or Article), every glossary
    # page a DefinedTerm, even when the front matter's schema list (the template's example has [HowTo, FAQPage,
    # BreadcrumbList]) leaves it out.
    sec = section_of(path)
    if sec.split('/')[0] in ('guides', 'use-cases', 'compare', 'learn') and not path.endswith('/') \
            and not {'TechArticle', 'Article'} & set(kinds):
        kinds.insert(0, 'TechArticle')
    if sec == 'glossary' and not path.endswith('/') and 'DefinedTerm' not in kinds:
        kinds.insert(0, 'DefinedTerm')
    if r.faq and 'FAQPage' not in kinds:
        kinds.insert(len([k for k in kinds if k != 'BreadcrumbList']), 'FAQPage')
    if 'BreadcrumbList' not in kinds:
        kinds.append('BreadcrumbList')
    art = {'headline': title, 'description': fm['description'], 'inLanguage': lang, 'url': SITE + me,
           'datePublished': fm['updated'], 'dateModified': fm['updated'],
           'author': {'@id': SITE + '/#org'}, 'publisher': {'@id': SITE + '/#org'}}
    if share_img(lang):
        art['image'] = SITE + share_img(lang)
    for k in kinds:
        if k in ('TechArticle', 'Article'):
            graph.append({'@type': k, **art})
        elif k == 'HowTo':
            if r.steps:
                graph.append({'@type': 'HowTo', 'name': title, 'inLanguage': lang, 'url': SITE + me,
                              'step': [{'@type': 'HowToStep', 'position': n + 1, 'text': s} for n, s in enumerate(r.steps)]})
        elif k == 'FAQPage' and r.faq:
            graph.append({'@type': 'FAQPage', 'inLanguage': lang, 'url': SITE + me, 'mainEntity': [
                {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in r.faq]})
        elif k == 'DefinedTerm':
            graph.append({'@type': 'DefinedTerm', 'name': re.sub(r'^What (is|are) (an? |the )?|\?$', '', title) if lang == 'en' else title,
                          'description': fm.get('answer') or fm['description'], 'url': SITE + me,
                          'inDefinedTermSet': SITE + url_of(prefix, '/glossary/')})
        elif k == 'BreadcrumbList':
            graph.append(crumbs_ld(crumbs + [(title, me)]))
        elif k == 'SoftwareApplication':
            graph.append(app_ld(lang, prefix))
        elif k in ('WebPage', 'CollectionPage', 'ItemList', 'AboutPage'):
            graph.append({'@type': k, 'name': title, 'url': SITE + me, 'inLanguage': lang})
        else:
            problems.append(f'{lang} {path}: unknown schema type {k}')

    srcs = [s for s in fm.get('sources') or [] if isinstance(s, dict) and s.get('url')]
    src_html = ''
    if srcs:
        src_html = (f'<section class="sources"><h2 id="sources">{u["sources"]}</h2><ul>' + ''.join(
            f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s.get("title") or s["url"])}</a>'
            + (f' <span>({u["checked"]} {fmt_date(s["checked"], lang)})</span>' if s.get('checked') else '') + '</li>'
            for s in srcs) + '</ul></section>')
    crumb_html = ' <span aria-hidden="true">›</span> '.join(f'<a href="{uu}">{esc(nm)}</a>' for nm, uu in crumbs)
    body = (f'<main class="art"><article>\n<nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>\n{body_html}\n'
            f'<p class="meta">{u["updated"]}: <time datetime="{fm["updated"]}">{fmt_date(fm["updated"], lang)}</time> · {u["team"]}</p>\n'
            f'{src_html}\n</article></main>')
    ct = CT[lang] + 'a-' + segs[-1]
    page = page_html(lang, full_title, fm['description'], me, lang_urls, md_url, graph, body, 'article', ct,
                     sections_here=sections_here, prefix=prefix)
    src_md = ''
    if srcs:
        src_md = f'\n\n## {u["sources"]}\n\n' + '\n'.join(
            f'- [{s.get("title") or s["url"]}]({s["url"]})' + (f' ({u["checked"]} {s["checked"]})' if s.get('checked') else '')
            for s in srcs)
    md_out = f'{md.rstrip()}{src_md}\n\n---\n\n{u["updated"]}: {fm["updated"]} · {u["team"]} · {SITE}{me}\n'
    md_out = re.sub(r'\]\((/[^)\s]*)\)', lambda m: f']({SITE}{fix(m.group(1))})', md_out)
    entry = (me, title, fm['description'], section_of(path), fm['updated'], md_url, md_out)
    return page, md_out, entry


def hub_page(sec, lang, prefix, members, subhubs, lang_urls, sections_here):
    """A section home page made by the build when the section has articles but no index.md of its own."""
    u = UI[lang]
    label, line = SECTION_TEXT[lang][sec]
    me = lang_urls[lang]
    crumbs = [(u['home'], url_of(prefix, '/'))]
    if '/' in sec:
        parent = sec.split('/')[0]
        crumbs.append((SECTION_TEXT[lang][parent][0], url_of(prefix, '/' + parent + '/')))
    updated = max([e[4] for e in members if e[4]] or [AS_OF])
    items = [(url_of(prefix, '/' + s + '/'), SECTION_TEXT[lang][s][0], SECTION_TEXT[lang][s][1]) for s in subhubs]
    items += [(e[0], e[1], e[2]) for e in members]
    lis = ''.join(f'<li><a href="{uu}">{esc(t)}</a>' + (f'<span>{esc(d)}</span>' if d else '') + '</li>' for uu, t, d in items)
    body_html = (f'<h1>{esc(label)}</h1>\n<p>{esc(line)}</p>\n<p><strong>{esc(DEFINITION[lang])}</strong></p>\n'
                 f'<h2 id="pages">{u["in_section"]}</h2>\n<ul class="map">{lis}</ul>')
    crumb_html = ' <span aria-hidden="true">›</span> '.join(f'<a href="{uu}">{esc(nm)}</a>' for nm, uu in crumbs)
    body = (f'<main class="art"><article>\n<nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>\n{body_html}\n'
            f'<p class="meta">{u["updated"]}: <time datetime="{updated}">{fmt_date(updated, lang)}</time> · {u["team"]}</p>\n'
            '</article></main>')
    graph = site_ld(lang, prefix) + [
        {'@type': 'DefinedTermSet' if sec == 'glossary' else 'CollectionPage', 'name': label, 'url': SITE + me,
         'inLanguage': lang, 'description': line},
        crumbs_ld(crumbs + [(label, me)])]
    title = f'{label} | {NAME}'
    page = page_html(lang, title, line, me, lang_urls, md_url_of(me), graph, body, 'website',
                     CT[lang] + sec.replace('/', '-'), sections_here=sections_here, prefix=prefix)
    md = (f'# {label}\n\n{line}\n\n**{DEFINITION[lang]}**\n\n## {u["in_section"]}\n\n'
          + '\n'.join(f'- [{t}]({SITE}{md_url_of(uu)})' + (f': {d}' if d else '') for uu, t, d in items)
          + f'\n\n---\n\n{u["updated"]}: {updated} · {u["team"]} · {SITE}{me}\n')
    entry = (me, label, line, sec, updated, md_url_of(me), md)
    return page, md, entry


def build(dst):
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    (dst / 'assets').mkdir()
    for f in ('site.css', 'lang-hint.js') + (('try-demo.js',) if demo_config() else ()):
        shutil.copy(STATIC / f, dst / 'assets' / f)
    shutil.copytree(STATIC / 'badges', dst / 'assets' / 'badges')
    for d in ('video', 'qr', 'shots'):  # promo film, App Store QR codes (make_qr.py), App Store screenshots
        if (STATIC / d).is_dir():
            shutil.copytree(STATIC / d, dst / 'assets' / d)
    shutil.copytree(STATIC / 'icon', dst / 'icon')
    if (STATIC / 'share').is_dir():
        shutil.copytree(STATIC / 'share', dst / 'share')
    for f in ('favicon.ico', 'apple-touch-icon.png'):
        shutil.copy(STATIC / f, dst / f)

    order = sitemap_order()
    pages = read_content()
    published = {c: [] for c, _, _, _ in LANGS}   # (url, title, description, section, lastmod, md_url, md_text)

    # which sections each language has (for the footer and the section home pages)
    sections_here = {c: set() for c, _, _, _ in LANGS}
    for path, ls in pages.items():
        sec = section_of(path)
        for lang in ls:
            if sec:
                sections_here[lang].add(sec)
                if '/' in sec:
                    sections_here[lang].add(sec.split('/')[0])
    ARTICLE_LANGS.clear()
    ARTICLE_LANGS.update(c for c in sections_here if sections_here[c])

    def langs_with(path):
        """{lang: url} of every language this article or section home exists in."""
        sec = path.strip('/') if path.endswith('/') else None
        return {c: url_of(p, path) for c, p, _, _ in LANGS if c in pages.get(path, {}) or sec in sections_here[c]}

    # ---- content pages
    for path in sorted(pages, key=lambda p: (order.get(p, 10_000), p)):
        langs_here = pages[path]
        lang_urls = langs_with(path)
        for lang, prefix, _, _ in LANGS:
            if lang not in langs_here:
                continue
            fm, body, src = langs_here[lang]
            page, md_text, entry = content_page(fm, body, lang, prefix, lang_urls, path, sections_here[lang])
            u = lang_urls[lang]
            check(page, str(src.relative_to(REPO)), lang)
            write(out_file(dst, u, '.html'), page)
            write(out_file(dst, u, '.md'), md_text)
            published[lang].append(entry)

    # ---- section home pages the content doesn't have
    for sec in [s for s in SECTION_KEYS if s]:
        hub = '/' + sec + '/'
        lang_urls = langs_with(hub)
        for lang, prefix, _, _ in LANGS:
            if lang not in lang_urls or lang in pages.get(hub, {}):  # no articles there, or it has its own index.md
                continue
            members = [e for e in published[lang] if e[3] == sec and e[0] != lang_urls[lang]]
            subs = [s for s in SECTION_KEYS if s.startswith(sec + '/') and s in sections_here[lang]]
            page, md_text, entry = hub_page(sec, lang, prefix, members, subs, lang_urls, sections_here[lang])
            check(page, f'{lang} section home {hub}', lang)
            write(out_file(dst, lang_urls[lang], '.html'), page)
            write(out_file(dst, lang_urls[lang], '.md'), md_text)
            published[lang].append(entry)

    for lang in published:  # section homes first within their section (lists on /sitemap and in llms.txt)
        published[lang].sort(key=lambda e: not e[0].endswith('/'))

    # ---- main pages
    core_entries = {c: [] for c, _, _, _ in LANGS}
    page_langs = {page: [c for c, _, _, _ in LANGS if page in CORE or page in pillars(c)] for page in CORE + list(PILLARS)}
    page_langs.update({page: ['en'] for page in APP_PAGES})
    check_legal_text()
    for lang, prefix, folder, _ in LANGS:
        for f in sorted((PAGES / folder).glob('*.html')):
            if f.stem not in page_langs:
                problems.append(f'{f.relative_to(REPO)}: not a main page (CORE), core keyword page (PILLARS) or app page (APP_PAGES): '
                                'add it to build_site.py')
        for page in page_langs:
            if lang not in page_langs[page]:
                continue  # a core keyword page this language doesn't have
            src = PAGES / folder / f'{page}.html'
            if not src.is_file():
                problems.append(f'missing {src.relative_to(REPO)}')
                continue
            raw = fill(src.read_text(encoding='utf-8'), lang, page)
            title = html.unescape(re.search(r'<title>(.*?)</title>', raw, re.S).group(1).strip())
            desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)">', raw).group(1))
            main = re.search(r'<main\b.*?</main>', raw, re.S).group(0)
            main = re.sub(rf'href="/(?!/|(?:{"|".join(APP_PAGES)})")', f'href="{prefix}/', main) if prefix else main
            main = re.sub(r'<!--.*?-->', '', main, flags=re.S)
            lang_urls = {c: url_of(p, core_path(page)) for c, p, _, _ in LANGS if c in page_langs[page]}
            me = lang_urls[lang]
            h1 = strip_tags(re.search(r'<h1[^>]*>(.*?)</h1>', main, re.S).group(1))
            graph = site_ld(lang, prefix)
            if page in ('home', 'download', 'pricing'):
                graph.append(app_ld(lang, prefix))
            if page == 'about':
                graph.append({'@type': 'AboutPage', 'name': title, 'url': SITE + me, 'inLanguage': lang,
                              'about': {'@id': SITE + '/#org'}})
            qa = [(strip_tags(q), strip_tags(a)) for q, a in
                  re.findall(r'<div class="qa"[^>]*>\s*<h[23][^>]*>(.*?)</h[23]>(.*?)</div>', main, re.S)]
            if qa:
                graph.append({'@type': 'FAQPage', 'inLanguage': lang, 'url': SITE + me, 'mainEntity': [
                    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in qa]})
            if page != 'home':
                graph.append(crumbs_ld([(UI[lang]['home'], url_of(prefix, '/')), (h1, me)]))
            ct = CT[lang] + page
            t = page_html(lang, title, desc, me, lang_urls, md_url_of(me), graph, main, 'website', ct, cur=page,
                          sections_here=sections_here[lang], prefix=prefix,
                          head_first=home_redirect() if me == '/' else '')
            check(t, f'{src.relative_to(REPO)}', lang)
            write(out_file(dst, me, '.html'), t)
            md_text = main_md(main, lang, me)
            write(out_file(dst, me, '.md'), md_text)
            core_entries[lang].append((me, title, desc, '', git_date(src), md_url_of(me), md_text))
        published[lang] = core_entries[lang] + published[lang]

    write(dst / '404.html', not_found_page())
    for lang, prefix, _, _ in LANGS:
        if lang in ARTICLE_LANGS:
            articles_page(dst, lang, prefix, published, sections_here[lang])
        sitemap_page(dst, lang, prefix, published, sections_here[lang])
    sitemap_xml(dst, published)
    llms(dst, published)
    write(dst / 'robots.txt', ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in AI_BOTS)
          + f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    write(dst / f'{INDEXNOW_KEY}.txt', INDEXNOW_KEY)
    return published


def not_found_page():
    """One page for every missing address, English, Chinese and Spanish (CloudFront serves it with status 404)."""
    e, z, s = UI['en'], UI['zh-Hans'], UI['es']
    body = (f'<main class="art"><article>\n<h1>{e["nf_title"]}</h1>\n<p>{e["nf_text"]}</p>\n'
            '<ul><li><a href="/">CatchLine home</a></li><li><a href="/download">Download CatchLine</a></li>'
            '<li><a href="/faq">FAQ</a></li><li><a href="/sitemap">Every page on the site</a></li></ul>\n'
            f'<div lang="zh-Hans"><h2>{z["nf_title"]}</h2>\n<p>{z["nf_text"]}</p>\n'
            '<ul><li><a href="/zh/">CatchLine 主页</a></li><li><a href="/zh/download">下载 CatchLine</a></li>'
            '<li><a href="/zh/faq">常见问题</a></li><li><a href="/zh/sitemap">网站地图</a></li></ul></div>\n'
            f'<div lang="es"><h2>{s["nf_title"]}</h2>\n<p>{s["nf_text"]}</p>\n'
            '<ul><li><a href="/es/">Inicio de CatchLine</a></li><li><a href="/es/download">Descargar CatchLine</a></li>'
            '<li><a href="/es/faq">Preguntas frecuentes</a></li><li><a href="/es/sitemap">Mapa del sitio</a></li></ul></div>\n'
            '</article></main>')
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>Page not found | {NAME}</title>\n<meta name="robots" content="noindex">\n'
            '<link rel="icon" href="/favicon.ico" sizes="48x48">\n<link rel="icon" href="/icon/catchline.svg" type="image/svg+xml">\n'
            f'<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n<link rel="stylesheet" href="{asset_url("site.css")}">\n'
            '</head>\n<body>\n' + top_bar('en', '', 'site-404') + body + '\n' + footer('en', '', ()) + '</body>\n</html>\n')


def articles_page(dst, lang, prefix, published, sections_here):
    """/articles: every article of this language, newest first, with the section it is in (owner, 2026-12-06: a
    link to the articles, like maosika.com's 文章 / 干货). Only for a language that has articles."""
    t = ARTICLES_TEXT[lang]
    secs = [s for s in SECTION_KEYS if s]
    rows = sorted((e for e in published[lang] if e[3] in secs and not e[0].endswith('/')),
                  key=lambda e: (e[4] or '', e[1]), reverse=True)
    hubs = [s for s in secs if s in sections_here and '/' not in s]
    newest = max([e[4] for e in rows if e[4]] or [AS_OF])
    me = url_of(prefix, '/articles')
    lang_urls = {c: url_of(p, '/articles') for c, p, _, _ in LANGS if c in ARTICLE_LANGS}
    u = UI[lang]
    hub_links = ' · '.join(f'<a href="{url_of(prefix, "/" + s + "/")}">{SECTION_TEXT[lang][s][0]}</a>' for s in hubs)
    li = ''.join(f'<li><a href="{e[0]}">{esc(e[1])}</a><span>{SECTION_TEXT[lang][e[3]][0]}'
                 + (f' · <time datetime="{e[4]}">{fmt_date(e[4], lang)}</time>' if e[4] else '')
                 + (f' · {esc(e[2])}' if e[2] else '') + '</span></li>' for e in rows)
    body = (f'<main class="art"><article>\n<nav class="crumbs" aria-label="Breadcrumb"><a href="{url_of(prefix, "/")}">{u["home"]}</a></nav>\n'
            f'<h1>{t["title"]}</h1>\n<p>{t["lede"]} <strong>{esc(DEFINITION[lang])}</strong></p>\n'
            + (f'<p>{t["by_section"]}: {hub_links}</p>\n' if hub_links else '')
            + f'<ul class="map">{li}</ul>\n'
            f'<p class="meta">{u["updated"]}: <time datetime="{newest}">{fmt_date(newest, lang)}</time> · {u["team"]}</p>\n'
            '</article></main>')
    graph = site_ld(lang, prefix) + [
        {'@type': 'CollectionPage', 'name': t['title'], 'url': SITE + me, 'inLanguage': lang, 'description': t['lede']},
        crumbs_ld([(u['home'], url_of(prefix, '/')), (t['title'], me)])]
    page = page_html(lang, f'{t["title"]} | {NAME}', t['lede'], me, lang_urls, md_url_of(me), graph, body,
                     'website', CT[lang] + 'articles', sections_here=sections_here, prefix=prefix)
    check(page, f'{lang} articles', lang)
    write(out_file(dst, me, '.html'), page)
    md = (f'# {t["title"]}\n\n{t["lede"]} **{DEFINITION[lang]}**\n\n'
          + '\n'.join(f'- [{e[1]}]({SITE}{e[5]})' + (f' ({e[4]})' if e[4] else '') + (f': {e[2]}' if e[2] else '') for e in rows)
          + f'\n\n---\n\n{NAME} · {SITE}{me}\n')
    write(out_file(dst, me, '.md'), md)
    # listed with the main pages ('' section: site map page, llms.txt); lastmod = when the list last changed
    published[lang].append((me, t['title'], t['lede'], '', newest, md_url_of(me), md))


def sitemap_page(dst, lang, prefix, published, sections_here):
    u = UI[lang]
    groups, md_groups = [], []
    for key in SECTION_KEYS:
        rows = [e for e in published[lang] if e[3] == key]
        if key == 'glossary':
            rows.sort(key=lambda e: (not e[0].endswith('/'), e[1].lower()))
        if rows:
            label, d = SECTION_TEXT[lang][key]
            li = ''.join(f'<li><a href="{e[0]}">{esc(e[1])}</a>' + (f'<span>{esc(e[2])}</span>' if e[2] else '') + '</li>'
                         for e in rows)
            groups.append(f'<h2 id="{(key or "product").replace("/", "-")}">{label}</h2>\n<p>{d}</p>\n<ul class="map">{li}</ul>')
            md_groups.append(f'## {label}\n\n{d}\n\n' + '\n'.join(f'- [{e[1]}]({SITE}{e[0]})' + (f': {e[2]}' if e[2] else '') for e in rows))
    me = url_of(prefix, '/sitemap')
    lang_urls = {c: url_of(p, '/sitemap') for c, p, _, _ in LANGS}
    graph = site_ld(lang, prefix) + [crumbs_ld([(u['home'], url_of(prefix, '/')), (u['sitemap'], me)])]
    body = (f'<main class="art"><article>\n<nav class="crumbs" aria-label="Breadcrumb"><a href="{url_of(prefix, "/")}">{u["home"]}</a></nav>\n'
            f'<h1>{u["sitemap"]}</h1>\n<p>{u["sitemap_lede"]} <strong>{esc(DEFINITION[lang])}</strong></p>\n'
            + '\n'.join(groups) + '\n</article></main>')
    t = page_html(lang, f'{u["sitemap"]} | {NAME}', u['sitemap_lede'], me, lang_urls, md_url_of(me), graph, body,
                  'website', CT[lang] + 'sitemap', sections_here=sections_here, prefix=prefix)
    check(t, f'{lang} sitemap', lang)
    write(out_file(dst, me, '.html'), t)
    md = f'# {u["sitemap"]}\n\n{u["sitemap_lede"]} **{DEFINITION[lang]}**\n\n' + '\n\n'.join(md_groups) + f'\n\n---\n\n{NAME} · {SITE}{me}\n'
    write(out_file(dst, me, '.md'), md)
    published[lang].append((me, u['sitemap'], u['sitemap_lede'], 'sitemap', AS_OF, md_url_of(me), md))


def sitemap_xml(dst, published):
    by_path = {}
    for lang, prefix, _, _ in LANGS:
        for e in published[lang]:
            p = e[0][len(prefix):] if prefix and e[0].startswith(prefix + '/') else e[0]
            by_path.setdefault(p or '/', {})[lang] = e
    names = []
    for lang, prefix, _, _ in LANGS:
        rows = []
        for p, ls in by_path.items():
            if lang not in ls:
                continue
            e = ls[lang]
            alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{c}" href="{SITE}{ls[c][0]}"/>' for c, _, _, _ in LANGS if c in ls)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{default_url({c: x[0] for c, x in ls.items()})}"/>'
            lm = f'<lastmod>{e[4]}</lastmod>' if e[4] else ''
            rows.append(f'<url><loc>{SITE}{e[0]}</loc>{lm}{alts}</url>')
        name = f'sitemap-{lang.split("-")[0]}.xml'
        names.append(name)
        write(dst / name, '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
              'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(rows) + '\n</urlset>\n')
    write(dst / 'sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + ''.join(f'<sitemap><loc>{SITE}/{n}</loc></sitemap>\n' for n in names) + '</sitemapindex>\n')


def llms(dst, published):
    heads = {'': 'Product', 'use-cases': 'Use cases', 'guides': 'Guides', 'guides/troubleshooting': 'Troubleshooting',
             'compare': 'Compare', 'learn': 'Learn', 'sitemap': 'Site map', 'glossary': 'Optional'}
    for lang, prefix, _, _ in LANGS:
        out = [f'# {NAME}', '', f'> {DEFINITION[lang]}', '', UI[lang]['facts'], '']
        out += [f'- {x}' for x in KEY_FACTS[lang]]
        out.append(f'- App Store: {APP_STORE_PAGE}')
        for key in heads:  # "Optional" has to come last
            rows = [e for e in published[lang] if e[3] == key]
            if not rows:
                continue
            out += ['', f'## {heads[key]}', '']
            for e in rows:
                link = e[5] or e[0]
                out.append(f'- [{e[1]}]({SITE}{link})' + (f': {e[2]}' if e[2] else ''))
        write(dst / prefix.strip('/') / 'llms.txt', '\n'.join(out) + '\n')
    full = [e[6] for e in published['en'] if e[6]]
    write(dst / 'llms-full.txt', f'# {NAME}\n\n> {DEFINITION["en"]}\n\n' + '\n\n'.join(full))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', required=True, help='folder to write the site into (it is emptied first)')
    ap.add_argument('--as-of', help='build the site as it is on this day (YYYY-MM-DD; default today, US Eastern)')
    a = ap.parse_args()
    if a.as_of:
        datetime.date.fromisoformat(a.as_of)
        AS_OF = a.as_of
    out = pathlib.Path(a.out).resolve()
    if out == REPO or REPO in out.parents and out.parts[len(REPO.parts)] in ('website', 'docs', 'infra', 'ios', 'web', 'backend'):
        sys.exit('refusing to write into the repo')
    pub = build(out)
    if problems:
        print('Build stopped:\n  ' + '\n  '.join(problems))
        sys.exit(1)
    n_html = sum(1 for _ in out.rglob('*.html'))
    print(f'Built {n_html} HTML files into {out} as of {AS_OF}: '
          + ', '.join(f'{lang} {len(pub[lang])} pages' for lang in pub))
