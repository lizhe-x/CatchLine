"""GEO check of catchlineapp.com: can AI crawlers read every page, and is each page shaped the way AI answers quote.

Usage:
  python3 -I website/tools/geo_check.py --out <folder>                  # the live site
  python3 -I website/tools/geo_check.py --base http://localhost:8766 --out <folder>
      (after `python3 -I website/tools/serve_site.py`, to check a build before publishing)

Read-only: it only sends GET requests (about 1,000 for the whole site; 4 at a time). Writes into --out:
  geo-check.json   every number, per page
  geo-check.md     the summary tables used by docs/website-geo-audit-*.md
Rules it checks: docs/marketing/website-seo.md sections 3 (AI can read it), 5 (written the way AI quotes) and 3's
llms.txt / .md rules. Crawler names and User-Agent strings: each vendor's own page, as CouchShip read them on
2026-11-12. Re-check them before each monthly run; they change.
Taken from CouchShip's geo_check.py (PocketPane repo) on 2026-12-05.
Standard library only.
"""
import argparse, collections, concurrent.futures as cf, hashlib, html.parser, json, pathlib, re, time
import urllib.error, urllib.request

SITE = 'https://catchlineapp.com'
ME = 'Mozilla/5.0 (compatible; catchline-geo-check/1.0)'
CHROME = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) '
          'Chrome/131.0.0.0 Safari/537.36')
# token -> User-Agent string as the vendor documents it (Anthropic publishes no full strings: the token form is used).
UAS = {
    'browser (Chrome)': CHROME,
    'GPTBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.4; +https://openai.com/gptbot',
    'OAI-SearchBot': CHROME + '; compatible; OAI-SearchBot/1.4; +https://openai.com/searchbot',
    'ChatGPT-User': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot',
    'ClaudeBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)',
    'Claude-SearchBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)',
    'Claude-User': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +https://www.anthropic.com)',
    'PerplexityBot': 'Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)',
    'Perplexity-User': 'Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)',
    'Googlebot': ('Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) '
                  'Chrome/131.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'),
    'Google-Agent': ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko; compatible; Google-Agent; '
                     '+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent) Chrome/131.0.0.0 Safari/537.36'),
    'Google-GeminiNotebook': ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 '
                              'Safari/537.36 (compatible; Google-GeminiNotebook; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-gemininotebook)'),
    'Bingbot': ('Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) '
                'Chrome/131.0.0.0 Safari/537.36'),
    'Applebot': ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 '
                 'Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)'),
    'Amazonbot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amazonbot/0.1) Chrome/119.0.6045.214 Safari/537.36',
    'Amzn-SearchBot': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amzn-SearchBot/0.1) Chrome/119.0.6045.214 Safari/537.36',
    'DuckAssistBot': 'DuckAssistBot/1.2; (+http://duckduckgo.com/duckassistbot.html)',
    'CCBot': 'CCBot/2.0 (https://commoncrawl.org/faq/)',
    'meta-externalagent': 'meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)',
    'meta-webindexer': 'meta-webindexer/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)',
    'meta-externalfetcher': 'meta-externalfetcher/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)',
    'MistralAI-User': 'Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; MistralAI-User/1.0; +https://docs.mistral.ai/robots)',
    'curl': 'curl/8.7.1',
    'python-urllib': 'Python-urllib/3.12',
    '(empty)': '',
}
SKIP = {'script', 'style', 'svg', 'template', 'noscript', 'head', 'title'}
CHROME_TAGS = {'nav', 'footer'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoRedirect)


def get(url, ua=ME):
    req = urllib.request.Request(url, headers={'User-Agent': ua} if ua else {})
    if not ua:
        req.add_header('User-Agent', '')
    t0 = time.time()
    try:
        r = OPEN.open(req, timeout=30)
        status, headers, body = r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        status, headers, body = e.code, dict(e.headers), e.read()
    except Exception as e:  # network trouble: record it, keep going
        return {'status': 0, 'error': str(e), 'headers': {}, 'body': b'', 'ms': 0}
    return {'status': status, 'headers': {k.lower(): v for k, v in headers.items()}, 'body': body,
            'ms': int((time.time() - t0) * 1000)}


