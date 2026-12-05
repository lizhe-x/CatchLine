// catchlineapp.com viewer-response function (CloudFront function catchline-website-headers, runtime cloudfront-js-2.0).
// Taken from CouchShip's couchship-website-headers on 2026-12-05 (website-seo.md 3):
// every .md copy says which web page it belongs to, so search engines don't count it as a second page:
//   Link: <https://catchlineapp.com/guides/x>; rel="canonical"
// /x.md -> /x, /index.md -> /, /guides/index.md -> /guides/. Other responses pass through unchanged.
// The same rule lives in ../cf_rules.py (serve_site.py); change both.
function handler(event) {
  var res = event.response;
  var uri = event.request.uri;
  if (res.statusCode === 200 && uri.endsWith('.md')) {
    var page = uri.endsWith('/index.md') ? uri.slice(0, -'index.md'.length) : uri.slice(0, -'.md'.length);
    res.headers['link'] = { value: '<https://catchlineapp.com' + page + '>; rel="canonical"' };
  }
  return res;
}
