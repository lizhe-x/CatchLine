#!/usr/bin/env python3
"""Check new CatchLine articles, English or Chinese, against the machine-checkable writing rules
(docs/marketing/plan.md "先记住的规矩"; docs/marketing/website-seo.md section 5; Chinese: section 5.8).

Usage:
  python3 -I .claude/skills/website-article/scripts/lint_article.py website/content/en/learn/some-page.md [...]
  python3 -I .claude/skills/website-article/scripts/lint_article.py website/content/backlog/en/learn/some-page.md
  python3 -I .claude/skills/website-article/scripts/lint_article.py website/content/backlog/zh/learn/some-page.md

Layout (shared with website/tools/build_site.py, which reads the same folders):
  website/content/en/<section>/<slug>.md          live (or scheduled with publish_on) English pages
  website/content/backlog/en/<section>/<slug>.md  unpublished stock; the site generator never reads it
  website/content/zh/..., backlog/zh/...          the same for Chinese pages (rules: lint_zh below); published at
                                                  /zh/<section>/<slug>, and called /zh/... in the ledger and site map
  website/content/backlog/ledger.md               one row per stock article
  docs/marketing/questions.md                     question bank (question_ids must be in it)
  docs/marketing/website-sitemap.md               site map table (live pages need a row in it)

For stock pages the script checks the ledger row instead of the site map, wants status: backlog, and only lets them
link to pages that are live today, so any one of them can be published on its own later. Duplicate questions and
addresses are checked across live pages and the stock of the same language.

It checks what a script can check. Whether the answer is true, the sources are real, the comparison is fair and it
reads like a native speaker wrote it is still yours to check by hand. Exit code 1 if anything is wrong.
"""
import re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'website' / 'tools'))
import audit_site as A  # noqa: E402  (the site check: Chinese lengths, red lines and banned words)
import build_site as B  # noqa: E402  (the site generator: main pages, sections, the one-line definition)

CONTENT = REPO / 'website' / 'content'
EN = CONTENT / 'en'
BACKLOG = CONTENT / 'backlog'
BACKLOG_EN = BACKLOG / 'en'
SITEMAP = REPO / 'docs' / 'marketing' / 'website-sitemap.md'
QUESTIONS = REPO / 'docs' / 'marketing' / 'questions.md'
TEMPLATE = CONTENT / '_template.md'
TEMPLATE_ZH = CONTENT / '_template.zh.md'
CHINESE_QUESTIONS = REPO / 'docs' / 'marketing' / 'china-channels.md'  # section 5.2: Z-001 is row 1 of that table
SKILL = Path(__file__).resolve().parents[1] / 'SKILL.md'
SEO = REPO / 'docs' / 'marketing' / 'website-seo.md'
# Pages build_site.py makes itself, read from it so the two never drift: the main pages (CORE: /, /features,
# /pricing, /download, /faq, /about) and /sitemap. A section home page (SECTION_KEYS: /use-cases/, /guides/,
# /guides/troubleshooting/, /compare/, /learn/, /glossary/) exists once its section has a live article or an
# index.md. Every other link target is a file under EN.
GENERATED = {B.core_path(p) for p in B.CORE} | {'/sitemap'}
HUBS = {'/' + s + '/': s for s in B.SECTION_KEYS if s}
LANG_OF = {folder: code for code, _, _, folder in B.LANGS}  # 'zh' -> 'zh-Hans'
# Write as launched (plan.md rule 3): no "not yet" / "coming soon" wording on the page.
PLANNED = r"(?<!n't )(?<!not )\bplanned\b"  # "That isn't planned" is an honest no, so it passes
NOT_LAUNCHED = [
    r'\bnot yet\b', r'\bnot (been )?tested\b', r'\buntested\b', r'\bcoming soon\b', r'\bpre-?release\b',
    r'\bat launch\b', r'\bnot (yet )?(public|released|built|drawn)\b', PLANNED, r'\bin the works\b',
    r'\bon (the|our) roadmap\b', r'\bin a (future|later|coming) (version|release|update)\b',
]
# Front matter fields that appear on the page (verify, why, sources stay internal).
PUBLIC_FIELDS = ['title', 'description', 'answer', 'who_for', 'not_for']
# The one-line definition is set in code in one place only: DEFINITION['en'] in website/tools/build_site.py.
# The template, SKILL.md and website-seo.md carry the same sentence word for word; definition_drift() reports
# any of them that differs. To change it: grep -rl for the old sentence and replace it in every file listed.
DEFINITION = f"**{B.DEFINITION['en']}**"
# Taglines (owner, 2026-12-05): "Catch every line." in every title; "Catch every word" only inside sentences.
OLD_TAGLINE = re.compile(r'catch every word', re.I)
REQUIRED = ['id', 'type', 'lang', 'path', 'title', 'description', 'primary_question', 'question_ids', 'answer',
            'who_for', 'not_for', 'schema', 'sources', 'related', 'updated', 'status']
