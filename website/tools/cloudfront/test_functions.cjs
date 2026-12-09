// Checks the two CloudFront functions against every address rule, without touching AWS.
// Run: node website/tools/cloudfront/test_functions.cjs   (exit 1 on any failure)
// Before publishing, also run them in CloudFront's own test stage (README.md here): its runtime is a little different.
const fs = require('fs');
const path = require('path');
const load = (f) => new Function(fs.readFileSync(path.join(__dirname, f), 'utf8') + '\nreturn handler;')();
const rewrite = load('cf-rewrite.js');
const headers = load('cf-headers.js');

function req(uri, host = 'catchlineapp.com') {
  return rewrite({ request: { uri, headers: { host: { value: host } }, querystring: {} } });
}

// [address, expected: '301 <location>', '404' or 'serve <file>']
const cases = [
  ['/', 'serve /index.html'],
  ['/zh/', 'serve /zh/index.html'],
  ['/zh', '301 /zh/'],
  ['/features', 'serve /features.html'],
  ['/zh/pricing', 'serve /zh/pricing.html'],
  ['/es/', 'serve /es/index.html'],
  ['/es', '301 /es/'],
  ['/es/pricing', 'serve /es/pricing.html'],
  ['/es/pricing/', '301 /es/pricing'],
  ['/es/index.html', '301 /es/'],
  ['/es/website-privacy.html', '301 /es/website-privacy'],
  ['/es/llms.txt', 'serve /es/llms.txt'],
  ['/sitemap-es.xml', 'serve /sitemap-es.xml'],
  ['/espanol', 'serve /espanol.html'],
  ['/features/', '301 /features'],
  ['/download.html', '301 /download'],
  ['/guides/export-transcript', 'serve /guides/export-transcript.html'],
  ['/guides/export-transcript/', '301 /guides/export-transcript'],
  ['/guides/export-transcript//', '301 /guides/export-transcript'],
  ['/sitemap/', '301 /sitemap'],
  ['/guides', '301 /guides/'],
  ['/guides/', 'serve /guides/index.html'],
  ['/zh/guides', '301 /zh/guides/'],
  ['/zh/learn', '301 /zh/learn/'],
  ['/zh/learn/', 'serve /zh/learn/index.html'],
  ['/zh/learn/some-article', 'serve /zh/learn/some-article.html'],
  ['/zh/guides/troubleshooting', '301 /zh/guides/troubleshooting/'],
  ['/zh/articles', 'serve /zh/articles.html'],
  ['/zh/live-translation-app/', '301 /zh/live-translation-app'],
  ['/use-cases', '301 /use-cases/'],
  ['/compare', '301 /compare/'],
  ['/learn', '301 /learn/'],
  ['/glossary', '301 /glossary/'],
  ['/guides/troubleshooting', '301 /guides/troubleshooting/'],
  ['/guides/troubleshooting/', 'serve /guides/troubleshooting/index.html'],
  ['/guides/troubleshooting/no-captions/', '301 /guides/troubleshooting/no-captions'],
  ['/index.html', '301 /'],
  ['/zh/index.html', '301 /zh/'],
  ['/guides/index.html', '301 /guides/'],
  ['/404.html', 'serve /404.html'],
  ['/404', 'serve /404.html'],
  ['/guides/export-transcript.md', 'serve /guides/export-transcript.md'],
  ['/index.md', 'serve /index.md'],
  ['/sitemap.xml', 'serve /sitemap.xml'],
  ['/assets/site.css', 'serve /assets/site.css'],
  ['/share/og-en.png', 'serve /share/og-en.png'],
  ['/no-such-page', 'serve /no-such-page.html'],
  ['/llms.txt', 'serve /llms.txt'],
  // scanner block: bare 404 before S3; real pages whose names hold such words are still served
  ['/.env', '404'],
  ['/api/.env', '404'],
  ['/static../.env', '404'],
  ['/.git/config', '404'],
  ['/wp-admin/install.php', '404'],
  ['/wp-login.php', '404'],
  ['/info.php', '404'],
  ['/config.yml', '404'],
  ['/backup.sql', '404'],
  ['/cgi-bin/php', '404'],
  ['/vendor/phpunit/phpunit/src/Util/PHP/eval-stdin.php', '404'],
  ['/actuator/health', '404'],
  ['//blog/wp-includes/wlwmanifest.xml', '404'],
  ['/graphql', '404'],
  ['/.well-known/security.txt', 'serve /.well-known/security.txt'],
  ['/learn/api-keys-explained', 'serve /learn/api-keys-explained.html'],
  ['/glossary/console', 'serve /glossary/console.html'],
];
let fail = 0;
for (const [uri, want] of cases) {
  const r = req(uri);
  const got = r.statusCode === 404 ? '404' : r.statusCode ? `${r.statusCode} ${r.headers.location.value}` : `serve ${r.uri}`;
  if (got !== want) { fail++; console.log(`FAIL ${uri}: got ${got}, want ${want}`); }
}
{
  const r = req('/guides/export-transcript', 'www.catchlineapp.com');
  if (!(r.statusCode === 301 && r.headers.location.value === 'https://catchlineapp.com/guides/export-transcript')) {
    fail++; console.log('FAIL www redirect');
  }
}
// Baidu's ownership file: 200 with the code on both hosts, and only for that exact address
for (const host of ['www.catchlineapp.com', 'catchlineapp.com']) {
  const r = req('/baidu_verify_codeva-u315lzShgq.html', host);
  if (!(r.statusCode === 200 && r.body.data === 'd19cee248187c935c9a6cc511ff95192')) { fail++; console.log(`FAIL baidu file on ${host}`); }
}
if (req('/baidu_verify_other.html', 'www.catchlineapp.com').statusCode !== 301) { fail++; console.log('FAIL baidu: other address must redirect'); }
// viewer-response: Link header on .md only
const hcases = [
  ['/guides/export-transcript.md', 200, '<https://catchlineapp.com/guides/export-transcript>; rel="canonical"'],
  ['/index.md', 200, '<https://catchlineapp.com/>; rel="canonical"'],
  ['/zh/index.md', 200, '<https://catchlineapp.com/zh/>; rel="canonical"'],
  ['/guides/index.md', 200, '<https://catchlineapp.com/guides/>; rel="canonical"'],
  ['/zh/faq.md', 200, '<https://catchlineapp.com/zh/faq>; rel="canonical"'],
  ['/es/index.md', 200, '<https://catchlineapp.com/es/>; rel="canonical"'],
  ['/es/faq.md', 200, '<https://catchlineapp.com/es/faq>; rel="canonical"'],
  ['/guides/export-transcript.html', 200, undefined],
  ['/llms.txt', 200, undefined],
  ['/nope.md', 404, undefined],
];
for (const [uri, status, want] of hcases) {
  const res = headers({ request: { uri }, response: { statusCode: status, headers: {} } });
  const got = res.headers.link && res.headers.link.value;
  if (got !== want) { fail++; console.log(`FAIL header ${uri}: got ${got}, want ${want}`); }
}
console.log(fail ? `${fail} failed` : `all ${cases.length + 4 + hcases.length} passed`);
process.exit(fail ? 1 : 0);
