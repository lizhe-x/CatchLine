"""Daily publish of catchlineapp.com (Lambda catchline-website-daily-publish, docs/marketing/plan.md 3.2).

EventBridge runs it every weekday at 14:30 UTC. One run:
  1. fetch the source bundle website/deploy.sh uploaded last (s3://<source>/source/site-source.tar.gz);
  2. build the site as of today, US Eastern (build_site.py --as-of), so articles with publish_on: <today> appear;
  3. compare with the live bucket (MD5 / S3 ETag) and upload only new or changed files, with the same
     Content-Type and Cache-Control as deploy.sh; nothing is deleted (deploy.sh --delete owns removals);
  4. invalidate only the changed paths on CloudFront and wait for it;
  5. check that every new or changed page answers 200 on the live site;
  6. tell IndexNow (indexnow.py, its memory in s3://<source>/state/indexnow.json);
  7. append one JSON line to s3://<source>/state/runs.jsonl, success or not.

Environment: SITE_BUCKET, SOURCE_BUCKET, DISTRIBUTION_ID, SITE_URL (set by infra/lib/website-stack.ts).
Event (all optional): {"as_of": "YYYY-MM-DD"} builds another day; {"dry_run": true} stops after the comparison.
Standard library + boto3 (in the Lambda runtime). Test: python3 -I website/publish/test_daily_publish.py
"""
import datetime, hashlib, json, mimetypes, os, pathlib, shutil, subprocess, sys, tarfile, tempfile, time
import urllib.error, urllib.request

BUNDLE_KEY = 'source/site-source.tar.gz'
INDEXNOW_STATE_KEY = 'state/indexnow.json'
RUNS_KEY = 'state/runs.jsonl'
WHOLE_SITE_AFTER = 200  # more changed paths than this: invalidate /* instead (one path, same price)
UA = 'catchline-daily-publish/1.0'

# File type -> (Content-Type, Cache-Control). website/deploy.sh uploads with the same table; change both.
# Pages and text: 1 hour (audit_site.py --live flags less; every publish invalidates CloudFront anyway).
# CSS / JS: 1 day (their names carry no version). Images and icons: 7 days.
PAGE_CACHE = 'public, max-age=0, s-maxage=86400, must-revalidate'
TYPES = {
    '.html': ('text/html; charset=utf-8', PAGE_CACHE),
    '.md': ('text/markdown; charset=utf-8', PAGE_CACHE),
    '.txt': ('text/plain; charset=utf-8', PAGE_CACHE),
    '.xml': ('application/xml', PAGE_CACHE),
    '.css': ('text/css; charset=utf-8', 'public, max-age=86400'),
    '.js': ('text/javascript; charset=utf-8', 'public, max-age=86400'),
    # Named, not guessed: the App Store badges and QR codes (.svg) and screenshots (.jpg) must not depend on the
    # machine's mime.types. Same 7 days as other images (ASSET_CACHE).
    '.svg': ('image/svg+xml', 'public, max-age=604800'),
    '.jpg': ('image/jpeg', 'public, max-age=604800'),
}
ASSET_CACHE = 'public, max-age=604800'


def headers_for(key):
    ext = os.path.splitext(key)[1].lower()
    if ext in TYPES:
        return TYPES[ext]
    return (mimetypes.guess_type(key)[0] or 'application/octet-stream'), ASSET_CACHE


def today_et(now=None):
    """Today's date on the US East Coast (what publish_on means)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        return now.astimezone(ZoneInfo('America/New_York')).date().isoformat()
    except Exception:  # no tz database: EST is close enough at 14:30 UTC (same date either way)
        return (now - datetime.timedelta(hours=5)).date().isoformat()


# ---------------------------------------------------------------- comparing with the bucket

def s3_etag(path, part=8 * 1024 * 1024):
    """The ETag S3 gives this file: plain MD5, or for a multipart upload (aws s3 sync above 8 MiB) the MD5 of the
    parts' MD5s plus -<parts>. Returns both so either kind of remote ETag can be matched."""
    whole, parts = hashlib.md5(), []
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(part)
            if not chunk:
                break
            whole.update(chunk)
            parts.append(hashlib.md5(chunk).digest())
    multi = hashlib.md5(b''.join(parts)).hexdigest() + f'-{len(parts)}' if len(parts) > 1 else None
    return whole.hexdigest(), multi


def local_files(site):
    return {p.relative_to(site).as_posix(): p for p in sorted(site.rglob('*')) if p.is_file()}


