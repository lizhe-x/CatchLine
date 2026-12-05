#!/usr/bin/env python3
"""Collect how real people ask about live captions, call captions, translation and hearing loss, and show which
questions the CatchLine site already answers.

Sources (all public, plain requests, no login, no browser disguise, a pause between requests):
  - Google autocomplete (suggestqueries.google.com): what people type into search
  - App Store customer reviews of competing apps (Apple's public review RSS, itunes.apple.com/<country>/rss/
    customerreviews): what users of Live Transcribe, Otter, Google Translate, Rogervoice ... complain about or wish for.
    Review titles and the first sentence of each review are listed; only keep the ones that are real questions or
    real needs, and quote them as the user wrote them.
Reddit, Bing and "People also ask" refuse scripts: open them in a browser and read them like a person.

Usage:
  python3 -I .claude/skills/website-article/scripts/find_questions.py "live captions iphone" "caption phone calls"
  python3 -I .claude/skills/website-article/scripts/find_questions.py --deep "translate phone call"
  python3 -I .claude/skills/website-article/scripts/find_questions.py --reviews            # competitor reviews only
  python3 -I .claude/skills/website-article/scripts/find_questions.py --reviews --app otter --pages 3
  python3 -I .claude/skills/website-article/scripts/find_questions.py --seeds              # the default seed list

Options:
  --deep        also try "<seed> a" ... "<seed> z" in autocomplete (26 more requests per seed)
  --reviews     also read competitor reviews (alone: reviews only); --app <key> limits it to one app (keys below)
  --pages N     review pages per app, 50 reviews a page, at most 10 (default 1)
  --country cc  App Store country for reviews (default us)
  --grep word   only keep reviews whose text contains this word (repeatable), e.g. --grep call --grep translat

Output: Markdown, ready to paste into the question bank (docs/marketing/questions.md, see its section 2 for the
row format) after you pick the rows worth keeping. Numbers are left for you to fill in.
"""
import json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CONTENT = [REPO / 'website' / 'content' / 'en', REPO / 'website' / 'content' / 'backlog' / 'en']
UA = 'catchline-question-research/1.0'
PREFIXES = ['', 'how to ', 'can ', 'why ', 'is ', 'best ']
SUFFIX_LETTERS = 'abcdefghijklmnopqrstuvwxyz'

# Seeds people actually type, by theme. Run a theme at a time; trim what is off topic.
SEEDS = {
    'captions': ['live captions iphone', 'live caption app', 'real time transcription app', 'speech to text app iphone',
                 'live transcribe iphone', 'subtitles for real life conversations'],
    'calls': ['caption phone calls', 'phone call captions', 'transcribe phone call iphone', 'live captions on calls',
              'speakerphone transcription', 'captioned telephone app'],
    'translation': ['translate phone call', 'real time translation app', 'live translation iphone',
                    'translate conversation app', 'translate meeting in real time', 'interpreter app for doctor visit'],
    'hearing': ['app for deaf people iphone', 'hard of hearing app', 'hearing loss phone calls',
                'apps for hard of hearing', 'deaf captions app', 'hearing aid phone calls captions'],
    'situations': ['captions for zoom meeting on phone', 'transcribe lecture in real time', 'understand accents on phone',
                   'english phone call anxiety', 'call bank in english non native', 'live captions in class'],
    'competitors': ['live transcribe for iphone', 'otter alternative', 'google translate conversation mode',
                    'microsoft translator conversation', 'ios live captions', 'iphone live translation phone call'],
}

# Competing apps on the App Store (ids checked 2026-12-05 against apps.apple.com). Keep in step with
# docs/marketing/competitors.md.
APPS = {
    'live-transcribe': (1471473738, 'Live Transcribe (Mighty Fine Apps, iPhone; not Google)'),
    'otter': (1276437113, 'Otter Transcribe Voice Notes'),
    'google-translate': (414706506, 'Google Translate'),
    'apple-translate': (1514844618, 'Apple Translate'),
    'ms-translator': (1018949559, 'Microsoft Translator'),
    'rogervoice': (1033113354, 'Rogervoice - Call Captions'),
    'innocaption': (1333988644, 'InnoCaption'),
    'captioncall': (1529823668, 'CaptionCall'),
    'clearcaptions': (1389230518, 'ClearCaptions Mobile'),
    'rylo': (1514154600, 'Rylo (formerly Nagish)'),
    'ava': (1030067058, 'Ava Transcribe Voice to Text'),
    'hearing-buddy': (6747363502, 'Hearing Buddy - Speech To Text'),
    'earshot': (6768166317, 'Earshot Live Transcription'),
    'itranslate-converse': (1241264761, 'iTranslate Converse'),
    'papago': (1147874819, 'Naver Papago'),
    'catchline': (6821463028, 'CatchLine (our own app, for reference)'),
}


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode('utf-8', 'replace')


