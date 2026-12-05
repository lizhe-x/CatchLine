"""Build the site (build_site.py) into a temporary folder and serve it on localhost, with the same address rules as
catchlineapp.com (cf_rules.py = the CloudFront functions in cloudfront/): clean URLs, section homes
with a trailing slash, page addresses without one, .html addresses -> clean ones, missing pages -> 404.html with
status 404, and a Link: rel="canonical" header on every .md. For looking at the real site before publishing.

Usage: python3 -I website/tools/serve_site.py [--port 8766] [--as-of YYYY-MM-DD]
"""
import argparse, http.server, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cf_rules  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8766)
ap.add_argument('--as-of', help='show the site as it will be on this day (scheduled articles)')
a = ap.parse_args()
out = pathlib.Path(tempfile.mkdtemp(prefix='catchline-site-')) / 'site'
subprocess.run([sys.executable, '-I', str(HERE / 'build_site.py'), '--out', str(out)]
               + (['--as-of', a.as_of] if a.as_of else []), check=True)


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      '.md': 'text/markdown; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
                      '.html': 'text/html; charset=utf-8'}

    def __init__(self, *args, **kw):
        super().__init__(*args, directory=str(out), **kw)

    def do_GET(self):
        path, _, query = self.path.partition('?')
        kind, where = cf_rules.route(path)
        if kind == 'redirect':
            self.send_response(301)
            self.send_header('Location', where)
            self.end_headers()
            return
        if kind == 'block':  # like the CloudFront function: bare 404, no page
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if not (out / where.lstrip('/')).is_file():  # like CloudFront's error page: 404.html, status 404
            body = (out / '404.html').read_bytes()
            self.send_response(404)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self._link = cf_rules.md_canonical(where)
        self._ctype = cf_rules.content_type(where)
        self.path = where + ('?' + query if query else '')
        return super().do_GET()

    def guess_type(self, path):
        return getattr(self, '_ctype', None) or super().guess_type(path)

    def end_headers(self):
        if getattr(self, '_link', None):
            self.send_header('Link', self._link)
            self._link = None
        super().end_headers()


print(f'Serving {out} on http://127.0.0.1:{a.port}/', flush=True)
http.server.ThreadingHTTPServer(('127.0.0.1', a.port), H).serve_forever()
