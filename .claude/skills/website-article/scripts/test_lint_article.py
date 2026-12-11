"""Local test of lint_article.py's link check: which pages count as live by the time this one is.

Run: python3 -I .claude/skills/website-article/scripts/test_lint_article.py
Works on a throwaway content/en folder in a temp directory with fixed dates; never reads the real articles.
"""
import pathlib, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lint_article as L  # noqa: E402

TODAY = '2031-03-04'
PAST, FUTURE, LATER = '2031-03-01', '2031-03-10', '2031-03-20'


def page(publish_on=''):
    return '---\nlang: en\n' + (f'publish_on: {publish_on}\n' if publish_on else '') + '---\n\n# Page\n'


class GoesLive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.en = pathlib.Path(self.tmp.name) / 'en'  # link_exists looks the language up by the folder name
        (self.en / 'learn').mkdir(parents=True)
        for slug, day in [('no-date', ''), ('past', PAST), ('today', TODAY), ('future', FUTURE)]:
            (self.en / 'learn' / f'{slug}.md').write_text(page(day), encoding='utf-8')
        self._as_of, L.B.AS_OF = L.B.AS_OF, TODAY  # what build_site.py goes by (today, US Eastern)

    def tearDown(self):
        L.B.AS_OF = self._as_of
        self.tmp.cleanup()

    def links(self, *targets, in_stock=True, mine=''):
        head = 'lang: en\n' + (f'publish_on: {mine}\n' if mine else '')
        body = '\n'.join(f'See [it]({t}).' for t in targets)
        return [e for e in L.check_links(head, body, in_stock, self.en) if 'goes live' in e]

    def test_publish_on_today_or_earlier_is_live(self):
        for slug in ('no-date', 'past', 'today'):
            self.assertEqual(L.goes_live(f'/learn/{slug}', self.en), '', slug)
        self.assertEqual(L.goes_live('/learn/future', self.en), FUTURE)

    def test_stock_page_may_link_to_live_pages_only(self):
        self.assertEqual(self.links('/learn/no-date', '/learn/past', '/learn/today'), [])
        self.assertEqual(self.links('/learn/future'), [f'links to /learn/future, which only goes live on {FUTURE}'])

    def test_scheduled_page_may_link_to_pages_live_by_its_own_day(self):
        self.assertEqual(self.links('/learn/past', '/learn/future', in_stock=False, mine=FUTURE), [])
        self.assertEqual(self.links('/learn/future', in_stock=False, mine=LATER), [])
        self.assertEqual(len(self.links('/learn/future', in_stock=False, mine=TODAY)), 1)

    def test_live_page_without_date_may_not_link_ahead(self):
        self.assertEqual(self.links('/learn/past', in_stock=False), [])
        self.assertEqual(len(self.links('/learn/future', in_stock=False)), 1)

    def test_section_home_live_once_its_first_article_is(self):
        self.assertEqual(L.goes_live('/learn/', self.en), '')
        for slug in ('no-date', 'past', 'today'):
            (self.en / 'learn' / f'{slug}.md').unlink()
        self.assertEqual(L.goes_live('/learn/', self.en), FUTURE)


if __name__ == '__main__':
    unittest.main(verbosity=2)