def google(q, deep):
    out = {}
    seeds = [p + q for p in PREFIXES] + ([q + ' ' + c for c in SUFFIX_LETTERS] if deep else [])
    for s in seeds:
        url = 'https://suggestqueries.google.com/complete/search?client=firefox&q=' + urllib.parse.quote(s)
        try:
            for hit in json.loads(get(url))[1]:
                out.setdefault(hit, url)
        except Exception as e:  # keep going; one failed seed is not a reason to stop
            print(f'<!-- google failed for {s!r}: {e} -->', file=sys.stderr)
        time.sleep(0.4)
    return out


def reviews(key, pages, country, words):
    """Review title + first sentence -> link to the app's review page. Apple's RSS, 50 reviews a page, up to 10."""
    app_id, name = APPS[key]
    out = {}
    for page in range(1, min(pages, 10) + 1):
        url = (f'https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}'
               '/sortby=mostrecent/json')
        try:
            entries = json.loads(get(url)).get('feed', {}).get('entry', [])
        except Exception as e:
            print(f'<!-- reviews failed for {key} page {page}: {e} -->', file=sys.stderr)
            break
        if isinstance(entries, dict):
            entries = [entries]
        for e in entries:
            if 'im:rating' not in e:
                continue  # the first entry of old feeds is the app itself
            title = e.get('title', {}).get('label', '').strip()
            body = e.get('content', {}).get('label', '').strip()
            first = re.split(r'(?<=[.!?])\s', body, 1)[0][:200]
            text = f'{title} — {first}' if first and first != title else title
            if words and not any(w.lower() in (title + ' ' + body).lower() for w in words):
                continue
            stars = e['im:rating']['label']
            link = f'https://apps.apple.com/{country}/app/id{app_id}?see-all=reviews'
            out.setdefault(f'{text} ({name}, {stars}★)', link)
        time.sleep(1)
    return out


def answered():
    """primary_question and title of every live English page and every page in the stock, to spot overlaps."""
    pages = []
    for f in sorted(x for root in CONTENT if root.exists() for x in root.rglob('*.md')):
        head = f.read_text(encoding='utf-8').split('\n---', 1)[0]
        path = re.search(r'^path:\s*(\S+)', head, re.M)
        pq = re.search(r'^primary_question:\s*"?(.*?)"?\s*$', head, re.M)
        title = re.search(r'^title:\s*"?(.*?)"?\s*$', head, re.M)
        pages.append((path.group(1) if path else str(f), (pq.group(1) if pq else ''), (title.group(1) if title else '')))
    return pages


def words(s):
    return {w for w in re.findall(r'[a-z0-9]+', s.lower()) if w not in
            {'catchline', 'the', 'a', 'an', 'to', 'how', 'do', 'i', 'my', 'can', 'you', 'your', 'on', 'from',
             'is', 'it', 'with', 'for', 'of', 'in', 'and', 'or', 'what', 'does', 'when', 'why', 'use', 'app', 'iphone'}}


def closest(q, pages):
    """Pages whose main question or title shares most words with q (a hint, not a verdict)."""
    qw = words(q)
    scored = []
    for path, pq, title in pages:
        pw = words(pq) | words(title)
        if qw and pw:
            s = len(qw & pw) / len(qw)
            if s >= 0.5:
                scored.append((s, path))
    return ', '.join(p for _, p in sorted(scored, reverse=True)[:2])


def opt(name, default=None):
    vals = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == name]
    return vals if default == [] else (vals[-1] if vals else default)


def main():
    if '--seeds' in sys.argv:
        for theme, seeds in SEEDS.items():
            print(f'{theme}: ' + ' | '.join(seeds))
        print('apps (--app): ' + ', '.join(APPS))
        return
    valued = {'--app', '--pages', '--country', '--grep'}
    args = [a for i, a in enumerate(sys.argv[1:], 1)
            if not a.startswith('--') and sys.argv[i - 1] not in valued]
    use_reviews = '--reviews' in sys.argv
    if not args and not use_reviews:
        print(__doc__)
        sys.exit(1)
    deep = '--deep' in sys.argv
    pages = answered()
    print('| 问法（用户原话） | 出处 | 已有的近似页（提示，人来判断） |')
    print('|---|---|---|')
    found = {}
    for q in args:
        for text, link in google(q, deep).items():
            found.setdefault(text, link)
        time.sleep(1)
    if use_reviews:
        keys = [opt('--app')] if opt('--app') else [k for k in APPS if k != 'catchline']
        for k in keys:
            if k not in APPS:
                sys.exit(f'unknown app {k}; one of: {", ".join(APPS)}')
            found.update(reviews(k, int(opt('--pages', '1')), opt('--country', 'us'), opt('--grep', [])))
    for text, link in found.items():
        t = text.replace('|', '/').replace('\n', ' ')
        print(f'| {t} | [链接]({link}) | {closest(text, pages)} |')


if __name__ == '__main__':
    main()