class Text(html.parser.HTMLParser):
    """Visible text a crawler without JavaScript gets: all of it, and the part outside nav/footer."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.all, self.main, self.heads, self.cur_head = [], [], [], [], None
        self.imgs_no_alt = 0
        self.imgs = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.imgs += 1
            if not dict(attrs).get('alt'):
                self.imgs_no_alt += 1
        if tag in VOID:
            return
        self.stack.append(tag)
        if tag in ('h1', 'h2', 'h3') and not self.skipping():
            self.cur_head = [tag, '']

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                pass
        if self.cur_head and tag == self.cur_head[0]:
            self.heads.append((self.cur_head[0], re.sub(r'\s+', ' ', self.cur_head[1]).strip()))
            self.cur_head = None

    def skipping(self):
        return any(t in SKIP for t in self.stack)

    def handle_data(self, data):
        if self.skipping():
            return
        self.all.append(data)
        if not any(t in CHROME_TAGS for t in self.stack):
            self.main.append(data)
        if self.cur_head:
            self.cur_head[1] += data


def words(s, lang):
    """English: words. Chinese: counted like Word's 字数 (website-seo.md 5.1, 2026-11-12):
    each CJK character and Chinese punctuation mark is 1, each Latin word or number is 1."""
    if lang.startswith('zh'):
        return (len(re.findall(r'[一-鿿]', s)) + len(re.findall(r'[，。、；：？！「」『』（）《》“”‘’—…·]', s))
                + len(re.findall(r'[A-Za-z0-9][A-Za-z0-9_.\-]*', s)))  # ASCII only: \w also matches 汉字
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9_'’.\-]*", s))


def ld_json(t):
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            out.append({'@type': 'BROKEN'})
            continue
        out += d.get('@graph', [d]) if isinstance(d, dict) else d
    return out


def md_sections(md):
    """(heading, body) for every ## section; [0] is the part before the first ##."""
    parts = re.split(r'^(##+ .*)$', md, flags=re.M)
    out = [('', parts[0])]
    for i in range(1, len(parts), 2):
        out.append((parts[i].lstrip('#').strip(), parts[i + 1]))
    return out


def first_para(md):
    body = re.sub(r'^# .*\n', '', md.strip(), count=1)
    for p in re.split(r'\n\s*\n', body):
        p = p.strip()
        if p and not p.startswith(('#', '>', '|', '-', '!', '<')):
            return p
    return ''


def plain(md):
    s = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', md)
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    return re.sub(r'[*_`>#|]', '', s)


def shingles(s, lang):
    s = re.sub(r'\s+', ' ', plain(s)).lower()
    if lang.startswith('zh'):
        s = re.sub(r'\s', '', s)
        return {s[i:i + 8] for i in range(0, max(0, len(s) - 8))}
    w = s.split()
    return {' '.join(w[i:i + 5]) for i in range(0, max(0, len(w) - 5))}


RED = [  # (name, regex, lang) website-seo.md 5.5
    ('medical or legal grade', r'(?i)medical[- ]grade|legal[- ]grade|HIPAA|100 ?% accura|医疗级|法律级|百分之百准确', None),
    ('made-up social proof', r'\b(thousands|hundreds|millions) of (people|users)\b|数千名|成千上万', None),
    ('ratings or reviews', r'★|\b[1-5](\.\d)?[- ]stars?\b|五星好评|好评如潮', None),
]


def same_iphone_claims(text, lang):
    """Sentences about captioning calls on the same iPhone that don't say it can't be done (website-seo.md 5.5)."""
    hits = []
    for s in re.split(r'(?<=[.!?。！？])\s*|\n', text):
        if not s.rstrip().endswith(("?", "？")) and re.search(r"(?i)same (iPhone|phone|device)|同一台 ?(iPhone|手机|设备)", s) and not re.search(
                r"(?i)\b(no|not|doesn't|don't|can't|cannot|isn't)\b|不|无法|没有", s):
            hits.append(s.strip()[:160])
    return hits