def remote_files(s3, bucket):
    out = {}
    for page in s3.get_paginator('list_objects_v2').paginate(Bucket=bucket):
        for o in page.get('Contents', []):
            out[o['Key']] = o['ETag'].strip('"')
    return out


def diff(local, remote):
    """(added, changed, only_online): keys of new files, of files whose content differs, of files not in the build."""
    added, changed = [], []
    for key, path in local.items():
        if key not in remote:
            added.append(key)
            continue
        md5, multi = s3_etag(path)
        if remote[key] not in (md5, multi):
            changed.append(key)
    return added, changed, sorted(set(remote) - set(local))


# ---------------------------------------------------------------- addresses

def url_path(key):
    """Bucket key -> the address people use: guides/x.html -> /guides/x, guides/index.html -> /guides/."""
    if key == 'index.html':
        return '/'
    if key.endswith('/index.html'):
        return '/' + key[:-len('index.html')]
    if key.endswith('.html'):
        return '/' + key[:-len('.html')]
    return '/' + key


def invalidation_paths(keys):
    """CloudFront caches under the address after cf-rewrite.js (/guides/x -> /guides/x.html), i.e. the bucket key.
    The clean address is added too, for anything cached before the function was attached."""
    paths = set()
    for k in keys:
        paths.add('/' + k)
        paths.add(url_path(k))
    if len(paths) > WHOLE_SITE_AFTER:
        return ['/*']
    return sorted(paths)


def pages_to_check(keys):
    return sorted(url_path(k) for k in keys if k.endswith('.html') and k != '404.html')


def http_status(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError) as e:
        return f'error: {e}'


def check_pages(site_url, paths, status_of=http_status, tries=3, pause=10):
    """{path: status} after up to `tries` attempts each (a fresh invalidation can take a moment to reach every edge)."""
    out = {}
    for p in paths:
        for n in range(tries):
            st = status_of(site_url + p)
            if st == 200:
                break
            if n < tries - 1:
                time.sleep(pause)
        out[p] = st
    return out


# ---------------------------------------------------------------- steps

def fetch_bundle(s3, bucket, work):
    tgz = work / 'site-source.tar.gz'
    s3.download_file(bucket, BUNDLE_KEY, str(tgz))
    src = work / 'src'
    src.mkdir()
    with tarfile.open(tgz) as t:
        for m in t.getmembers():  # our own bundle, but never write outside src
            target = (src / m.name).resolve()
            if src.resolve() not in target.parents and target != src.resolve():
                raise ValueError(f'bundle entry outside the folder: {m.name}')
            if not (m.isfile() or m.isdir()):
                raise ValueError(f'bundle entry is not a file or folder: {m.name}')
        if sys.version_info >= (3, 12):
            t.extractall(src, filter='data')
        else:
            t.extractall(src)
    return src