# Plain patterns: wrong wherever they appear on the page.
BANNED = [
    (r'\bSoniox\b', 'do not name the speech provider, and never suggest CatchLine is made by it (plan.md rule 5)'),
    (r'\b(made|built|offered|provided) by Apple\b|\bApple[- ](approved|endorsed|certified|partner)\b'
     r'|\bofficial (Apple|iOS) (app|captions?|feature)\b', 'CatchLine is not made or endorsed by Apple (plan.md rule 5)'),
    (r'\b(medical|clinical|legal|court|HIPAA)[- ](grade|compliant|certified)\b',
     'no medical or legal grade claims (plan.md rule 5)'),
    (r'\b(100|99(\.\d+)?) ?% accura|\bperfect(ly)? accura|\bflawless\b|\bnever (miss|misses|missed) a word\b',
     'no accuracy promises (plan.md rule 5)'),
    (r'\bsuffer(s|ing|ed)? from (hearing loss|deafness)\b', 'write "has hearing loss", not "suffers from" (plan.md rule 5)'),
    (r'\bhearing[- ]impaired\b', 'say "deaf or hard of hearing" or "with hearing loss" (plan.md rule 5)'),
    (r'\b(thousands|millions|hundreds) of (people|users|customers)\b', 'no made-up numbers (plan.md rule 2)'),
    (r'\b(trusted|loved|used) by (thousands|millions|people worldwide)\b', 'no made-up numbers (plan.md rule 2)'),
    (r"\b(In today's|Have you ever|Imagine)\b", 'no warm-up openings'),
    (r'【', 'placeholder left in the page'),
    (r'\]\(https?://(www\.)?catchlineapp\.com', 'link to pages on the site with a relative address like /learn/xxx'),
]
NEGATION = re.compile(r"\b(can't|cannot|can not|doesn't|does not|don't|do not|won't|isn't|is not|no|not|never|"
                      r"without|instead|unless)\b|n't\b", re.I)
# A sentence that points the reader to Apple's own feature, or is a question (a heading or FAQ), is not a claim.
NOT_A_CLAIM = re.compile(r'\?\s*$|\b(Live Captions|Live Translation|built-in|Settings > Accessibility|IP CTS)\b', re.I)
# Claims allowed only in a sentence that says the opposite (plan.md rule 5): iOS does not let an app hear a call on
# the same iPhone; CatchLine is not an interpreter, not a hearing aid, not for emergencies.
CLAIMS = [
    (r'\b(same|this|your own) (iPhone|phone)\b.*\bcalls?\b|\bcalls?\b.*\b(same|this|your own) (iPhone|phone)\b',
     'captions for a call on the same iPhone: iOS does not allow it, say so (plan.md rule 5)'),
    (r'\b(captions?|transcribes?|translates?|hears?|records?) (any|all|every|your) '
     r'(phone |cellular |FaceTime |WhatsApp )?calls?\b',
     'only calls on speaker on another device; do not promise "your calls" (plan.md rule 5)'),
    (r'\b(replaces?|replacement for|substitute for) (an? |your )?(professional |medical |sign language |certified )?'
     r'(interpreters?|captioners?|CART|hearing aids?)\b', 'CatchLine does not replace interpreters, CART or hearing aids'),
    (r'\b(for|in|during) (an? )?emergenc(y|ies)\b', 'do not suggest relying on CatchLine in an emergency'),
]


def front(text):
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', text, re.S)
    return (m.group(1), m.group(2)) if m else ('', text)


def uncomment(v):
    """Drop a trailing '   # note' the way build_site.py does (the template has them), also after a quoted value."""
    v = v.strip()
    if v.startswith('"'):
        q = re.match(r'"(?:[^"\\]|\\.)*"', v)
        return q.group(0) if q else v
    return re.sub(r'\s+#.*$', '', v)