def analyse_html(url, r, lang):
    t = r['body'].decode('utf-8', 'replace')
    p = Text()
    p.feed(t)
    main = re.sub(r'\s+', ' ', ''.join(p.main)).strip()
    alltext = re.sub(r'\s+', ' ', ''.join(p.all)).strip()
    size = len(r['body'])
    scripts = sum(len(m.group(0).encode()) for m in re.finditer(r'<script(?![^>]*ld\+json).*?</script>', t, re.S))
    styles = sum(len(m.group(0).encode()) for m in re.finditer(r'<style.*?</style>', t, re.S))
    svgs = sum(len(m.group(0).encode()) for m in re.finditer(r'<svg.*?</svg>', t, re.S))
    datauri = sum(len(m.group(0)) for m in re.finditer(r'data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+', t))
    h1 = t.find('<h1')
    graph = ld_json(t)
    types = sorted({g.get('@type', '?') if isinstance(g.get('@type'), str) else '+'.join(g['@type']) for g in graph})
    org = next((g for g in graph if g.get('@type') == 'Organization'), None)
    app = next((g for g in graph if g.get('@type') == 'SoftwareApplication'), None)
    md_alt = re.search(r'<link rel="alternate" type="text/markdown" href="([^"]+)"', t)
    return {
        'bytes': size, 'script_bytes': scripts, 'style_bytes': styles, 'svg_bytes': svgs, 'datauri_bytes': datauri,
        'h1_offset': h1, 'text_chars': len(alltext), 'main_words': words(main, lang),
        'text_ratio': round(len(alltext.encode()) / size, 3) if size else 0,
        'has_main_tag': '<main' in t, 'headings': p.heads, 'imgs': p.imgs, 'imgs_no_alt': p.imgs_no_alt,
        'ld_types': types, 'org_sameAs': (org or {}).get('sameAs'), 'org_logo': (org or {}).get('logo'),
        'app': {k: app.get(k) for k in ('name', 'operatingSystem', 'applicationCategory', 'offers', 'aggregateRating')}
        if app else None,
        'md_alternate': md_alt.group(1) if md_alt else None,
        'canonical': (re.search(r'<link rel="canonical" href="([^"]+)"', t) or [None, None])[1],
        'disclaimer': bool(re.search(r'not made by Apple|independent app|不是 Apple 出品|独立 App', alltext)),
        'sources_section': len(re.findall(r'<li', (re.search(r'<section class="sources">(.*?)</section>', t, re.S) or [0, ''])[1])),
        'sources_dated': bool(re.search(r'<section class="sources">.*?(checked|核对)[^<]{0,30}20\d\d', t, re.S)),
        'updated_visible': bool(re.search(r'(?i)last updated|updated:|最后更新|更新于', alltext)),
        'red': {n: len(re.findall(rx, alltext)) for n, rx, _ in RED if re.search(rx, alltext)},
        'dead_links': len(re.findall(r'<a [^>]*href="#"', t)),
        'placeholders': sorted(set(re.findall(r'(?i)coming at launch|before launch|上线时公布|上线前在这里公布|还没定|not decided yet', alltext))),
        'same_iphone': same_iphone_claims(alltext, lang),
        'name_variants': sorted(set(re.findall(r'(?i)\bcatch ?line\b(?!\.deskfox|app\.com)', alltext)) - {'CatchLine'}),
        'main_sample': main[:400],
    }


