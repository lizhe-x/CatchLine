"""Local test of the daily publish: "one article goes live today", with S3 and CloudFront faked in memory.

Run: python3 -I website/publish/test_daily_publish.py
Uses the real source_bundle.py, build_site.py and indexnow.py (--dry-run, so nothing leaves the machine).
Never touches AWS or the network.
"""
import hashlib, io, json, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import daily_publish as D  # noqa: E402

SITE_B, SRC_B = 'site-bucket', 'source-bucket'
CFG = {'site_bucket': SITE_B, 'source_bucket': SRC_B, 'distribution_id': 'EDIST', 'site_url': 'https://catchlineapp.com'}
DAY0, DAY1 = '2031-03-03', '2031-03-04'  # a Monday and Tuesday far from any real schedule
DAY2 = '2031-03-05'  # the Chinese-only article below goes live
ARTICLE = f"""---
id: guides-daily-publish-test
type: guide
lang: en
path: /guides/daily-publish-test
title: "Daily Publish Test Article"
description: "Only exists inside test_daily_publish.py."
primary_question: "Does the daily publish put a scheduled article online?"
answer: >-
  CatchLine's daily publish puts a scheduled article online on its day.
schema: [BreadcrumbList]
related: [/features, /download]
updated: {DAY1}
publish_on: {DAY1}
status: approved
---

# Daily Publish Test Article

CatchLine's daily publish puts a scheduled article online on its day.

## Does it work?

Yes.
"""


ARTICLE_ZH = f"""---
id: zh-learn-daily-publish-test-zh
type: article
lang: zh
path: /learn/daily-publish-test-zh
title: "每日上线测试"
description: "只在 test_daily_publish.py 里有。"
updated: {DAY2}
publish_on: {DAY2}
status: approved
---

# 每日上线测试

到了日子，CatchLine 的中文文章自己上线。
"""


class NotFound(Exception):
    def __str__(self):
        return 'An error occurred (404) when calling the HeadObject operation: Not Found'