def field(head, name):
    m = re.search(rf'^{name}:\s*(.*)$', head, re.M)
    if not m:
        return None
    v = uncomment(m.group(1))
    if v in ('>-', '>', '|'):
        block = re.search(rf'^{name}:\s*[>|]-?[^\n]*\n((?:  .*\n?)+)', head, re.M)
        return ' '.join(l.strip() for l in block.group(1).splitlines()) if block else ''
    return v.strip('"')


def is_chinese(f):
    """True for a file under content/zh or content/backlog/zh."""
    return any((r / 'zh').resolve() in f.resolve().parents for r in (CONTENT, BACKLOG))


def norm_q(q):
    return re.sub(r'[^a-z0-9 一-鿿]', '', (q or '').lower()).strip()


def others(me, live=EN):
    """primary_question -> file and path -> file, for every live page and every page in the stock except me, in one
    language (live = its folder): the same question in Chinese and in English is two pages."""
    by_q, by_path = {}, {}
    for root in (live, BACKLOG / live.name):
        for f in root.rglob('*.md') if root.exists() else []:
            if f.resolve() == me.resolve() or f.name.startswith('_'):
                continue
            head, _ = front(f.read_text(encoding='utf-8'))
            if norm_q(field(head, 'primary_question')):
                by_q[norm_q(field(head, 'primary_question'))] = f.relative_to(REPO)
            if field(head, 'path'):
                by_path[field(head, 'path').rstrip('/')] = f.relative_to(REPO)
    return by_q, by_path


def hub_members(hub, live=EN):
    """Live (or scheduled) articles whose section home page is hub, by build_site.section_of."""
    sec = HUBS[hub]
    root = live / sec
    if not root.is_dir():
        return []
    out = []
    for f in root.rglob('*.md'):
        if f.name.startswith(('_', '.')) or f.name == 'index.md':
            continue
        rel = '/' + f.relative_to(live).with_suffix('').as_posix()
        if B.section_of(rel) == sec:
            out.append(f)
    return out


def link_exists(path, live=EN):
    path = path.split('#')[0]
    if path in GENERATED or path.strip('/') in B.pillars(LANG_OF[live.name]):
        return True
    p = path.strip('/')
    if (live / f'{p}.md').exists() or (live / p / 'index.md').exists():
        return True
    return path in HUBS and bool(hub_members(path, live))


def publish_on(f):
    h, _ = front(f.read_text(encoding='utf-8'))
    return str(field(h or '', 'publish_on') or '')


def goes_live(path, live=EN, as_of=None):
    """publish_on of the page a link points to ('' = already live). Scheduled pages are in en/ early. A section
    home page made by build_site.py goes live with the first article of its section. A publish_on on or before
    as_of (default build_site.AS_OF: today, US Eastern, the day the build goes by) is already live, so ''."""
    as_of = as_of or B.AS_OF
    path = path.split('#')[0]
    p = path.strip('/')
    day = ''
    for f in (live / f'{p}.md', live / p / 'index.md'):
        if f.exists():
            day = publish_on(f)
            break
    else:
        if path in HUBS:
            days = [publish_on(f) for f in hub_members(path, live)]
            day = '' if not days or '' in days else min(days)
    return '' if day <= as_of else day


def definition_drift(lang='en', files=(TEMPLATE, SKILL, SEO)):
    """Files that must carry the one-line definition word for word but don't."""
    return [str(f.relative_to(REPO)) for f in files
            if f.exists() and B.DEFINITION[lang] not in f.read_text(encoding='utf-8')]


def not_launched(head, body):
    """Lines a reader would see that still say 'not yet' (prelaunch brief 3.1, 2026-11-16)."""
    lines = [field(head, k) or '' for k in PUBLIC_FIELDS] + body.splitlines()
    hits = []
    for line in lines:
        for pat in NOT_LAUNCHED:
            m = re.search(pat, line, re.I)
            if m:
                hits.append(m.group(0))
    return hits


