"""SEO / GEO check of the whole catchlineapp.com site, page by page (docs/marketing/website-seo.md sections 2.2, 3, 4, 5).
Taken from CouchShip's audit_site.py (PocketPane repo) on 2026-12-05; the checks are the same, the red lines are CatchLine's.

Usage (from anywhere; standard library only):
  python3 -I website/tools/audit_site.py --out <folder>            check a fresh local build
  python3 -I website/tools/audit_site.py --site <built folder> --out <folder>
  python3 -I website/tools/audit_site.py --out <folder> --live     also request every page on
                                                                                  catchlineapp.com (a few requests a second)

Writes <out>/audit.json (every finding, with the pages it is on, plus per-page numbers) and <out>/summary.txt.
Finding codes are explained in CODES below. A clean build has no findings at all; the build and publish steps
treat any finding as a stop (website-seo.md 3, "发布前检查"). Exit code 1 when there is a finding.
It never changes the site or the repo. Run it before every publish.
"""
import argparse, collections, difflib, gzip, hashlib, html, html.parser, http.client, json, pathlib, re, ssl
import subprocess, sys, tempfile, time, xml.etree.ElementTree as ET, zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_site as B  # noqa: E402  (same folder: SITE, DEFINITION, AI_BOTS, languages)
import cf_rules  # noqa: E402  (the CloudFront address rules)

SITE = B.SITE
HOST = SITE.split('//', 1)[1]
LANG_PREFIX = {c: p for c, p, _, _ in B.LANGS}
SECTIONS = ['use-cases', 'guides', 'compare', 'learn', 'glossary']
# '/', '/features', ... '/website-privacy', the core keyword pages ('/live-translation-app' ...) and the app's own pages
CORE_PATHS = [B.core_path(p) for p in B.CORE + list(B.PILLARS) + B.APP_PAGES]
OLD_TAGLINE = re.compile(r'catch every word', re.I)

CODES = {
    # crawl / index
    'canonical-missing': 'no <link rel="canonical">', 'canonical-many': 'more than one canonical',
    'canonical-not-self': 'canonical does not point at the page itself',
    'hreflang-missing-self': 'hreflang list does not include the page itself',
    'hreflang-no-xdefault': 'no hreflang="x-default"', 'hreflang-xdefault-not-en': 'x-default is not the English page (or, without one, the first language that has the page)',
    'hreflang-target-missing': 'an hreflang points at a page that is not published',
    'hreflang-not-reciprocal': 'page A lists B, but B does not list A back (or the language code differs)',
    'html-lang-mismatch': '<html lang> differs from the page\'s own hreflang code',
    'link-broken': 'internal link to a page that does not exist', 'link-redirect': 'internal link goes through a redirect',
    'anchor-missing': 'internal link to #id that is not on the target page',
    'orphan': 'no other page links here (the /sitemap page and llms.txt do not count)',
    'section-home-missing-page': 'a section home page does not link to every page in its section',
    'sitemap-missing-page': 'published page not in the sitemap', 'sitemap-extra-url': 'sitemap URL that is not a published page',
    'sitemap-loc-not-canonical': 'sitemap <loc> differs from that page\'s canonical',
    'sitemap-hreflang-differs': 'sitemap alternates differ from the page\'s <head> hreflang',
    'sitemap-lastmod-differs': 'sitemap lastmod differs from the date on the page', 'sitemap-no-lastmod': 'sitemap URL without lastmod',
    'robots-bot-missing': 'a crawler from website-seo.md 3 is not named in robots.txt', 'robots-no-sitemap': 'robots.txt has no Sitemap line',
    'stray-html': 'HTML file that is reachable but is not a page (no canonical, not in the sitemap)',
    '404-looks-like-home': '404.html is a copy of the home page (same title and canonical)',
    # head
    'title-missing': 'no <title>', 'title-long': 'title wider than 60 (a CJK character counts 2), cut in search results',
    'title-dup': 'same title as another page in the same language',
    'desc-missing': 'no meta description', 'desc-long': 'description wider than 150 (a CJK character counts 2)',
    'desc-dup': 'same description as another page in the same language',
    'og-missing': 'no Open Graph tags', 'og-image-missing': 'no og:image (shared links show no picture)',
    'twitter-missing': 'no twitter:card', 'viewport-missing': 'no viewport meta', 'icon-missing': 'no favicon link',
    'apple-icon-missing': 'no apple-touch-icon', 'noindex': 'page says noindex',
    'md-alt-missing': 'no <link rel="alternate" type="text/markdown"> (and no .md copy of this page)',
    # structured data
    'ld-missing': 'no JSON-LD at all', 'ld-parse-error': 'JSON-LD does not parse', 'ld-type-missing': 'a type website-seo.md 3 asks for is missing',
    'ld-faq-not-visible': 'FAQPage question or answer is not word-for-word on the page',
    'ld-faq-missing': 'page shows questions and answers but has no FAQPage', 'ld-howto-step-not-visible': 'HowTo step not on the page',
    'ld-date-differs': 'dateModified differs from the "Last updated" date on the page',
    'ld-crumb-broken': 'BreadcrumbList item is not a published page', 'ld-article-no-image': 'Article/TechArticle has no image',
    'ld-term-name-differs': 'DefinedTermSet lists a term under a different name than the term page uses',
    # content
    'h1-count': 'not exactly one <h1>', 'heading-skip': 'heading level jumps (e.g. h2 -> h4)',
    'lead-length': 'first paragraph outside 40-80 words (English) / 80-150 characters (Chinese)',
    'lead-no-name': 'first paragraph does not name CatchLine in full',
    'definition-missing': 'the one-sentence definition (website-seo.md 5.2) is not on the page',
    'who-for-missing': 'no "Who this is for" box', 'updated-missing': 'no visible "Last updated" date',
    'links-rule': 'article does not link to /features, at least 1 other article and /download',
    'h2-no-question': 'no H2 is a question', 'thin': 'short article (under 300 English words / 600 Chinese characters)',
    'near-duplicate': 'two pages share much of their wording', 'img-no-alt': '<img> without alt / role="img" without a label',
    'redline-hit': 'wording that website-seo.md 5.5 forbids (CatchLine red lines; Chinese pages also 5.8; read by hand)',
    'tagline-in-title': '"Catch every word" in a title, heading, share title or share image text: titles use '
                        '"Catch every line." (website-seo.md 1, owner 2026-12-05)',
    'no-sources': 'compare/learn page with no outside source link',
    # GEO files
    'md-missing': 'content page has no .md copy', 'md-differs': '.md text and page text differ a lot',
    'llms-link-broken': 'llms.txt link to a file that does not exist', 'llms-missing-page': 'published page not listed in llms.txt',
    'llms-full-missing-page': 'English page not in llms-full.txt',
    # live
    'live-status': 'unexpected status code', 'live-redirect': 'redirect is wrong (code, target or chain)',
    'live-ctype': 'wrong Content-Type', 'live-no-compress': 'not compressed', 'live-differs': 'live file differs from the build',
    'live-no-md-canonical-header': '.md has no Link: rel="canonical" header', 'live-bot-blocked': 'a crawler User-Agent is refused',
    'live-cache': 'short browser cache',
}