def analyse_md(md, lang, definition):
    fp = first_para(md)
    secs = md_sections(md)
    heads = [h for h, _ in secs[1:]]
    sec_words = [(h, words(plain(b), lang)) for h, b in secs[1:]]
    lo, hi = (160, 500) if lang.startswith('zh') else (80, 250)
    links = re.findall(r'\]\((https?://[^)\s]+)\)', md)
    official = [u for u in links if re.search(r'apple\.com|support\.google\.com|soniox\.com', u)]
    return {
        'first_para_words': words(fp, lang), 'first_para': fp[:300],
        'first_para_pronoun': bool(re.match(r"(It|It's|This|They|These|The app|The tool|That)\b|它|这个|该工具|这款", fp)),
        'first_para_fullname': 'CatchLine' in fp,
        'definition': definition in md, 'who_for': bool(re.search(r'Who this is for|Who it.s for|适合谁|适合', md)),
        'h2': len(heads), 'h2_questions': sum(1 for h in heads if h.rstrip().endswith(('?', '？'))),
        'sections_in_range': sum(1 for _, w in sec_words if lo <= w <= hi), 'sections_short': sum(1 for _, w in sec_words if w < lo / 2),
        'sections_long': sum(1 for _, w in sec_words if w > hi * 1.4),
        'tables': len(re.findall(r'^\|.*\|\s*$\n^\|[ :|-]+\|\s*$', md, re.M)),
        'steps': len(re.findall(r'^\d+\. ', md, re.M)),
        'official_links': len(official),
        'checked_date': bool(re.search(r'(?i)(checked|verified|as of|核对)[^\n]{0,40}20\d\d-\d\d-\d\d', md)),
        'competitor_links': len([u for u in links if not re.search(r'catchlineapp\.com|catchline\.deskfox\.cn|apple\.com', u)]),
        'links_download': bool(re.search(r'\]\((https://catchlineapp\.com)?(/zh)?/download', md)),
        'links_feature': bool(re.search(r'\]\((https://catchlineapp\.com)?(/zh)?/features', md)),
        'links_guide': bool(re.search(r'\]\((https://catchlineapp\.com)?(/zh)?/(guides|use-cases|learn|compare)/', md)),
        'disclaimer_md': bool(re.search(r'not made by Apple|independent app|不是 Apple 出品|独立 App', md)),
        'md_words': words(plain(md), lang),
    }


def parse_llms(txt):
    lines = txt.splitlines()
    res = {'h1': lines[0] if lines else '', 'blockquote': next((l for l in lines[1:6] if l.startswith('> ')), None),
           'h2': [l[3:] for l in lines if l.startswith('## ')], 'links': [], 'bad_lines': []}
    for l in lines:
        if l.startswith('- ['):
            m = re.match(r'^- \[(.+?)\]\((\S+?)\)(: .+)?$', l)
            if m:
                res['links'].append(m.group(2))
            else:
                res['bad_lines'].append(l[:120])
    return res