def check_links(head, body, in_stock, live=EN):
    """Every page this one links to exists (in the same language) and is live by the time this one is."""
    errs = []
    related = field(head, 'related') or ''
    mine = '' if in_stock else str(field(head, 'publish_on') or '')
    for link in re.findall(r'/[a-z0-9/#-]*', related):
        if not link_exists(link, live):
            errs.append(f'related links to {link}, which does not exist')
    for link in sorted(set(re.findall(r'\]\((/[a-z0-9/#-]*)\)', body))):
        if not link_exists(link, live):
            errs.append(f'the page links to {link}, which does not exist')
    for link in sorted(set(re.findall(r'/[a-z0-9/#-]*', related) + re.findall(r'\]\((/[a-z0-9/#-]*)\)', body))):
        theirs = goes_live(link, live)
        if theirs and (in_stock or not mine or theirs > mine):
            errs.append(f'links to {link}, which only goes live on {theirs}' + (f' (this page: {mine})' if mine else ''))
    return errs


def check_registry(f, head, in_stock, live=EN, prefix=''):
    """One question, one page; and the page's row in the ledger (stock) or the site map (live)."""
    errs = []
    path = field(head, 'path') or ''
    address = prefix + path
    by_q, by_path = others(f, live)
    dup = by_q.get(norm_q(field(head, 'primary_question')))
    if dup:
        errs.append(f'primary_question already answered by {dup} (one question, one page: plan.md rule 1)')
    if path and path.rstrip('/') in by_path:
        errs.append(f'path {path} is already used by {by_path[path.rstrip("/")]}')
    if in_stock:
        if field(head, 'status') != 'backlog':
            errs.append('status must be backlog for a page in the stock (set approved when it is published)')
        ledger = (BACKLOG / 'ledger.md').read_text(encoding='utf-8') if (BACKLOG / 'ledger.md').exists() else ''
        if path and f'| `{address}` |' not in ledger:
            errs.append(f'no row for {address} in website/content/backlog/ledger.md')
    elif path and not SITEMAP.exists():
        errs.append(f'{SITEMAP.relative_to(REPO)} does not exist yet; a live page needs a row in it')
    elif path and f'| `{address}` |' not in SITEMAP.read_text(encoding='utf-8'):
        errs.append(f'no row for {address} in docs/marketing/website-sitemap.md')
    return errs


def lint(f):
    if is_chinese(f):
        return lint_zh(f)
    errs = []
    in_stock = BACKLOG_EN.resolve() in f.resolve().parents
    base = BACKLOG_EN if in_stock else EN
    text = f.read_text(encoding='utf-8')
    head, body = front(text)
    if not head:
        return ['no front matter']
    for k in REQUIRED:
        if field(head, k) in (None, ''):
            errs.append(f'front matter: {k} is missing or empty')
    if field(head, 'lang') != 'en':
        errs.append('lang must be en (Chinese articles go in content/zh or content/backlog/zh)')
    title, desc, answer = field(head, 'title') or '', field(head, 'description') or '', field(head, 'answer') or ''
    if len(title) > 60:
        errs.append(f'title is {len(title)} characters (max 60)')
    if len(desc) > 150:
        errs.append(f'description is {len(desc)} characters (max 150)')
    n = len(answer.split())
    if not 40 <= n <= 80:
        errs.append(f'answer is {n} words (40 to 80)')
    if re.match(r'^(It|This|They)\b', answer):
        errs.append('answer starts with a pronoun; name CatchLine or the thing asked about')
    path = field(head, 'path') or ''
    expect = base / (path.strip('/') + ('/index' if path.endswith('/') else '') + '.md')
    if expect.resolve() != f.resolve():
        errs.append(f'path {path} does not match the file location')
    related = field(head, 'related') or ''
    for need, what in (('/download', 'the download page'), ('/features', 'the features page or a feature page')):
        if need not in related:
            errs.append(f'related has no link to {what}')
    errs += check_links(head, body, in_stock)
    qbank = QUESTIONS.read_text(encoding='utf-8') if QUESTIONS.exists() else ''
    qids = re.findall(r'\b[EZ]-\d+\b', field(head, 'question_ids') or '')
    if not qids:
        errs.append('question_ids: none given (numbers from docs/marketing/questions.md)')
    for qid in qids:
        if f'| {qid} |' not in qbank:
            errs.append(f'question_ids: {qid} is not in docs/marketing/questions.md')
    hits = not_launched(head, body)
    if hits:
        shown = ', '.join(f'"{h}"' for h in sorted(set(h.lower() for h in hits)))
        errs.append(f'write as launched: {shown} on the page. Untested claims go in verify only; '
                    f'a real limit is "can\'t" plus what to do instead (plan.md rule 3)')
    if 'sources:' in head and 'checked:' not in head:
        errs.append('sources have no checked: date')
    if DEFINITION not in body:
        errs.append('the one-line definition is missing or changed (plan.md rule 4)')
    if '**Who this is for:**' not in body or '**Not for you if:**' not in body:
        errs.append('Who this is for / Not for you if box is missing')
    drift = definition_drift()
    if drift:
        errs.append('the one-line definition in build_site.py (DEFINITION) is not word for word in: ' + ', '.join(drift))
    body_seen = re.sub(r'<!--.*?-->\n?', '', body, flags=re.S)  # build_site.py drops comments too
    titles = [title] + re.findall(r'^#{1,6} (.+)$', body_seen, re.M)
    if any(OLD_TAGLINE.search(t) for t in titles):
        errs.append('"Catch every word" in a title or heading: titles use "Catch every line." (owner, 2026-12-05)')
    h1 = re.search(r'^# (.+)$', body_seen, re.M)
    if not h1:
        errs.append('no # heading')
    first_para = (body_seen.split('\n# ', 1)[-1].split('\n\n', 2) + ['', ''])[1] if h1 else ''
    plain = lambda s: re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s.replace('**', '')).split()
    if answer and plain(first_para) != plain(answer):
        errs.append('first paragraph is not the same as the answer field (plan.md rule 1)')
    h2 = re.findall(r'^## (.+)$', body, re.M)
    if not any(h.lower().startswith('frequently asked') for h in h2):
        errs.append('no "Frequently asked questions" section')
    if not any(h.lower().startswith('next steps') for h in h2):
        errs.append('no "Next steps" section')
    if re.search(r'[一-鿿]', body_seen):  # comments are not on the page
        errs.append('Chinese characters in the English page')
    public = '\n'.join([field(head, k) or '' for k in PUBLIC_FIELDS] + [body])
    public = re.sub(r'<!--.*?-->', '', public, flags=re.S)
    for pat, why in BANNED:
        m = re.search(pat, public, re.I)
        if m:
            errs.append(f'{why}: "{m.group(0)}"')
    for sentence in re.split(r'(?<=[.!?])\s+|\n', public):
        for pat, why in CLAIMS:
            if re.search(pat, sentence, re.I) and not NEGATION.search(sentence) and not NOT_A_CLAIM.search(sentence):
                errs.append(f'{why}: "{sentence.strip()[:120]}"')
    errs += check_registry(f, head, in_stock)
    return errs