def build(src, out, as_of):
    env = {k: v for k, v in os.environ.items() if k not in ('CATCHLINE_AS_OF',)}
    dates = src / 'git-dates.json'
    if dates.is_file():
        env['CATCHLINE_GIT_DATES'] = str(dates)
    r = subprocess.run([sys.executable, '-I', str(src / 'website/tools/build_site.py'), '--out', str(out),
                        '--as-of', as_of], capture_output=True, text=True, env=env, timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f'build_site.py failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    return r.stdout.strip()


def upload(s3, bucket, local, keys):
    for k in keys:
        ctype, cache = headers_for(k)
        s3.upload_file(str(local[k]), bucket, k, ExtraArgs={'ContentType': ctype, 'CacheControl': cache})


def invalidate(cloudfront, dist_id, paths, wait=True):
    ref = f'daily-publish-{int(time.time())}'
    inv = cloudfront.create_invalidation(DistributionId=dist_id, InvalidationBatch={
        'Paths': {'Quantity': len(paths), 'Items': paths}, 'CallerReference': ref})
    inv_id = inv['Invalidation']['Id']
    if wait:
        cloudfront.get_waiter('invalidation_completed').wait(
            DistributionId=dist_id, Id=inv_id, WaiterConfig={'Delay': 15, 'MaxAttempts': 28})
    return inv_id


def indexnow(s3, bucket, src, site, work, dry_run=False):
    state = work / 'indexnow.json'
    try:
        s3.download_file(bucket, INDEXNOW_STATE_KEY, str(state))
    except Exception as e:  # first run: no memory yet, everything is sent once
        if 'Not Found' not in str(e) and '404' not in str(e) and 'NoSuchKey' not in str(e):
            raise
    before = state.read_bytes() if state.exists() else None
    cmd = [sys.executable, '-I', str(src / 'website/tools/indexnow.py'), '--site', str(site), '--state', str(state)]
    if dry_run:
        cmd.append('--dry-run')
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f'indexnow.py failed:\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
    if state.exists() and state.read_bytes() != before:
        s3.upload_file(str(state), bucket, INDEXNOW_STATE_KEY, ExtraArgs={'ContentType': 'application/json'})
    return r.stdout.strip()


def append_run(s3, bucket, record):
    try:
        old = s3.get_object(Bucket=bucket, Key=RUNS_KEY)['Body'].read()
    except Exception as e:
        if 'NoSuchKey' not in str(e) and 'Not Found' not in str(e) and '404' not in str(e):
            raise
        old = b''
    if old and not old.endswith(b'\n'):
        old += b'\n'
    line = json.dumps(record, ensure_ascii=False, sort_keys=True).encode() + b'\n'
    s3.put_object(Bucket=bucket, Key=RUNS_KEY, Body=old + line, ContentType='application/x-ndjson')


# ---------------------------------------------------------------- the run

def run(cfg, s3, cloudfront, as_of=None, dry_run=False, status_of=http_status, indexnow_dry_run=False,
        wait=True, check_pause=10):
    """One publish. cfg: site_bucket, source_bucket, distribution_id, site_url. Returns the run record
    (also appended to state/runs.jsonl). Raises after recording when a step failed."""
    as_of = as_of or today_et()
    rec = {'started': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
           'as_of': as_of, 'status': 'running', 'dry_run': bool(dry_run)}
    work = pathlib.Path(tempfile.mkdtemp(prefix='daily-publish-'))
    err = None
    try:
        src = fetch_bundle(s3, cfg['source_bucket'], work)
        meta = src / 'bundle.json'
        if meta.is_file():
            rec['bundle'] = json.loads(meta.read_text())
        site = work / 'site'
        rec['build'] = build(src, site, as_of)
        local = local_files(site)
        added, changed, only_online = diff(local, remote_files(s3, cfg['site_bucket']))
        rec.update(files=len(local), added=added, changed=changed, only_online=only_online[:50])
        if dry_run:
            rec['status'] = 'dry-run'
            return rec
        todo = added + changed
        upload(s3, cfg['site_bucket'], local, todo)
        if todo:
            paths = invalidation_paths(todo)
            rec['invalidated'] = paths if len(paths) <= 50 else paths[:50] + ['…']
            rec['invalidation_id'] = invalidate(cloudfront, cfg['distribution_id'], paths, wait=wait)
        checks = check_pages(cfg['site_url'], pages_to_check(todo), status_of=status_of, pause=check_pause)
        rec['checked'] = checks
        bad = {p: s for p, s in checks.items() if s != 200}
        if bad:
            raise RuntimeError(f'pages not answering 200: {bad}')
        rec['indexnow'] = indexnow(s3, cfg['source_bucket'], src, site, work, dry_run=indexnow_dry_run)
        rec['status'] = 'ok'
        return rec
    except Exception as e:
        err = e
        rec['status'] = 'failed'
        rec['error'] = f'{type(e).__name__}: {e}'[:4000]
        raise
    finally:
        rec['finished'] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
        try:
            append_run(s3, cfg['source_bucket'], rec)
        except Exception as e2:  # never hide the real failure behind a logging one
            print(f'could not append to {RUNS_KEY}: {e2}')
            if err is None:
                raise
        shutil.rmtree(work, ignore_errors=True)
        print(json.dumps(rec, ensure_ascii=False))


def handler(event, context):
    import boto3
    cfg = {'site_bucket': os.environ['SITE_BUCKET'], 'source_bucket': os.environ['SOURCE_BUCKET'],
           'distribution_id': os.environ['DISTRIBUTION_ID'], 'site_url': os.environ['SITE_URL'].rstrip('/')}
    event = event if isinstance(event, dict) else {}
    as_of = event.get('as_of')
    if as_of:
        datetime.date.fromisoformat(as_of)
    rec = run(cfg, boto3.client('s3'), boto3.client('cloudfront'), as_of=as_of, dry_run=bool(event.get('dry_run')))
    return {'status': rec['status'], 'as_of': rec['as_of'], 'added': len(rec.get('added', [])),
            'changed': len(rec.get('changed', []))}
