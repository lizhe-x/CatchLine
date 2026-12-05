"""Tell search engines which catchlineapp.com pages changed, through IndexNow (indexnow.org), after a publish.

One request to api.indexnow.org reaches every engine that takes part (Bing, Yandex, Naver, Seznam, Yep…);
Bing's index also feeds ChatGPT search and Copilot. Google does not take part: it reads the sitemap.

Which pages: every <loc> in the built sitemap-*.xml whose <lastmod> differs from what the last successful run sent
(kept in --state). The first run sends them all. Pages without a lastmod are sent only the first time.

Usage (the daily publish runs this after the page checks, plan.md 3.2):
  python3 -I website/tools/indexnow.py --site <built folder> --state <json file> [--dry-run]

Standard library only. It sends nothing but the site's own public URLs and the public key.
"""
import argparse, json, pathlib, re, sys, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_site as B  # noqa: E402

API = 'https://api.indexnow.org/indexnow'
HOST = B.SITE.split('//', 1)[1]
UA = 'catchline-site-indexnow/1.0'


def built_pages(site):
    pages = {}
    for f in sorted(site.glob('sitemap-*.xml')):
        for block in re.findall(r'<url>(.*?)</url>', f.read_text(encoding='utf-8'), re.S):
            loc = re.search(r'<loc>(.*?)</loc>', block).group(1)
            lm = re.search(r'<lastmod>(.*?)</lastmod>', block)
            pages[loc] = lm.group(1) if lm else ''
    return pages


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, r.read().decode('utf-8', 'replace').strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True, help='the built site folder')
    ap.add_argument('--state', required=True, help='json file remembering what was sent last time')
    ap.add_argument('--dry-run', action='store_true', help='only say what would be sent')
    a = ap.parse_args()
    site, state_f = pathlib.Path(a.site), pathlib.Path(a.state)

    pages = built_pages(site)
    if not pages:
        sys.exit(f'No sitemap-*.xml with URLs in {site}.')
    sent = json.loads(state_f.read_text()) if state_f.exists() else {}
    todo = [u for u, lm in pages.items() if u not in sent or (lm and sent[u] != lm)]
    print(f'IndexNow: {len(pages)} pages in the sitemap, {len(todo)} new or changed since the last ping')
    if not todo:
        return
    for u in todo[:10]:
        print('  ' + u)
    if len(todo) > 10:
        print(f'  … and {len(todo) - 10} more')
    if a.dry_run:
        return

    key_url = f'{B.SITE}/{B.INDEXNOW_KEY}.txt'
    try:
        code, body = get(key_url)
    except (urllib.error.URLError, OSError) as e:
        sys.exit(f'Key file {key_url} not reachable ({e}); publish first. Nothing sent.')
    if code != 200 or body != B.INDEXNOW_KEY:
        sys.exit(f'Key file {key_url} does not hold the key in build_site.py; publish first. Nothing sent.')

    for i in range(0, len(todo), 10000):  # IndexNow takes up to 10,000 URLs a request
        batch = todo[i:i + 10000]
        data = json.dumps({'host': HOST, 'key': B.INDEXNOW_KEY, 'keyLocation': key_url, 'urlList': batch}).encode()
        req = urllib.request.Request(API, data=data, method='POST', headers={
            'Content-Type': 'application/json; charset=utf-8', 'User-Agent': UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                status = r.status
        except urllib.error.HTTPError as e:
            sys.exit(f'IndexNow said {e.code} {e.reason}: {e.read()[:300]!r}. State not updated; the next run retries.')
        except (urllib.error.URLError, OSError) as e:
            sys.exit(f'IndexNow not reachable ({e}). State not updated; the next run retries.')
        print(f'  sent {len(batch)} URLs: HTTP {status}')  # 200 = received; 202 = received, key check pending

    sent.update({u: pages[u] for u in todo})
    state_f.write_text(json.dumps(sent, indent=0, sort_keys=True))
    print(f'  state saved to {state_f}')


if __name__ == '__main__':
    main()