# ---------------------------------------------------------------- Chinese articles (website-seo.md 5.8, owner 2026-12-09)

# Lengths in Chinese characters the way Word counts 字数 (A.zh_count: a Chinese character, a Chinese punctuation mark,
# an English word and a number are 1 each). Titles and descriptions also by display width (a Chinese character is 2):
# search results cut them there, and audit_site.py stops the publish at the same numbers.
ZH_TITLE_WIDTH, ZH_DESC_WIDTH, ZH_DESC_MIN = 60, 150, 50
ZH_ANSWER, ZH_SECTION, ZH_BODY_MIN = (80, 150), (150, 500), 700
ZH_WHO, ZH_NOT = '**适合谁：**', '**不适合：**'
ZH_FAQ, ZH_NEXT = '常见问题', '下一步'
# No prices: the CN and US App Stores have different ones, and the owner may change them (china-channels.md 0).
ZH_PRICE = re.compile(r'[¥￥$€]|\d ?(?:美元|美金|元|块钱?|人民币|RMB|USD|CNY)|\{\{price', re.I)


def zh_text(md):
    """Markdown as read on the page: no comments, link addresses or marks."""
    md = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', re.sub(r'<!--.*?-->', '', md, flags=re.S))
    md = re.sub(r'^\|[\s:|-]+$', '', md, flags=re.M)  # |---|---|
    return re.sub(r'\*\*|`|\|', ' ', re.sub(r'^\s*(?:#+|>|[-*]|\d+\.)\s+', '', md, flags=re.M))


