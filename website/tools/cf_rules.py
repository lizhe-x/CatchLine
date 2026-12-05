"""catchlineapp.com address rules in Python: the same as the CloudFront functions in cloudfront/ (cf-rewrite.js,
cf-headers.js; taken from CouchShip's v4 on 2026-12-05). serve_site.py (local preview) and audit_site.py (checks) use
these, so the local site behaves like the live one. Change cloudfront/*.js and this file together;
cloudfront/test_functions.cjs checks the JavaScript side.
"""
import re

SITE = 'https://catchlineapp.com'
LANG = r'(?:/zh|/es)?'
SECTION = re.compile('^' + LANG + r'/(?:use-cases|guides|guides/troubleshooting|compare|learn|glossary)$')
HOME = re.compile('^' + LANG + '$')
# Addresses only scanners ask for get a bare 404 (same patterns as cf-rewrite.js).
SCAN_DOT = re.compile(r'/\.(?!well-known/)|\.\.')
SCAN_EXT = re.compile(r'\.(?:php\d?|phtml|aspx?|jsp|cgi|env|ini|ya?ml|sql|bak|old|orig|save|swp|log|conf|cfg|tfstate'
                      r'|zip|tar|gz|tgz|rar|7z|sh|exe|pem|key|axd|action)$', re.I)
SCAN_TOP = re.compile(r'^/(?:api|graphql|gql|wordpress|cgi-bin|phpmyadmin|pma|vendor|actuator|_profiler|server-status|webui'
                      r'|telescope|console|solr|boaform|hudson|jenkins|manager)(?:/|$)', re.I)
SCAN_WP = re.compile(r'(?:^|/)wp-(?:admin|content|includes|json|login)(?:/|$|\.)', re.I)


def route(uri):
    """-> ('redirect', location), ('serve', file path) or ('block', None), like cf-rewrite.js (host already catchlineapp.com)."""
    if SCAN_DOT.search(uri) or SCAN_EXT.search(uri) or SCAN_TOP.search(uri) or SCAN_WP.search(uri):
        return 'block', None
    if uri.startswith('/.well-known/'):
        return 'serve', uri
    if uri.endswith('.html') and uri != '/404.html':
        return 'redirect', uri[:-len('index.html')] if uri.endswith('/index.html') else uri[:-len('.html')]
    if uri and (HOME.match(uri) or SECTION.match(uri)):
        return 'redirect', uri + '/'
    if len(uri) > 1 and uri.endswith('/'):
        bare = uri.rstrip('/')
        if bare and not HOME.match(bare) and not SECTION.match(bare):
            return 'redirect', bare
    if uri.endswith('/'):
        return 'serve', uri + 'index.html'
    if '.' not in uri.rsplit('/', 1)[-1]:
        return 'serve', uri + '.html'
    return 'serve', uri


def content_type(uri):
    """The Content-Type cf-headers.js forces, or None."""
    return None


def md_canonical(uri, site=SITE):
    """The Link header cf-headers.js adds to a .md response, or None."""
    if not uri.endswith('.md'):
        return None
    page = uri[:-len('index.md')] if uri.endswith('/index.md') else uri[:-len('.md')]
    return f'<{site}{page}>; rel="canonical"'