class FakeS3:
    def __init__(self):
        self.objects = {}  # (bucket, key) -> (bytes, {ContentType, CacheControl})
        self.puts = []

    def _put(self, bucket, key, data, extra):
        self.objects[(bucket, key)] = (data, extra)
        self.puts.append((bucket, key))

    def download_file(self, bucket, key, path):
        if (bucket, key) not in self.objects:
            raise NotFound()
        pathlib.Path(path).write_bytes(self.objects[(bucket, key)][0])

    def upload_file(self, path, bucket, key, ExtraArgs=None):
        self._put(bucket, key, pathlib.Path(path).read_bytes(), dict(ExtraArgs or {}))

    def get_object(self, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise Exception('An error occurred (NoSuchKey) when calling the GetObject operation')
        return {'Body': io.BytesIO(self.objects[(Bucket, Key)][0])}

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self._put(Bucket, Key, Body, {'ContentType': ContentType})

    def get_paginator(self, name):
        assert name == 'list_objects_v2'
        s3 = self

        class P:
            def paginate(self, Bucket):
                yield {'Contents': [{'Key': k, 'ETag': '"' + hashlib.md5(v[0]).hexdigest() + '"'}
                                    for (b, k), v in sorted(s3.objects.items()) if b == Bucket]}
        return P()

    def keys(self, bucket):
        return {k for (b, k) in self.objects if b == bucket}


class FakeCloudFront:
    def __init__(self):
        self.invalidations = []

    def create_invalidation(self, DistributionId, InvalidationBatch):
        assert DistributionId == 'EDIST'
        items = InvalidationBatch['Paths']['Items']
        assert InvalidationBatch['Paths']['Quantity'] == len(items)
        self.invalidations.append(items)
        return {'Invalidation': {'Id': f'I{len(self.invalidations)}'}}


class DailyPublishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = pathlib.Path(tempfile.mkdtemp(prefix='daily-publish-test-'))
        tgz = cls.tmp / 'repo.tar.gz'
        subprocess.run([sys.executable, '-I', str(REPO / 'website/tools/source_bundle.py'), '--out', str(tgz)],
                       check=True, capture_output=True)
        # Add one article scheduled for DAY1, as publish_from_backlog.py would before deploy.sh.
        src = cls.tmp / 'unpacked'
        with tarfile.open(tgz) as t:
            t.extractall(src, **({'filter': 'data'} if sys.version_info >= (3, 12) else {}))
        art = src / 'website/content/en/guides/daily-publish-test.md'
        art.parent.mkdir(parents=True, exist_ok=True)
        art.write_text(ARTICLE, encoding='utf-8')
        art = src / 'website/content/zh/learn/daily-publish-test-zh.md'
        art.parent.mkdir(parents=True, exist_ok=True)
        art.write_text(ARTICLE_ZH, encoding='utf-8')
        cls.bundle = cls.tmp / 'bundle.tar.gz'
        with tarfile.open(cls.bundle, 'w:gz') as t:
            for p in sorted(src.rglob('*')):
                if p.is_file():
                    t.add(p, arcname=p.relative_to(src).as_posix())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def fresh(self):
        s3, cf = FakeS3(), FakeCloudFront()
        s3.objects[(SRC_B, D.BUNDLE_KEY)] = (self.bundle.read_bytes(), {})
        return s3, cf

    def publish(self, s3, cf, day, asked=None, status=200):
        def status_of(url):
            if asked is not None:
                asked.append(url)
            return status
        return D.run(CFG, s3, cf, as_of=day, status_of=status_of, indexnow_dry_run=True, wait=False, check_pause=0)

    def runs(self, s3):
        return [json.loads(x) for x in s3.objects[(SRC_B, D.RUNS_KEY)][0].decode().splitlines()]

    def test_article_goes_live_on_its_day(self):
        s3, cf = self.fresh()
        # The day before: what deploy.sh would have put online. The article is not there yet.
        r0 = self.publish(s3, cf, DAY0)
        self.assertEqual(r0['status'], 'ok')
        live0 = s3.keys(SITE_B)
        self.assertIn('index.html', live0)
        self.assertNotIn('guides/daily-publish-test.html', live0)
        sitemap0 = s3.objects[(SITE_B, 'sitemap-en.xml')][0]
        self.assertNotIn(b'daily-publish-test', sitemap0)

        # Its day: only the article and the pages listing it change.
        s3.puts.clear()
        asked = []
        r1 = self.publish(s3, cf, DAY1, asked=asked)
        self.assertEqual(r1['status'], 'ok', r1.get('error'))
        self.assertIn('guides/daily-publish-test.html', r1['added'])
        self.assertIn('guides/daily-publish-test.md', r1['added'])
        self.assertIn('sitemap-en.xml', r1['changed'])
        self.assertNotIn('assets/site.css', r1['added'] + r1['changed'])
        uploaded = {k for b, k in s3.puts if b == SITE_B}
        self.assertEqual(uploaded, set(r1['added'] + r1['changed']))
        self.assertLess(len(uploaded), len(live0) // 2, 'uploaded far more than what changed')
        self.assertIn(b'daily-publish-test', s3.objects[(SITE_B, 'sitemap-en.xml')][0])

        # headers on the new files
        _, extra = s3.objects[(SITE_B, 'guides/daily-publish-test.html')]
        self.assertEqual(extra, {'ContentType': 'text/html; charset=utf-8', 'CacheControl': 'public, max-age=0, s-maxage=86400, must-revalidate'})
        _, extra = s3.objects[(SITE_B, 'guides/daily-publish-test.md')]
        self.assertEqual(extra['ContentType'], 'text/markdown; charset=utf-8')

        # only changed paths invalidated, both the bucket key and the clean address
        inv = cf.invalidations[-1]
        self.assertIn('/guides/daily-publish-test.html', inv)
        self.assertIn('/guides/daily-publish-test', inv)
        self.assertNotIn('/*', inv)
        self.assertNotIn('/assets/site.css', inv)

        # the new page was checked on the live address
        self.assertIn('https://catchlineapp.com/guides/daily-publish-test', asked)
        self.assertEqual(r1['checked']['/guides/daily-publish-test'], 200)
        # IndexNow runs and reads the sitemap that now lists the article (asserted above). Its printout shows only
        # the first 10 addresses, and with no saved state (dry-run) every page counts as new, so the article's own
        # address may be past the cut once the real site has more than a handful of articles.
        self.assertIn('IndexNow', r1['indexnow'])
        self.assertRegex(r1['indexnow'], r'IndexNow: \d+ pages in the sitemap, [1-9]\d* new or changed')

        # runs.jsonl has one line per run
        runs = self.runs(s3)
        self.assertEqual([r['as_of'] for r in runs], [DAY0, DAY1])
        self.assertEqual(runs[-1]['status'], 'ok')
        self.assertIn('commit', runs[-1]['bundle'])

        # Running again the same day changes nothing and invalidates nothing.
        n_inv = len(cf.invalidations)
        s3.puts.clear()
        r2 = self.publish(s3, cf, DAY1)
        self.assertEqual((r2['added'], r2['changed']), ([], []))
        self.assertEqual(len(cf.invalidations), n_inv)
        self.assertEqual({k for b, k in s3.puts if b == SITE_B}, set())
        self.assertEqual(len(self.runs(s3)), 3)

    def test_chinese_only_article_goes_live_on_its_day(self):
        s3, cf = self.fresh()
        self.publish(s3, cf, DAY1)
        self.assertNotIn('zh/learn/daily-publish-test-zh.html', s3.keys(SITE_B))
        self.assertNotIn(b'daily-publish-test-zh', s3.objects[(SITE_B, 'sitemap-zh.xml')][0])
        r = self.publish(s3, cf, DAY2)
        self.assertEqual(r['status'], 'ok', r.get('error'))
        for k in ('zh/learn/daily-publish-test-zh.html', 'zh/learn/daily-publish-test-zh.md'):
            self.assertIn(k, r['added'])
        for k in ('zh/learn/index.html', 'zh/articles.html', 'zh/llms.txt', 'sitemap-zh.xml'):  # new or changed
            self.assertIn(b'daily-publish-test-zh', s3.objects[(SITE_B, k)][0], k)
        self.assertNotIn('learn/daily-publish-test-zh.html', s3.keys(SITE_B))
        self.assertNotIn(b'daily-publish-test-zh', s3.objects[(SITE_B, 'sitemap-en.xml')][0])

    def test_failed_check_is_recorded(self):
        s3, cf = self.fresh()
        with self.assertRaises(RuntimeError):
            self.publish(s3, cf, DAY1, status=503)
        last = self.runs(s3)[-1]
        self.assertEqual(last['status'], 'failed')
        self.assertIn('503', last['error'])

    def test_dry_run_uploads_nothing(self):
        s3, cf = self.fresh()
        r = D.run(CFG, s3, cf, as_of=DAY1, dry_run=True)
        self.assertEqual(r['status'], 'dry-run')
        self.assertTrue(r['added'])
        self.assertEqual(s3.keys(SITE_B), set())
        self.assertEqual(cf.invalidations, [])

    def test_addresses(self):
        self.assertEqual(D.url_path('index.html'), '/')
        self.assertEqual(D.url_path('zh/index.html'), '/zh/')
        self.assertEqual(D.url_path('guides/index.html'), '/guides/')
        self.assertEqual(D.url_path('guides/x.html'), '/guides/x')
        self.assertEqual(D.url_path('guides/x.md'), '/guides/x.md')
        self.assertEqual(D.pages_to_check(['404.html', 'a.html', 'a.md']), ['/a'])
        self.assertEqual(D.invalidation_paths([f'p{i}.html' for i in range(200)]), ['/*'])
        self.assertEqual(D.today_et(__import__('datetime').datetime(2031, 3, 4, 3, 0, tzinfo=__import__('datetime').timezone.utc)),
                         '2031-03-03')

    def test_multipart_etag(self):
        f = self.tmp / 'big.bin'
        f.write_bytes(b'x' * (9 * 1024 * 1024))
        md5, multi = D.s3_etag(f)
        self.assertEqual(md5, hashlib.md5(f.read_bytes()).hexdigest())
        self.assertTrue(multi.endswith('-2'))

    def test_deploy_sh_uses_the_same_headers(self):
        sh = (REPO / 'website/deploy.sh').read_text(encoding='utf-8')
        for ext, (ctype, cache) in D.TYPES.items():
            line = re.search(rf"^\s*put_kind '\*{re.escape(ext)}' '([^']*)' '([^']*)'", sh, re.M)
            self.assertIsNotNone(line, f'deploy.sh has no put_kind line for {ext}')
            self.assertEqual(line.groups(), (ctype, cache), ext)
        self.assertIn(f"ASSET_CACHE='{D.ASSET_CACHE}'", sh)


if __name__ == '__main__':
    unittest.main(verbosity=2)
