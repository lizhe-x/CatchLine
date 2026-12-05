// catchlineapp.com viewer-request function (CloudFront function catchline-website-rewrite, runtime cloudfront-js-2.0).
// Taken from CouchShip's couchship-website-rewrite v4 on 2026-12-05 and cut down to what catchlineapp.com needs:
//   - www.catchlineapp.com -> https://catchlineapp.com (301, path kept);
//   - clean URLs: /x -> /x.html, /x/ -> /x/index.html; files with an extension are served as they are;
//   - .html addresses go to the clean address (/x.html -> /x, /index.html -> /, /guides/index.html -> /guides/);
//     /404.html stays (CloudFront's error page);
//   - only the home pages (/, /zh/, /es/) and section homes end in a slash: /zh, /es and /guides get one added, every other
//     address with a trailing slash loses it (/guides/x/ -> /guides/x);
//   - requests only scanners make get a bare 404 here, before S3 (.env, .git, wp-admin, .php and the like).
//     Matched on the address's shape, never on a word inside a page name and never on the user agent: real AI
//     crawlers must get in (website-seo.md 3).
// Query strings are dropped on redirects.
// The same rules live in ../cf_rules.py (serve_site.py, audit_site.py); change all.
// Test: node website/tools/cloudfront/test_functions.cjs
var LANG = '(?:/zh|/es)?';
var SECTION = new RegExp('^' + LANG + '/(?:use-cases|guides|guides/troubleshooting|compare|learn|glossary)$');
var HOME = new RegExp('^' + LANG + '$');            // '', '/zh' or '/es' (the slash is added below)
var SCAN_DOT = /\/\.(?!well-known\/)|\.\./;
var SCAN_EXT = /\.(?:php\d?|phtml|aspx?|jsp|cgi|env|ini|ya?ml|sql|bak|old|orig|save|swp|log|conf|cfg|tfstate|zip|tar|gz|tgz|rar|7z|sh|exe|pem|key|axd|action)$/i;
var SCAN_TOP = /^\/(?:api|graphql|gql|wordpress|cgi-bin|phpmyadmin|pma|vendor|actuator|_profiler|server-status|webui|telescope|console|solr|boaform|hudson|jenkins|manager)(?:\/|$)/i;
var SCAN_WP = /(?:^|\/)wp-(?:admin|content|includes|json|login)(?:\/|$|\.)/i;

function notFound() {
  return { statusCode: 404, statusDescription: 'Not Found' };
}

function redirect(to) {
  return { statusCode: 301, statusDescription: 'Moved Permanently', headers: { location: { value: to } } };
}

function handler(event) {
  var req = event.request;
  var host = req.headers.host && req.headers.host.value;
  if (host === 'www.catchlineapp.com') { return redirect('https://catchlineapp.com' + req.uri); }
  var uri = req.uri;
  if (SCAN_DOT.test(uri) || SCAN_EXT.test(uri) || SCAN_TOP.test(uri) || SCAN_WP.test(uri)) { return notFound(); }
  if (uri.indexOf('/.well-known/') === 0) { return req; }
  if (uri.endsWith('.html') && uri !== '/404.html') {
    return redirect(uri.endsWith('/index.html') ? uri.slice(0, -'index.html'.length) : uri.slice(0, -'.html'.length));
  }
  if (uri !== '' && (HOME.test(uri) || SECTION.test(uri))) { return redirect(uri + '/'); }
  if (uri.length > 1 && uri.endsWith('/')) {
    var bare = uri.replace(/\/+$/, '');
    if (bare !== '' && !HOME.test(bare) && !SECTION.test(bare)) { return redirect(bare); }
  }
  if (uri.endsWith('/')) { req.uri = uri + 'index.html'; }
  else if (uri.lastIndexOf('.') < uri.lastIndexOf('/') + 1) { req.uri = uri + '.html'; }
  return req;
}