def norm(s):
    return re.sub(r'\s+', ' ', html.unescape(s)).strip()


def width(s):
    """Display width the way search results cut titles: a Chinese, Japanese or Korean character or full-width
    punctuation counts 2, anything else 1. Titles over 60 and descriptions over 150 get cut."""
    return sum(2 if re.match(r'[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe4f\uff00-\uff60\uffe0-\uffe6]', ch) else 1
               for ch in s)


def is_zh(lang):
    return lang.startswith('zh') or lang in ('ja',)


# ------------------------------------------------------------------------------------------- page parser

class Page(html.parser.HTMLParser):
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = None
        self.metas = {}
        self.links = []
        self.heads = []          # (level, text, in_article)
        self.imgs = []           # (src, alt or None)
        self.unlabelled_img_roles = 0
        self.anchors = []        # (href, text, zone)  zone: article | nav | foot | body
        self.ids = set()
        self.ld = []
        self.text, self.art_text, self.paras = [], [], []
        self.times = []
        self.scripts_inline = self.scripts_ext = 0
        self.script_bytes = self.style_bytes = 0
        self._skip = 0           # inside script/style/template
        self._script_kind = None
        self._art = self._nav = self._foot = 0
        self._h = None
        self._a = None
        self._p = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.add(a['id'])
        if a.get('role') == 'img' and not (a.get('aria-label') or a.get('aria-labelledby')):
            self.unlabelled_img_roles += 1
        if tag == 'html':
            self.lang = a.get('lang')
        elif tag == 'title' and self.title is None:
            self._in_title, self.title = True, ''
        elif tag == 'meta':
            k = a.get('name') or a.get('property')
            if k:
                self.metas.setdefault(k, []).append(a.get('content', ''))
        elif tag == 'link':
            self.links.append(a)
        elif tag in ('script', 'style', 'template'):
            self._skip += 1
            self._script_kind = (tag, a.get('type'), bool(a.get('src')))
            if tag == 'script':
                if a.get('src'):
                    self.scripts_ext += 1
                elif a.get('type') != 'application/ld+json':
                    self.scripts_inline += 1
        elif tag in ('article', 'main'):
            self._art += 1
        elif tag == 'nav':
            self._nav += 1
        elif tag == 'footer':
            self._foot += 1
        elif re.fullmatch(r'h[1-6]', tag):
            self._h = [int(tag[1]), '', self._art > 0 and not self._nav]
        elif tag == 'a' and 'href' in a:
            zone = 'nav' if self._nav else 'foot' if self._foot else 'article' if self._art else 'body'
            self._a = [a['href'], '', zone]
        elif tag == 'img':
            self.imgs.append((a.get('src', ''), a.get('alt')))
        elif tag == 'time' and a.get('datetime'):
            self.times.append(a['datetime'])
        elif tag == 'p' and self._art and not self._nav:
            self._p = ''
        if tag in ('p', 'div', 'li', 'br', 'h1', 'h2', 'h3', 'h4', 'td', 'th', 'section', 'tr'):
            self.text.append(' ')
            if self._art:
                self.art_text.append(' ')

    def handle_endtag(self, tag):
        if tag == 'title':
            self._in_title = False
        elif tag in ('script', 'style', 'template'):
            self._skip = max(0, self._skip - 1)
            self._script_kind = None
        elif tag in ('article', 'main'):
            self._art = max(0, self._art - 1)
        elif tag == 'nav':
            self._nav = max(0, self._nav - 1)
        elif tag == 'footer':
            self._foot = max(0, self._foot - 1)
        elif re.fullmatch(r'h[1-6]', tag) and self._h:
            self.heads.append((self._h[0], norm(self._h[1]), self._h[2]))
            self._h = None
        elif tag == 'a' and self._a:
            self.anchors.append((self._a[0], norm(self._a[1]), self._a[2]))
            self._a = None
        elif tag == 'p' and self._p is not None:
            self.paras.append(norm(self._p))
            self._p = None
        if tag in ('p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'td', 'th', 'section', 'tr'):
            self.text.append(' ')
            if self._art:
                self.art_text.append(' ')

    def handle_data(self, d):
        if self._skip:
            k = self._script_kind
            if k and k[0] == 'script' and k[1] == 'application/ld+json':
                self.ld.append(d)
            elif k and k[0] == 'script':
                self.script_bytes += len(d.encode())
            elif k and k[0] == 'style':
                self.style_bytes += len(d.encode())
            return
        if self._in_title:
            self.title += d
        self.text.append(d)
        if self._art and not self._nav:
            self.art_text.append(d)
        if self._h:
            self._h[1] += d
        if self._a:
            self._a[1] += d
        if self._p is not None:
            self._p += d


# ------------------------------------------------------------------------------------------- the site on disk

def file_to_url(rel):
    rel = rel.replace('\\', '/')
    if rel == 'index.html':
        return '/'
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    return '/' + rel[:-len('.html')]


def redirect_of(path):
    """Where the CloudFront function redirects this path (cf_rules.py = cloudfront/cf-rewrite.js), or None."""
    kind, where = cf_rules.route(path)
    return where if kind == 'redirect' else None


def path_to_file(site, path):
    """What file CloudFront serves for a path (after the function), or None."""
    kind, where = cf_rules.route(path)
    if kind != 'serve':
        return None
    f = site / where.lstrip('/')
    return f if f.is_file() else None


def resolve(site, href, base):
    """-> (kind, path, fragment) kind: external | ok | redirect | broken | other"""
    if href.startswith(('mailto:', 'tel:', 'javascript:', 'data:')):
        return 'other', href, ''
    if href.startswith(SITE):
        href = href[len(SITE):] or '/'
    if re.match(r'^[a-z]+://|^//', href):
        return 'external', href, ''
    path, _, frag = href.partition('#')
    path = path.split('?')[0]
    if not path:
        return 'ok', base, frag
    if not path.startswith('/'):
        path = re.sub(r'[^/]*$', '', base) + path
    r = redirect_of(path)
    if r:
        return 'redirect', r, frag
    return ('ok' if path_to_file(site, path) else 'broken'), path, frag


def lang_of_url(url):
    for c, p, _, _ in B.LANGS:
        if p and (url == p + '/' or url.startswith(p + '/')):
            return c
    return 'en'


def strip_lang(url):
    p = LANG_PREFIX[lang_of_url(url)]
    return url[len(p):] if p else url


def is_article(path):
    """'/guides/x' yes; '/guides/' (section home), '/features', '/sitemap' no. Same test as the links rule."""
    seg = path.split('/')[1:2]
    return bool(seg) and seg[0] in SECTIONS and not path.endswith('/')


def md_plain(md):
    md = re.sub(r'```.*?```', ' ', md, flags=re.S)
    md = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', md)
    md = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', md)
    md = re.sub(r'^\s*(#{1,6}|>|[-*]|\d+\.)\s*', '', md, flags=re.M)
    md = re.sub(r'\*\*|`|^\|?\s*:?-{2,}.*$', '', md, flags=re.M)
    md = md.replace('|', ' ')
    return norm(md)


def words(s, lang):
    if is_zh(lang):
        return re.findall(r'[㐀-鿿]|[A-Za-z0-9]+', s)
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.-]*", s)