def run(base, out):
    out.mkdir(parents=True, exist_ok=True)
    loc = lambda u: u.replace(SITE, base, 1)
    pool = cf.ThreadPoolExecutor(max_workers=4)
    report = {'base': base, 'date': time.strftime('%Y-%m-%d %H:%M'), 'pages': {}, 'ua': {}, 'llms': {}, 'files': {}}

    # 1. the files AI reads first
    for f in ('robots.txt', 'sitemap.xml', 'sitemap-en.xml', 'sitemap-zh.xml', 'llms.txt', 'zh/llms.txt', 'llms-full.txt'):
        r = get(f'{base}/{f}')
        report['files'][f] = {'status': r['status'], 'type': r['headers'].get('content-type'), 'bytes': len(r['body'])}
        report['files'][f]['_body'] = r['body'].decode('utf-8', 'replace')
    urls = []
    for f in ('sitemap-en.xml', 'sitemap-zh.xml'):
        urls += [(u, 'zh-Hans' if '/zh/' in u or u.endswith('/zh') else 'en')
                 for u in re.findall(r'<loc>([^<]+)</loc>', report['files'][f]['_body'])]
    defs = {'en': re.search(r'^> (.+)$', report['files']['llms.txt']['_body'], re.M).group(1),
            'zh-Hans': re.search(r'^> (.+)$', report['files']['zh/llms.txt']['_body'], re.M).group(1)}
    defs = {k: v.replace('**', '') for k, v in defs.items()}

    # 2. every page and its .md
    def page(item):
        u, lang = item
        r = get(loc(u))
        row = {'lang': lang, 'status': r['status'], 'type': r['headers'].get('content-type'), 'ms': r['ms']}
        if r['status'] == 200:
            row.update(analyse_html(u, r, lang))
        mdu = row.get('md_alternate') or (u + 'index.md' if u.endswith('/') else u + '.md')
        m = get(loc(mdu))
        row['md'] = {'url': mdu, 'status': m['status'], 'type': m['headers'].get('content-type'),
                     'link_header': m['headers'].get('link'), 'declared': bool(row.get('md_alternate'))}
        if m['status'] == 200 and 'markdown' in (m['headers'].get('content-type') or ''):
            md = m['body'].decode('utf-8', 'replace')
            row['md'].update(analyse_md(md, lang, defs[lang].replace('**', '')))
            row['_md'] = md
            hh = {h for t, h in row.get('headings', []) if t == 'h2'}
            mh = {h for h, _ in md_sections(md)[1:]}
            row['md']['h2_only_in_html'] = sorted(hh - mh)[:8]
            row['md']['h2_only_in_md'] = sorted(mh - hh)[:8]
            row['md']['words_md_vs_html'] = round(row['md']['md_words'] / row['main_words'], 2) if row.get('main_words') else None
        return u, row

    for u, row in pool.map(page, urls):
        report['pages'][u] = row

    # 3. the same pages as each crawler: same status and same bytes as a browser?
    sample = ['/', '/faq', '/download', '/zh/', '/features', '/features.md', '/llms.txt',
              '/llms-full.txt', '/robots.txt', '/sitemap.xml', '/zh/features']
    secs = sorted({re.sub(r'^(/zh)?/([^/]+)/.*$', r'/\2/', u.replace(SITE, '')) for u, _ in urls if u.count('/') > 3})
    sample += [next(u.replace(SITE, '') for u, _ in urls if u.replace(SITE, '').startswith(s) and u.count('/') > 4) for s in secs
               if any(u.replace(SITE, '').startswith(s) and u.count('/') > 4 for u, _ in urls)]
    base_hash = {}
    for p in sample:
        r = get(base + p, CHROME)
        base_hash[p] = (r['status'], hashlib.sha256(r['body']).hexdigest())

    def ua_row(name):
        rows = {}
        for p in sample:
            r = get(base + p, UAS[name])
            rows[p] = {'status': r['status'], 'same_as_browser': (r['status'], hashlib.sha256(r['body']).hexdigest()) == base_hash[p],
                       'ms': r['ms']}
        return name, rows

    for name, rows in pool.map(ua_row, UAS):
        report['ua'][name] = rows

    # 4. llms.txt: format, coverage, links
    for f in ('llms.txt', 'zh/llms.txt'):
        L = parse_llms(report['files'][f]['_body'])
        st = dict(pool.map(lambda u: (u, get(loc(u))['status']), L['links']))
        lang = 'zh-Hans' if f.startswith('zh') else 'en'
        page_urls = {u for u, l in urls if l == lang}
        to_html = lambda u: re.sub(r'\.md$', '', re.sub(r'index\.md$', '', u))
        listed = {to_html(u) for u in L['links']}
        L.update({'links_total': len(L['links']), 'links_not_200': {u: s for u, s in st.items() if s != 200},
                  'links_to_html_not_md': [u for u in L['links'] if not u.endswith('.md')],
                  'pages_missing': sorted(page_urls - listed), 'extra': sorted(listed - page_urls)})
        report['llms'][f] = L
    full = report['files']['llms-full.txt']['_body']
    en_md = [r for r in report['pages'].values() if r['lang'] == 'en' and '_md' in r]
    report['llms']['llms-full.txt'] = {
        'bytes': len(full.encode()), 'docs_in_full': sum(1 for r in en_md if r['_md'].strip().splitlines()[0] in full),
        'en_md_pages': len(en_md), 'core_pages_in_full': [u for u in ('Privacy', 'FAQ', 'Download') if re.search(rf'^# .*{u}', full, re.M)]}

    # 5. near-duplicates and repeated paragraphs (website-seo.md 5.5 #7, 5.6)
    dup = {}
    for lang in ('en', 'zh-Hans'):
        mds = {u: r['_md'] for u, r in report['pages'].items() if r['lang'] == lang and '_md' in r}
        sh = {u: shingles(m.replace(defs[lang], ''), lang) for u, m in mds.items()}
        pairs = []
        keys = sorted(sh)
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                if sh[a] and sh[b]:
                    j = len(sh[a] & sh[b]) / len(sh[a] | sh[b])
                    if j >= 0.25:
                        pairs.append((round(j, 2), a, b))
        paras = collections.Counter()
        for m in mds.values():
            for p in {p.strip() for p in re.split(r'\n\s*\n', m) if len(p.strip()) > 80 and defs[lang] not in p}:
                paras[p] += 1
        dup[lang] = {'pairs': sorted(pairs, reverse=True)[:30], 'repeated_paras': [(n, p[:160]) for p, n in paras.most_common(12) if n >= 4]}
    report['dup'] = dup

    for f in report['files'].values():
        f.pop('_body', None)
    for r in report['pages'].values():
        r.pop('_md', None)
    (out / 'geo-check.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    (out / 'geo-check.md').write_text(summary(report), encoding='utf-8')
    print(f'wrote {out}/geo-check.json and geo-check.md ({len(report["pages"])} pages)')


def summary(R):
    P = R['pages']
    L = [f'# geo_check {R["base"]} {R["date"]}\n']
    L.append('## Files\n\n| file | status | type | bytes |\n|---|---|---|---|')
    L += [f'| {f} | {v["status"]} | {v["type"]} | {v["bytes"]} |' for f, v in R['files'].items()]
    L.append('\n## Crawlers (sample of pages: status, and whether the body is identical to a browser\'s)\n')
    L.append('| crawler | all 200 | all identical | slowest ms | not 200 |\n|---|---|---|---|---|')
    for n, rows in R['ua'].items():
        bad = {p: v['status'] for p, v in rows.items() if v['status'] != 200}
        L.append(f'| {n} | {"yes" if not bad else "no"} | {"yes" if all(v["same_as_browser"] for v in rows.values()) else "NO"} '
                 f'| {max(v["ms"] for v in rows.values())} | {bad or ""} |')
    L.append('\n## Pages\n')
    for lang in ('en', 'zh-Hans'):
        rows = {u: r for u, r in P.items() if r['lang'] == lang}
        n = len(rows)
        md_ok = [r for r in rows.values() if r['md']['status'] == 200 and 'first_para_words' in r['md']]
        c = lambda f: sum(1 for r in rows.values() if f(r))
        cm = lambda f: sum(1 for r in md_ok if f(r['md']))
        lo, hi = (80, 150) if lang.startswith('zh') else (40, 80)
        L.append(f'### {lang}: {n} pages, {len(md_ok)} with a .md\n')
        L += [f'- not 200: {c(lambda r: r["status"] != 200)}',
              f'- no .md (404 or not markdown): {n - len(md_ok)} -> ' + ', '.join(u.replace(SITE, '') for u, r in rows.items() if r['md']['status'] != 200 or 'first_para_words' not in r['md']),
              f'- .md without Link: rel=canonical header: {cm(lambda m: not m.get("link_header"))} of {len(md_ok)}',
              f'- no JSON-LD at all: {c(lambda r: not r.get("ld_types"))} -> ' + ', '.join(u.replace(SITE, '') for u, r in rows.items() if not r.get('ld_types')),
              f'- Organization without sameAs: {c(lambda r: "Organization" in r.get("ld_types", []) and not r.get("org_sameAs"))}',
              f'- SoftwareApplication on: ' + (', '.join(u.replace(SITE, '') for u, r in rows.items() if r.get('app')) or 'none'),
              f'- footer/independence line missing in HTML: {c(lambda r: r["status"] == 200 and not r.get("disclaimer"))}',
              f'- independence line missing in .md: {cm(lambda m: not m["disclaimer_md"])} of {len(md_ok)}',
              f'- content pages with no Sources list: {c(lambda r: r.get("md_alternate") and not r.get("sources_section"))} of {c(lambda r: r.get("md_alternate"))}',
              f'- .md files that leave out the Sources list shown on the page: {c(lambda r: r.get("sources_section") and any(h in ("Sources", "来源") for h in r["md"].get("h2_only_in_html", [])))}',
              f'- "last updated" not visible: {c(lambda r: r["status"] == 200 and not r.get("updated_visible"))}',
              f'- h1 after byte 20,000 of HTML: ' + ', '.join(f'{u.replace(SITE, "")} ({r["h1_offset"]})' for u, r in rows.items() if r.get('h1_offset', 0) > 20000),
              f'- HTML over 100 kB: ' + ', '.join(f'{u.replace(SITE, "")} ({r["bytes"] // 1000} kB, script {r["script_bytes"] // 1000}, style {r["style_bytes"] // 1000})' for u, r in rows.items() if r.get('bytes', 0) > 100_000),
              f'- images without alt: {sum(r.get("imgs_no_alt", 0) for r in rows.values())}',
              f'- links that go nowhere (href="#"): ' + (', '.join(f'{u.replace(SITE, "")} ({r["dead_links"]})' for u, r in rows.items() if r.get('dead_links')) or 'none'),
              f'- "coming at launch" style placeholders: ' + ('; '.join(f'{u.replace(SITE, "")} {r["placeholders"]}' for u, r in rows.items() if r.get('placeholders')) or 'none'),
              f'- red-line wording: ' + ('; '.join(f'{u.replace(SITE, "")} {r["red"]}' for u, r in rows.items() if r.get('red')) or 'none'),
              f'- same-iPhone call captions without a "no": ' + ('; '.join(f'{u.replace(SITE, "")}: {r["same_iphone"][:2]}' for u, r in rows.items() if r.get('same_iphone')) or 'none'),
              f'- name variants other than CatchLine: ' + (', '.join(sorted({v for r in rows.values() for v in r.get('name_variants', [])})) or 'none'),
              '', '**Written the way AI quotes (pages with a .md)**', '',
              f'- first paragraph in {lo}–{hi} {"chars" if lang.startswith("zh") else "words"}: {cm(lambda m: lo <= m["first_para_words"] <= hi)}; shorter: {cm(lambda m: m["first_para_words"] < lo)}; longer: {cm(lambda m: m["first_para_words"] > hi)}',
              f'- first paragraph starts with a pronoun: {cm(lambda m: m["first_para_pronoun"])}; without "CatchLine": {cm(lambda m: not m["first_para_fullname"])}',
              f'- one-line definition missing: {cm(lambda m: not m["definition"])}',
              f'- "who it\'s for" missing: {cm(lambda m: not m["who_for"])}',
              f'- under half the H2s are questions: {cm(lambda m: m["h2"] and m["h2_questions"] * 2 < m["h2"])}',
              f'- sections far too short / too long: {sum(m["md"]["sections_short"] for m in md_ok)} / {sum(m["md"]["sections_long"] for m in md_ok)} (of {sum(m["md"]["h2"] for m in md_ok)})',
              f'- no table and no numbered steps: {cm(lambda m: not m["tables"] and not m["steps"])}',
              f'- no link to an official source (Apple, Google, Soniox docs): {cm(lambda m: not m["official_links"])}; official link but no check date: {cm(lambda m: m["official_links"] and not m["checked_date"])}',
              f'- missing link to download / a feature / a guide: {cm(lambda m: not m["links_download"])} / {cm(lambda m: not m["links_feature"])} / {cm(lambda m: not m["links_guide"])}',
              f'- .md word count under 70% or over 130% of the HTML text: ' + ', '.join(f'{u.replace(SITE, "")} ({r["md"]["words_md_vs_html"]})' for u, r in rows.items() if r['md'].get('words_md_vs_html') and not 0.7 <= r['md']['words_md_vs_html'] <= 1.3),
              f'- H2s in HTML but not in .md (besides Sources): ' + (', '.join(u.replace(SITE, '') + str(r['md']['h2_only_in_html']) for u, r in rows.items() if set(r['md'].get('h2_only_in_html', [])) - {'Sources', '来源'}) or 'none'),
              '']
    L.append('## llms.txt\n')
    for f, v in R['llms'].items():
        L.append(f'- **{f}**: ' + json.dumps({k: (x if not isinstance(x, list) or len(x) < 12 else x[:12] + [f'... {len(x)} in all'])
                                              for k, x in v.items() if k != 'links'}, ensure_ascii=False))
    L.append('\n## Near-duplicates (Jaccard of shingles, definition removed)\n')
    for lang, d in R['dup'].items():
        L.append(f'### {lang}\n')
        L += [f'- {j} {a.replace(SITE, "")} ~ {b.replace(SITE, "")}' for j, a, b in d['pairs'][:15]] or ['- none >= 0.25']
        L.append('\nParagraphs repeated on 4+ pages:\n')
        L += [f'- x{n}: {p}' for n, p in d['repeated_paras']] or ['- none']
        L.append('')
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=SITE)
    ap.add_argument('--out', required=True, type=pathlib.Path)
    a = ap.parse_args()
    run(a.base.rstrip('/'), a.out)