def lint_zh(f):
    """The rules for content/zh and content/backlog/zh. Inside the file, path, related and links are written without
    /zh (build_site.py adds it); the ledger and the site map list the page as /zh/..."""
    errs = []
    live = CONTENT / 'zh'
    in_stock = (BACKLOG / 'zh').resolve() in f.resolve().parents
    head, body = front(f.read_text(encoding='utf-8'))
    if not head:
        return ['no front matter']
    for k in REQUIRED:
        if field(head, k) in (None, ''):
            errs.append(f'front matter: {k} is missing or empty')
    if field(head, 'lang') != 'zh':
        errs.append('lang must be zh')
    get = lambda k: field(head, k) or ''
    title, desc, answer, path = get('title'), get('description'), get('answer'), get('path')
    body = re.sub(r'<!--.*?-->\n?', '', body, flags=re.S)  # build_site.py drops comments too
    squeeze = lambda s: re.sub(r'\s', '', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s.replace('**', '')))

    # lengths
    if B.width(title) > ZH_TITLE_WIDTH:
        errs.append(f'title is {B.width(title)} wide (max {ZH_TITLE_WIDTH}: 30 Chinese characters, a letter or digit is half)')
    if B.width(desc) > ZH_DESC_WIDTH or A.zh_count(desc) < ZH_DESC_MIN:
        errs.append(f'description is {A.zh_count(desc)} characters, {B.width(desc)} wide (at least {ZH_DESC_MIN} characters, '
                    f'at most {ZH_DESC_WIDTH} wide: 75 Chinese characters, a letter or digit is half)')
    n = A.zh_count(answer)
    if not ZH_ANSWER[0] <= n <= ZH_ANSWER[1]:
        errs.append(f'answer is {n} characters ({ZH_ANSWER[0]} to {ZH_ANSWER[1]})')
    if 'CatchLine' not in answer:
        errs.append('answer does not name CatchLine')
    if re.match(r'(?:它|这个|这款|该|本 ?App|本产品|我们|此)', answer):
        errs.append('answer starts with a pronoun; name CatchLine or the thing asked about')

    # addresses, links, question numbers
    expect = (BACKLOG / 'zh' if in_stock else live) / (path.strip('/') + ('/index' if path.endswith('/') else '') + '.md')
    if expect.resolve() != f.resolve():
        errs.append(f'path {path} does not match the file location (write it without /zh)')
    for link in sorted(set(re.findall(r'(?<![\w.])/zh/[a-z0-9/#-]*', get('related') + ' ' + ' '.join(re.findall(r'\]\(([^)]*)\)', body))))):
        errs.append(f'write {link} without /zh: links in a Chinese article go to the Chinese page by themselves')
    for need, what in (('/download', 'the download page'), ('/features', 'the features page or a feature page')):
        if need not in get('related'):
            errs.append(f'related has no link to {what}')
        if f']({need})' not in body:
            errs.append(f'the page has no link to {need} (audit_site.py wants /features, /download and another article)')
    errs += check_links(head, body, in_stock, live)
    bank = {int(n_): row for row, n_ in re.findall(r'^(\| (\d+) \|.*)$', CHINESE_QUESTIONS.read_text(encoding='utf-8')
                                                   .split('\n### 5.2', 1)[-1].split('\n### 5.3', 1)[0], re.M)}
    qids = re.findall(r'\b[EZ]-\d+\b', get('question_ids'))
    if not qids or not qids[0].startswith('Z-'):
        errs.append('question_ids: the first one must be a Chinese question, Z- plus its row number in '
                    'docs/marketing/china-channels.md 5.2 (row 1 is Z-001)')
    for qid in qids:
        if qid.startswith('E-'):
            if f'| {qid} |' not in QUESTIONS.read_text(encoding='utf-8'):
                errs.append(f'question_ids: {qid} is not in docs/marketing/questions.md')
        elif int(qid[2:]) not in bank:
            errs.append(f'question_ids: {qid} is not in docs/marketing/china-channels.md 5.2')
        elif '不写' in bank[int(qid[2:])]:
            errs.append(f'question_ids: {qid} is marked 不写 in docs/marketing/china-channels.md 5.2')
    if 'sources:' in head and 'checked:' not in head:
        errs.append('sources have no checked: date')
    if path.startswith(('/compare/', '/learn/')) and not re.search(r'^\s*-?\s*url: *https?://', head, re.M):
        errs.append('a compare or learn page needs at least one source url')

    # the parts every page has
    definition = f"**{B.DEFINITION['zh-Hans']}**"
    if body.count(definition) != 1 or body.count(B.DEFINITION['zh-Hans']) != 1:
        errs.append('the one-line definition must be there exactly once, in bold, word for word: ' + definition)
    drift = definition_drift('zh-Hans', (TEMPLATE_ZH, SEO))
    if drift:
        errs.append('the one-line definition in build_site.py (DEFINITION) is not word for word in: ' + ', '.join(drift))
    for box in (ZH_WHO, ZH_NOT):
        if not re.search(r'^> ' + re.escape(box) + r' ?\S', body, re.M):
            errs.append(f'the "> {box} ..." line is missing')
    heads = re.findall(r'^#{1,6} (.+)$', body, re.M)
    h1 = re.findall(r'^# (.+)$', body, re.M)
    if len(h1) != 1:
        errs.append(f'{len(h1)} "# " headings (exactly 1)')
    first_para = (body.split('\n# ', 1)[-1].split('\n\n', 2) + ['', ''])[1]
    if answer and h1 and squeeze(first_para) != squeeze(answer):
        errs.append('first paragraph is not the same as the answer field (plan.md rule 1)')
    parts = re.split(r'^## (.+)$', body, flags=re.M)
    sections = [(h.strip(), s) for h, s in zip(parts[1::2], parts[2::2])]
    names = [h for h, _ in sections]
    for need in (ZH_FAQ, ZH_NEXT):
        if need not in names:
            errs.append(f'no "## {need}" section')
    own = [(h, s) for h, s in sections if h not in (ZH_FAQ, ZH_NEXT)]
    if not any(h.endswith('？') for h, _ in own):
        errs.append('no ## heading is a question ending in ？')
    for h, s in own:
        n = A.zh_count(zh_text(s))
        prose = A.zh_count(zh_text(re.sub(r'^\|.*$', '', s, flags=re.M)))
        if n < ZH_SECTION[0] or prose > ZH_SECTION[1]:
            errs.append(f'section "{h}" is {n} characters, {prose} without its table '
                        f'({ZH_SECTION[0]} to {ZH_SECTION[1]}, tables not counted for the maximum)')
    n = A.zh_count(zh_text(body))
    if n < ZH_BODY_MIN:
        errs.append(f'the page is {n} characters (at least {ZH_BODY_MIN})')
    faq = re.findall(r'^\*\*(.+)\*\*\n(?=\S)', dict(sections).get(ZH_FAQ, ''), re.M)
    if not 3 <= len(faq) <= 6:
        errs.append(f'{len(faq)} questions under "## {ZH_FAQ}" (3 to 6; each is a line **问题？** with the answer on the next line)')

    # wording
    public = '\n'.join([get(k) for k in PUBLIC_FIELDS] + [body])
    own_words = public  # everything but the FAQ questions, which keep the user's words
    for q in faq:
        own_words = own_words.replace(f'**{q}**\n', '\n', 1)
    if any(OLD_TAGLINE.search(x) for x in [title] + heads):
        errs.append('"Catch every word" in a title or heading: titles use "Catch every line." (owner, 2026-12-05)')
    for pat, why in A.ZH_REDLINES + A.REDLINES + [(A.ZH_ABSOLUTE, '广告法绝对化用语或吹嘘的词，换成具体事实（「最好先…」写「建议先…」）')]:
        for hit in sorted({m.group(0) for m in re.finditer(pat, own_words)}):
            errs.append(f'{why}: "{hit}"')
    for pat, why in [(r'(?i)soniox', '不提语音服务商的名字'), (ZH_PRICE, '中文文章不写价格（国区和美区不同），写「价格以 App Store 显示的为准」'),
                     (r'【', 'placeholder left in the page (don\'t use 【】 at all)'),
                     (r'\]\(https?://(?:www\.)?catchlineapp\.com', 'link to pages on the site with a relative address like /learn/xxx'),
                     (r'在当今|随着[^，。]{0,20}(?:发展|普及|进步)|你是否|想象一下|众所周知', '不写热身的开头')]:
        m = re.search(pat, public)
        if m:
            errs.append(f'{why}: "{m.group(0)}"')
    errs += [f'{why}: "{s[:80]}"' for why, s in A.claim_hits(zh_text(public), zh=True)]
    return errs + check_registry(f, head, in_stock, live, '/zh')


def main():
    files = [Path(a) for a in sys.argv[1:]]
    if not files:
        print(__doc__)
        sys.exit(1)
    bad = 0
    for f in files:
        errs = lint(f)
        print(f'{"OK  " if not errs else "FAIL"} {f}')
        for e in errs:
            print(f'     - {e}')
        bad += bool(errs)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