ZH_PUNCT = '，。、；：？！「」『』（）《》“”‘’—…·'


def zh_count(s):
    """Chinese length like Word's 字数 (website-seo.md 5.1, 负责人 2026-11-12): each CJK character and Chinese
    punctuation mark is 1, each English word or number is 1 ('CatchLine', 'iOS 18' are 2), spaces don't count.
    Same rule as geo_check.py; the English-word part is ASCII-only so 'Mac上的iPhone' is 4, not 3."""
    return (len(re.findall(r'[㐀-鿿]', s)) + sum(s.count(c) for c in ZH_PUNCT)
            + len(re.findall(r'[A-Za-z0-9][A-Za-z0-9_.\-]*', s)))


def shingles(s, lang):
    w = words(s.lower(), lang)
    n = 8 if is_zh(lang) else 5
    return {' '.join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


REDLINES = [  # (regex, why) website-seo.md 5.5: always wrong wherever they appear
    (r'(?i)medical[- ]grade|legal[- ]grade|clinical[- ]grade|\bHIPAA\b|certified (?:accuracy|accurate)|100 ?% accura'
     r'|perfect(?:ly)? accura|医疗级|法律级|百分之百准确|100 ?% ?准确', 'medical or legal grade accuracy'),
    (r'\bthousands of\b|\bmillions of\b|数千|上万|成千上万', 'unverified big number'),
    (r'(?i)★|\b[1-5](?:\.\d)?[- ]stars?\b|\brated [1-5]\b|五星好评|好评如潮', 'ratings or reviews (not without the reviewer\'s consent)'),
    (r'\bCatchline\b|\bCatch Line\b|\bCATCHLINE\b', 'brand written other than CatchLine'),
    (r'(?i)\bsuffer(?:s|ing)? from (?:deafness|hearing loss)|\bthe deaf\b|聋哑', 'wording about deaf people to avoid'),
]
# (trigger, why): a sentence with the trigger is wrong unless it also says no (doesn't, can't, isn't, 不, 不能 …)
CLAIMS = [
    (r'(?i)same (?:iPhone|phone|device)', 'captions calls on the same iPhone'),
    (r'(?i)(?:made|built|endorsed|certified|approved) by (?:Apple|Soniox)|official (?:Apple|Soniox)|(?:Apple|Soniox)\W{0,3}s official'
     r'|partner(?:ed)? with (?:Apple|Soniox)', 'presents CatchLine as Apple or Soniox'),
]
# ---- Chinese pages (website-seo.md 5.8; owner 2026-12-09). lint_article.py uses the same four lists for articles.
ZH_CLAIMS = [  # like CLAIMS: allowed in a question, or in a sentence that says no
    (r'(?i)^(?=.*(?:通话|电话|来电|FaceTime|微信语音|字幕)).*?(?:同一[台部] ?(?:iPhone|苹果手机|手机|设备)'
     r'|本机(?:上的|的)?(?:通话|电话|来电)|(?:这[台部]|自己的?|你的?) ?(?:iPhone|手机)(?:上|里)?的?(?:通话|电话|来电))',
     'captions calls on the same iPhone: iOS 不允许，写「不能」再给办法'),
    (r'(?:任何|所有|每一?[通个])的?(?:电话|通话|来电).{0,12}(?:字幕|翻译|转写|文字)', '只有另一台设备上开外放的电话才行，不说「所有电话」'),
    (r'(?i)(?:Apple|苹果(?:公司)?|Soniox) ?(?:出品|认可|认证|授权|推荐|合作|官方 ?(?:App|应用|软件|产品|合作|认证|推荐|授权|出品))',
     '不冒充苹果或服务商；苹果自己的功能写「iPhone 自带的……」'),
    (r'(?:代替|替代|取代|不再需要).{0,10}(?:口译|译员|人工翻译|专业翻译|同传|助听器|人工字幕|手语|CART)', '不说能代替口译、人工字幕、手语翻译或助听器'),
    (r'^(?!.*(?:拨打|急救电话|120|110|119|911)).*紧急(?:情况|时刻|关头|时候)', '不建议在紧急情况下依赖它'),
    (r'(?:提示|给出|生成|提供|告诉你).{0,4}(?:答案|怎么答|怎么回答)', '从不提示答案'),
]
ZH_NEG = re.compile(r'不|无法|没|未')
ZH_NOT_NEG = re.compile(r'不用|不需要|不必|不仅|不但|不只|不光|不管|不论|不错|不同|不断|不过|差不多|没问题|没关系|(.)不\1')  # 不 that is no "no"
ZH_REDLINES = [  # wrong wherever they appear
    (r'医疗级|法律级|法庭级|司法级|百分之?百|100 ?% ?(?:准|正确|识别|听懂)|零(?:误差|错误|延迟)|0 ?延迟|一字不[差漏错落]|秒懂|完全听懂',
     '不承诺准确度或效果'),
    (r'(?:准确率|识别率|正确率).{0,10}\d+(?:\.\d+)? ?%', '不写准确率数字'),
    (r'(?:\d+ ?[千万亿]|[几数成上百千][千万亿])多?(?:名|位|个)?(?:用户|人(?:在用|使用|都在|选择))', '不编人数'),
    (r'聋哑|聋子|哑巴|残废|残疾(?!人?(?:联合会|法|证))|残障|正常人|健全人', '写「聋人」「听力不好的人」「听障者」「听力正常的人」'),
    (r'(?:对方|别人|面试官|考官|同事|老板|领导|老师|其他人|旁人|参会者|大家|没有?人)[^。，；！？]{0,8}'
     r'(?:不会(?:知道|发现|察觉|注意|看到|看出)|看不[到出见]|不知道你在?用|察觉不|发现不|没发现|知道你在用|看得出)'
     r'|悄悄|偷偷|暗中|神不知鬼不觉|不被(?:发现|察觉)|不会被(?:发现|察觉|看)|防检测|作弊', '不暗示别人不知道你在用'),
    (r'(?i)会议机器人|机器人.{0,6}(?:会议|入会|参会|进会|旁听)|[拉请让].{0,4}机器人|AI ?(?:参会|入会)助手|meeting bot', '不提会议机器人'),
    (r'敬请期待|即将(?!开始|结束)|还没(?!有?(?:说完|讲完|听完|听清|听懂|看清|看完|反应|来得及|开始|开口|结束|轮到|到))|尚未|暂未|暂不|暂时(?:不|没)'
     r'|目前还|正在开发|开发中|筹备中|(?:未来|后续|下个|下一个)(?:的)?(?:版本|更新)|以后会(?:支持|推出|加)|马上(?:推出|上线)|计划(?:推出|支持|上线|加入)',
     '按已上线写；做不到就写「不能」「不支持」，再给办法'),
    (r'必过|拿下 ?offer|再也不[怕用]', '不承诺结果'),
]
# Words the Chinese Advertising Law (广告法第九条) bans, and the hype words of website-seo.md 4.1. A question in the
# user's own words (FAQ question) may hold them; the page's own sentences, titles and headings may not.
ZH_ABSOLUTE = re.compile(
    r'最(?:好|佳|准|快|强|优|专业|先进|高级|全面|全(?!部)|便宜|低价|靠谱|可靠|稳|受欢迎|流行|火|热门|流畅|智能|权威|实用|划算|方便|值得)'
    r'|最大(?!的?(?:区别|不同|差别|限制|问题|缺点|好处|长处|坏处|难点|难处|障碍|字|音量))'
    r'|(?:排名|排行|行业|业内|全国|国内|全球|世界|全网|市场|销量|下载量) ?第一'
    r'|第一(?![步句次遍行段条项种页天轮屏张节章题问部份代位人时反语眼]|个(?!支持|能|可以|做到|实现|推出)|[，、：]|手)|(?i:No\. ?1\b)'
    r'|唯一(?!的?例外)|首[个款家创](?!字)|独家|遥遥领先|领先|顶级|顶尖|国家级|世界级|极致|终极|史上|王者|之王|冠军|全网|绝对(?!值)|完美|万能'
    r'|强大|无缝|革命性|颠覆|轻松搞定|黑科技|神器')
NEG = re.compile(r"(?i)\b(?:no|not|isn't|doesn't|don't|can't|cannot|won't|never|without)\b|不|无法|没有|没法")
# Apple's own features really do work on calls on the same iPhone; saying so is fair comparison, not a CatchLine claim.
APPLE_FEATURE = re.compile(r'Live Captions|Live Translation|FaceTime|\bApple\b|实时字幕|实时翻译|苹果')


def claim_hits(text, zh=False):
    hits = []
    for s in re.split(r'(?<=[.!?。！？])\s*|\n' if zh else r'(?<=[.!?。！？])\s*', text):
        no = ZH_NEG.search(ZH_NOT_NEG.sub('', s)) if zh else NEG.search(s)
        for rx, why in ZH_CLAIMS if zh else CLAIMS:
            if re.search(rx, s) and not no and not s.rstrip().endswith(("?", "？")):
                if why.startswith('captions calls') and APPLE_FEATURE.search(s) and 'CatchLine' not in s:
                    continue
                hits.append((why, s.strip()[:160]))
    return hits


def own_words(raw):
    """The text of a page without its FAQ questions (the user's words) and its list of sources (other sites' titles)."""
    raw = re.sub(r'(<div class="qa"[^>]*>\s*)<h[23][^>]*>.*?</h[23]>', r'\1', raw, flags=re.S)
    p = Page()
    p.feed(re.sub(r'<section class="sources">.*?</section>', '', raw, flags=re.S))
    return norm(' '.join([p.title or '', *p.metas.get('description', []), ''.join(p.text)]))


def audit_local(site, out):
    site = pathlib.Path(site)
    find = collections.defaultdict(list)    # code -> [(url, detail)]
    pages, stray = {}, []
    for f in sorted(site.rglob('*.html')):
        rel = f.relative_to(site).as_posix()
        if rel == '404.html':
            continue
        p = Page()
        t = f.read_text(encoding='utf-8')
        p.feed(t)
        url = file_to_url(rel)
        if rel.startswith('img/'):
            stray.append((url, p))
            continue
        p.raw, p.file, p.url = t, f, url
        pages[url] = p

    def add(code, url, detail=''):
        find[code].append((url, detail))

    for url, p in stray:
        noidx = any('noindex' in c for c in p.metas.get('robots', []))
        canon = [l for l in p.links if l.get('rel') == 'canonical']
        if not noidx and not canon:
            add('stray-html', url, 'no noindex, no canonical')

    # -- sitemap
    ns = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9', 'x': 'http://www.w3.org/1999/xhtml'}
    smap = {}
    idx = ET.parse(site / 'sitemap.xml').getroot()
    for loc in idx.findall('s:sitemap/s:loc', ns):
        part = site / loc.text.rsplit('/', 1)[1]
        for u in ET.parse(part).getroot().findall('s:url', ns):
            l = u.find('s:loc', ns).text
            lm = u.find('s:lastmod', ns)
            alts = {(a.get('hreflang'), a.get('href')) for a in u.findall('x:link', ns)}
            smap[l] = (lm.text if lm is not None else None, alts, part.name)

    stats = {}
    by_lang = collections.defaultdict(list)
    incoming = collections.Counter()
    from_article = collections.Counter()
    for url, p in pages.items():
        by_lang[lang_of_url(url)].append(url)
    for url, p in pages.items():
        lang = lang_of_url(url)
        zh = is_zh(lang)
        me = SITE + url
        # canonical / hreflang
        canon = [l['href'] for l in p.links if l.get('rel') == 'canonical']
        if not canon:
            add('canonical-missing', url)
        elif len(canon) > 1:
            add('canonical-many', url)
        elif canon[0] != me:
            add('canonical-not-self', url, canon[0])
        alts = {(l.get('hreflang'), l['href']) for l in p.links if l.get('rel') == 'alternate' and l.get('hreflang')}
        p.alts = alts
        own = [c for c, h in alts if h == me and c != 'x-default']
        if not own:
            add('hreflang-missing-self', url)
        elif p.lang not in own:
            add('html-lang-mismatch', url, f'lang={p.lang} hreflang={own}')
        xd = [h for c, h in alts if c == 'x-default']
        if not xd:
            add('hreflang-no-xdefault', url)
        elif xd[0] != SITE + next(p_ + strip_lang(url) for p_ in LANG_PREFIX.values() if p_ + strip_lang(url) in pages):
            add('hreflang-xdefault-not-en', url, xd[0])
        for c, h in alts:
            if not h.startswith(SITE) or h[len(SITE):] not in pages:
                add('hreflang-target-missing', url, f'{c} {h}')
        # sitemap
        if me not in smap:
            add('sitemap-missing-page', url)
        else:
            lm, salts, _ = smap[me]
            if salts != alts:
                add('sitemap-hreflang-differs', url, f'sitemap-only={sorted(salts - alts)} head-only={sorted(alts - salts)}')
            if not lm:
                add('sitemap-no-lastmod', url)
            elif p.times and lm != p.times[-1]:
                add('sitemap-lastmod-differs', url, f'sitemap {lm} page {p.times[-1]}')
        # head
        title = norm(p.title or '')
        if not title:
            add('title-missing', url)
        elif width(title) > 60:
            add('title-long', url, f'{width(title)}: {title}')
        desc = norm((p.metas.get('description') or [''])[0])
        if not desc:
            add('desc-missing', url)
        elif width(desc) > 150:
            add('desc-long', url, f'{width(desc)}: {desc}')
        if not any(k.startswith('og:') for k in p.metas):
            add('og-missing', url)
        elif 'og:image' not in p.metas:
            add('og-image-missing', url)
        if 'twitter:card' not in p.metas:
            add('twitter-missing', url)
        if 'viewport' not in p.metas:
            add('viewport-missing', url)
        if any('noindex' in c for c in p.metas.get('robots', [])):
            add('noindex', url)
        rels = [l.get('rel', '') for l in p.links]
        if 'icon' not in rels and 'shortcut icon' not in rels:
            add('icon-missing', url)
        if 'apple-touch-icon' not in rels:
            add('apple-icon-missing', url)
        md_alt = [l['href'] for l in p.links if l.get('type') == 'text/markdown']
        if not md_alt:
            add('md-alt-missing', url)
        # links
        for href, text, zone in p.anchors:
            kind, path, frag = resolve(site, href, url)
            if kind == 'broken':
                add('link-broken', url, f'{href} ({zone})')
            elif kind == 'redirect':
                add('link-redirect', url, f'{href} -> {path} ({zone})')
            if kind in ('ok', 'redirect'):
                target = path if kind == 'ok' else path
                if target != url and not url.endswith(('/sitemap', '/articles')) and lang_of_url(target) == lang:
                    incoming[target] += 1
                    if zone == 'article':
                        from_article[target] += 1
                if frag and kind == 'ok':
                    tp = pages.get(target)
                    if tp is not None and frag not in tp.ids:
                        add('anchor-missing', url, href)
        # structured data
        graph = []
        for raw in p.ld:
            try:
                d = json.loads(raw)
                graph += d.get('@graph', [d])
            except ValueError as e:
                add('ld-parse-error', url, str(e))
        types = collections.Counter(g.get('@type') for g in graph)
        p.types = types
        if not graph:
            add('ld-missing', url)
        path = strip_lang(url)
        sec = path.strip('/').split('/')[0] if path != '/' else ''
        want = {'Organization', 'WebSite'}
        if path != '/':
            want.add('BreadcrumbList')
        if path in ('/', '/download', '/pricing'):
            want.add('SoftwareApplication')
        if path == '/faq':
            want.add('FAQPage')
        if sec == 'guides' and path not in ('/guides/', '/guides/troubleshooting/'):
            want.add('TechArticle')
        if sec in ('compare', 'learn', 'use-cases') and not path.endswith('/'):
            want.add('TechArticle|Article')
        if sec == 'glossary':
            want.add('DefinedTermSet' if path == '/glossary/' else 'DefinedTerm')
        for w in sorted(want):
            if not any(t in types for t in w.split('|')):
                add('ld-type-missing', url, w)
        vis = norm(''.join(p.text))
        for g in graph:
            ty = g.get('@type')
            if ty == 'FAQPage':
                for q in g.get('mainEntity', []):
                    if norm(q['name']) not in vis:
                        add('ld-faq-not-visible', url, 'Q: ' + q['name'][:80])
                    if norm(q['acceptedAnswer']['text']) not in vis:
                        add('ld-faq-not-visible', url, 'A: ' + q['acceptedAnswer']['text'][:80])
            elif ty == 'HowTo':
                for s in g.get('step', []):
                    if norm(s['text']) not in vis:
                        add('ld-howto-step-not-visible', url, s['text'][:80])
            elif ty in ('TechArticle', 'Article'):
                if p.times and g.get('dateModified') != p.times[-1]:
                    add('ld-date-differs', url, f"{g.get('dateModified')} vs {p.times[-1]}")
                if 'image' not in g:
                    add('ld-article-no-image', url)
            elif ty == 'BreadcrumbList':
                for it in g.get('itemListElement', []):
                    u = it.get('item', '')
                    if not u.startswith(SITE) or u[len(SITE):] not in pages:
                        add('ld-crumb-broken', url, u)
        if 'FAQPage' not in types and (path == '/faq' or len(re.findall(r'class="qa"', p.raw)) >= 2):
            add('ld-faq-missing', url)
        # tagline: "Catch every line." in every title position, "Catch every word" only inside sentences
        title_spots = [('title', title)] + [(f'h{h[0]}', h[1]) for h in p.heads]
        title_spots += [(m.group(1), html.unescape(m.group(2))) for m in re.finditer(
            r'<meta (?:property|name)="((?:og|twitter):(?:title|image:alt))" content="([^"]*)"', p.raw)]
        for where, t in title_spots:
            if OLD_TAGLINE.search(t or ''):
                add('tagline-in-title', url, f'{where}: {t[:80]}')
        # content
        h1 = [h for h in p.heads if h[0] == 1]
        if len(h1) != 1:
            add('h1-count', url, f'{len(h1)}: ' + ' | '.join(h[1][:40] for h in h1))
        lv = [h[0] for h in p.heads]
        for a_, b_ in zip(lv, lv[1:]):
            if b_ > a_ + 1:
                add('heading-skip', url, f'h{a_} -> h{b_}')
                break
        is_content = path not in CORE_PATHS and path not in ('/sitemap', '/articles')
        art = norm(''.join(p.art_text))
        nwords = len(words(art, lang))
        p_stat = {'lang': lang, 'bytes': len(p.raw.encode()), 'gzip': len(zlib.compress(p.raw.encode(), 6)),
                  'inline_scripts': p.scripts_inline, 'script_bytes': p.script_bytes, 'style_bytes': p.style_bytes,
                  'text_bytes': len(vis.encode()), 'title': title, 'title_len': len(title), 'desc_len': len(desc),
                  'words': nwords, 'types': sorted(t for t in types if t)}
        p_stat['text_share'] = round(p_stat['text_bytes'] / p_stat['bytes'], 3)
        stats[url] = p_stat
        for src, alt in p.imgs:
            if alt is None:
                add('img-no-alt', url, src[:60])
        if p.unlabelled_img_roles:
            add('img-no-alt', url, f'{p.unlabelled_img_roles} role="img" without label')
        # the app's own pages are the app's texts as they are, two of them legal: no definition added
        if url.strip('/') not in B.APP_PAGES and B.DEFINITION.get(lang) and re.sub(r'\s', '', B.DEFINITION[lang]) not in re.sub(r'\s', '', vis):  # a <br> inside is fine
            add('definition-missing', url)
        for rx, why in REDLINES:
            for m in re.finditer(rx, vis):
                ctx = vis[max(0, m.start() - 50):m.end() + 50]
                add('redline-hit', url, f'{why}: …{ctx}…')
        if zh:
            own = own_words(p.raw)
            for rx, why in ZH_REDLINES + [(ZH_ABSOLUTE, '广告法绝对化用语或吹嘘的词')]:
                for m in re.finditer(rx, own):
                    add('redline-hit', url, f'{why}: …{own[max(0, m.start() - 25):m.end() + 25]}…')
        for why, s in claim_hits(vis, zh):
            add('redline-hit', url, f'{why}: {s}')
        if not is_content:
            continue
        lead = next((x for x in p.paras if x), '')
        n = zh_count(lead) if zh else len(words(lead, lang))
        lo, hi = (80, 150) if zh else (40, 80)
        p_stat['lead'] = n
        if path.endswith('/'):
            pass  # section home pages: lists, not answers
        elif not lo <= n <= hi:
            add('lead-length', url, f'{n}')
        if not path.endswith('/') and 'CatchLine' not in lead:
            add('lead-no-name', url, lead[:80])
        if not re.search(r'Who this is for|适合谁|适合', art) and not path.endswith('/'):
            add('who-for-missing', url)
        if not p.times:
            add('updated-missing', url)
        if not path.endswith('/'):
            tgt = [strip_lang(resolve(site, h, url)[1]) for h, _, z in p.anchors if z == 'article']
            has_f = '/features' in tgt
            has_g = any(t.split('/')[1:2] and t.split('/')[1] in SECTIONS and not t.endswith('/') and t != path for t in tgt)
            has_d = '/download' in tgt
            # "at least 1 other article" only once an article went live before this one: stock articles may only
            # link to pages already live on their own go-live day, so an article with no earlier article (the
            # first one of its language, for a start) cannot have such a link. Dates are the page's last <time> (go-live day).
            if not has_g:
                mine = (p.times[-1] if p.times else '')[:10]
                if not any(is_article(strip_lang(q)) and strip_lang(q) != path and lang_of_url(q) == lang
                           and (pages[q].times[-1] if pages[q].times else '9999')[:10] < mine for q in pages):
                    has_g = True
            if not (has_f and has_g and has_d):
                add('links-rule', url, f'features={has_f} article={has_g} download={has_d}')
            h2 = [h[1] for h in p.heads if h[0] == 2 and h[1] not in ('Sources', '来源', 'Frequently asked questions', '常见问题')]
            if h2 and not any(h.rstrip().endswith(('?', '？')) for h in h2):
                add('h2-no-question', url)
            if nwords < (600 if zh else 300):
                add('thin', url, f'{nwords}')
            ext = [h for h, _, z in p.anchors if z == 'article' and resolve(site, h, url)[0] == 'external']
            if sec in ('compare', 'learn') and not ext:
                add('no-sources', url)
        # .md copy
        mdf = site / ((url.lstrip('/') + 'index.md') if url.endswith('/') else (url.lstrip('/') + '.md'))
        if not mdf.is_file():
            add('md-missing', url)
        else:
            mdt = md_plain(mdf.read_text(encoding='utf-8').rsplit('\n---\n', 1)[0])
            body = norm(re.sub(r'^.*?›', '', art, count=1)) if '›' in art[:200] else art
            body = re.split(r'Last updated:|最后更新：|最后更新:', body)[0]
            sm = difflib.SequenceMatcher(None, words(mdt, lang), words(body, lang), autojunk=False)
            r = round(sm.ratio(), 3)
            p_stat['md_ratio'] = r
            if r < 0.9:
                add('md-differs', url, f'similarity {r}')

    # cross-page: duplicates, reciprocity, orphans, near-duplicates
    for lang, urls in by_lang.items():
        for field, code in (('title', 'title-dup'), ('desc', 'desc-dup')):
            seen = collections.defaultdict(list)
            for u in urls:
                v = norm(pages[u].title or '') if field == 'title' else norm((pages[u].metas.get('description') or [''])[0])
                if v:
                    seen[v].append(u)
            for v, us in seen.items():
                if len(us) > 1:
                    for u in us:
                        add(code, u, f'same as {[x for x in us if x != u]}')
        sh = {u: shingles(norm(''.join(pages[u].art_text)), lang) for u in urls
              if strip_lang(u) not in CORE_PATHS and not u.endswith('/') and not u.endswith(('/sitemap', '/articles'))}
        keys = sorted(sh)
        for i, a_ in enumerate(keys):
            for b_ in keys[i + 1:]:
                if sh[a_] and sh[b_]:
                    j = len(sh[a_] & sh[b_]) / min(len(sh[a_]), len(sh[b_]))
                    if j >= 0.3:
                        add('near-duplicate', a_, f'{b_} overlap {j:.2f}')
    for url, p in pages.items():
        for c, h in p.alts:
            q = pages.get(h[len(SITE):]) if h.startswith(SITE) else None
            if q is None or c == 'x-default':
                continue
            if (p.lang, SITE + url) not in q.alts and not any(h2 == SITE + url for _, h2 in q.alts):
                add('hreflang-not-reciprocal', url, f'{h} does not list this page')
            elif h != SITE + url and (c, h) not in {(cc, hh) for cc, hh in q.alts if hh == h}:
                add('hreflang-not-reciprocal', url, f'{h} calls itself something else than {c}')
        if url not in incoming and strip_lang(url) not in ('/',) and not url.endswith(('/sitemap', '/articles')):
            add('orphan', url)
        sp = strip_lang(url)
        if sp.endswith('/') and sp != '/':
            members = [u for u in pages if lang_of_url(u) == lang_of_url(url) and strip_lang(u).startswith(sp)
                       and u != url and strip_lang(u).count('/') == sp.count('/')
                       or (lang_of_url(u) == lang_of_url(url) and strip_lang(u).startswith(sp) and u != url
                           and strip_lang(u).endswith('/') and strip_lang(u).count('/') == sp.count('/') + 1)]
            linked = {resolve(site, h, url)[1] for h, _, z in p.anchors if z == 'article'}
            for m in members:
                if m not in linked:
                    add('section-home-missing-page', url, m)
    for l in smap:
        if not l.startswith(SITE) or l[len(SITE):] not in pages:
            add('sitemap-extra-url', l)
    # 404
    f404 = site / '404.html'
    if f404.is_file():
        p4 = Page()
        p4.feed(f404.read_text(encoding='utf-8'))
        c4 = [l['href'] for l in p4.links if l.get('rel') == 'canonical']
        if c4 == [SITE + '/'] or norm(p4.title or '') == norm(pages['/'].title or ''):
            add('404-looks-like-home', '/404.html', f'title={norm(p4.title or "")} canonical={c4}')
    # robots
    rb = (site / 'robots.txt').read_text(encoding='utf-8')
    for bot in B.AI_BOTS:
        if f'User-agent: {bot}\n' not in rb:
            add('robots-bot-missing', '/robots.txt', bot)
    if 'Sitemap:' not in rb:
        add('robots-no-sitemap', '/robots.txt')
    # llms
    for lang, urls in by_lang.items():
        lf = site / LANG_PREFIX[lang].strip('/') / 'llms.txt'
        if not lf.is_file():
            continue
        lt = lf.read_text(encoding='utf-8')
        listed = set()
        for href in re.findall(r'\]\((https://[^)]+)\)', lt):
            path = href[len(SITE):] if href.startswith(SITE) else href
            if not (path_to_file(site, path) or path_to_file(site, path.removesuffix('.md'))):
                add('llms-link-broken', LANG_PREFIX[lang] + '/llms.txt', href)
            listed.add(re.sub(r'(index)?\.md$', '', path))
        for u in urls:
            if u not in listed:
                add('llms-missing-page', u, LANG_PREFIX[lang] + '/llms.txt')
    full = (site / 'llms-full.txt').read_text(encoding='utf-8')
    for u in by_lang['en']:
        if strip_lang(u) in CORE_PATHS or u.endswith(('/sitemap', '/articles')):
            if f'{SITE}{u}\n' not in full:
                add('llms-full-missing-page', u)
        elif f'· {SITE}{u}\n' not in full:
            add('llms-full-missing-page', u)
    return find, stats, pages, smap


# ------------------------------------------------------------------------------------------- live

class Live:
    def __init__(self, pause=0.2):
        self.pause, self.n, self.conns = pause, 0, {}

    def get(self, url, ua='catchline-site-audit/1.0', enc='gzip', method='GET'):
        scheme, rest = url.split('://', 1)
        host, _, path = rest.partition('/')
        path = '/' + path
        key = (scheme, host)
        for attempt in (1, 2):
            c = self.conns.get(key)
            if c is None:
                c = (http.client.HTTPSConnection(host, timeout=20, context=ssl.create_default_context())
                     if scheme == 'https' else http.client.HTTPConnection(host, timeout=20))
                self.conns[key] = c
            try:
                time.sleep(self.pause)
                t0 = time.monotonic()
                c.request(method, path, headers={'User-Agent': ua, 'Accept-Encoding': enc, 'Accept': '*/*'})
                r = c.getresponse()
                ttfb = time.monotonic() - t0
                body = r.read()
                self.n += 1
                h = {k.lower(): v for k, v in r.getheaders()}
                if h.get('content-encoding') == 'gzip':
                    body = gzip.decompress(body)
                return r.status, h, body, ttfb
            except (http.client.HTTPException, OSError):
                c.close()
                self.conns.pop(key, None)
                if attempt == 2:
                    raise


def audit_live(site, pages, find):
    site = pathlib.Path(site)
    L = Live()
    rows = {}

    def add(code, url, detail=''):
        find[code].append((url, detail))

    targets = []
    for url in pages:
        targets.append((url, path_to_file(site, url), 'text/html'))
        md = (url + 'index.md') if url.endswith('/') else (url + '.md')
        if (site / md.lstrip('/')).is_file():
            targets.append((md, site / md.lstrip('/'), 'text/markdown'))
    for f in ('sitemap.xml', 'sitemap-en.xml', 'sitemap-zh.xml', 'sitemap-es.xml', 'robots.txt', 'llms.txt', 'zh/llms.txt',
              'es/llms.txt', 'llms-full.txt'):
        if (site / f).is_file():
            targets.append(('/' + f, site / f, 'text/plain' if f.endswith('.txt') else 'xml'))
    for url, f, want in targets:
        st, h, body, ttfb = L.get(SITE + url)
        ct = h.get('content-type', '')
        rows[url] = {'status': st, 'ctype': ct, 'enc': h.get('content-encoding'), 'cache': h.get('cache-control'),
                     'xcache': h.get('x-cache'), 'ttfb_ms': round(ttfb * 1000), 'bytes': len(body), 'link': h.get('link')}
        if st != 200:
            add('live-status', url, f'{st}')
            continue
        if want not in ct or ('charset=utf-8' not in ct.lower() and want not in ('xml', 'text/html')):  # pages say <meta charset> first
            add('live-ctype', url, ct)
        if want in ('text/html', 'text/markdown', 'text/plain') and not h.get('content-encoding') and len(body) > 1400:
            add('live-no-compress', url, f'{len(body)} bytes')
        if hashlib.sha256(body).digest() != hashlib.sha256(f.read_bytes()).digest():
            add('live-differs', url)
        if want == 'text/markdown' and 'canonical' not in (h.get('link') or ''):
            add('live-no-md-canonical-header', url)
        # Pages: browsers revalidate every time (max-age=0, so a publish shows at once, owner 2026-12-06) and
        # CloudFront keeps them (s-maxage, cleared on every publish). Judge the CloudFront time when there is one.
        cc = h.get('cache-control') or ''
        m = re.search(r's-maxage=(\d+)', cc) or re.search(r'max-age=(\d+)', cc)
        if not m or int(m.group(1)) < 3600:
            add('live-cache', url, h.get('cache-control') or 'none')
    # redirects and odd addresses: (url, wanted status, wanted final url or None)
    W = 'www.' + HOST
    probes = [
        (f'http://{HOST}/', 301, SITE + '/'), (f'http://{W}/', 301, SITE + '/'),
        (f'https://{W}/', 301, SITE + '/'), (f'https://{W}/pricing', 301, SITE + '/pricing'),
        (f'http://{HOST}/pricing', 301, SITE + '/pricing'),
        (SITE + '/zh', 301, SITE + '/zh/'), (SITE + '/features/', 301, SITE + '/features'),
        (SITE + '/zh/features/', 301, SITE + '/zh/features'), (SITE + '/sitemap/', 301, SITE + '/sitemap'),
        (SITE + '/index.html', 301, SITE + '/'), (SITE + '/pricing.html', 301, SITE + '/pricing'),
        (SITE + '/zh/index.html', 301, SITE + '/zh/'), (SITE + '/Pricing', 404, None),
        (SITE + '/es', 301, SITE + '/es/'), (SITE + '/es/features/', 301, SITE + '/es/features'),
        (SITE + '/es/index.html', 301, SITE + '/es/'), (SITE + '/es/no-such-page', 404, None),
        (SITE + '/pricing?ct=x', 200, None), (SITE + '/no-such-page', 404, None),
        (SITE + '/zh/no-such-page', 404, None), (SITE + '/learn/no-such-page.md', 404, None),
        (SITE + '/404', 200, None), (SITE + '/404.html', 200, None),  # the 404 page itself, noindex
        (SITE + '/.env', 404, None), (SITE + '/wp-login.php', 404, None),
    ]
    for sec in [p + '/' + s for p in LANG_PREFIX.values() for s in SECTIONS]:
        if (site / sec.lstrip('/') / 'index.html').is_file():
            probes.append((SITE + sec, 301, SITE + sec + '/'))
    prows = []
    for url, want, final in probes:
        chain, cur = [], url
        for _ in range(5):
            st, h, body, _ = L.get(cur)
            chain.append((cur, st))
            if st in (301, 302, 307, 308) and h.get('location'):
                loc = h['location']
                cur = loc if '://' in loc else re.match(r'^[a-z]+://[^/]+', cur).group(0) + loc
                continue
            break
        first = chain[0][1]
        end = chain[-1]
        ok = (first == want) and (final is None or end[0] == final) and len(chain) <= 2 + (url.startswith('http://www'))
        if want == 404 and first != 404:
            ok = False
        prows.append({'url': url, 'want': want, 'want_final': final, 'chain': chain, 'ok': ok})
        if not ok:
            add('live-redirect', url, ' -> '.join(f'{u} [{s}]' for u, s in chain) + f'  (wanted {want}' + (f' to {final})' if final else ')'))
    # crawler user agents
    uas = {'Googlebot': 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)',
           'Bingbot': 'Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)',
           'GPTBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot',
           'ClaudeBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)',
           'PerplexityBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)'}
    urows = []
    for name, ua in uas.items():
        for u in ('/', '/faq', '/llms.txt'):
            st, h, body, _ = L.get(SITE + u, ua=ua)
            urows.append({'bot': name, 'url': u, 'status': st})
            if st != 200:
                add('live-bot-blocked', u, f'{name}: {st}')
    # compression the browsers get (br)
    erows = []
    for u in ('/', '/faq', '/zh/', '/es/', '/llms-full.txt'):
        st, h, body, _ = L.get(SITE + u, enc='br, gzip')
        erows.append({'url': u, 'encoding': h.get('content-encoding'), 'wire_bytes': len(body), 'server': h.get('server'),
                      'security_headers': {k: h.get(k) for k in ('strict-transport-security', 'x-content-type-options',
                                                                  'x-frame-options', 'referrer-policy')}})
    return {'pages': rows, 'probes': prows, 'bots': urows, 'encoding': erows, 'requests': L.n}


# ------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--site', help='an already built site folder (default: build one now with build_site.py)')
    ap.add_argument('--out', required=True, help='folder for audit.json and summary.txt')
    ap.add_argument('--live', action='store_true', help='also check catchlineapp.com over HTTP')
    a = ap.parse_args()
    out = pathlib.Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    site = pathlib.Path(a.site).resolve() if a.site else None
    if site is None:
        site = pathlib.Path(tempfile.mkdtemp(prefix='catchline-audit-')) / 'site'
        subprocess.run([sys.executable, '-I', str(HERE / 'build_site.py'), '--out', str(site)], check=True)
    find, stats, pages, smap = audit_local(site, out)
    live = audit_live(site, pages, find) if a.live else None
    res = {'site': str(site), 'pages': len(pages), 'sitemap_urls': len(smap),
           'findings': {k: {'what': CODES.get(k, k), 'count': len(v), 'items': v} for k, v in sorted(find.items())},
           'stats': stats, 'live': live}
    (out / 'audit.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    lines = [f'{len(pages)} pages, {len(smap)} sitemap URLs' + (f', {live["requests"]} live requests' if live else '')]
    for k, v in sorted(find.items(), key=lambda kv: -len(kv[1])):
        lines.append(f'{len(v):5}  {k:28} {CODES.get(k, k)}')
        for u, d in v[:3]:
            lines.append(f'         {u}  {d[:140]}')
    (out / 'summary.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    sys.exit(1 if find else 0)


if __name__ == '__main__':
    main()
