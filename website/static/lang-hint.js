/*
 * 「这页有简体中文版 ›」「Esta página está disponible en español ›」提示条（docs/marketing/website-seo.md 第 4 节；照 CouchShip 的同名脚本改）。
 * - 这个脚本不换页，只在顶上提示一行，点了才去那种语言的同一页。
 *   （只有英文首页「/」会自动跳一次，那段在 build_site.py 的 home_redirect()，也读这里记下的语言。）
 * - 想看哪种语言：先看这个访客换过的语言（存在浏览器里），没有再看浏览器语言。
 * - 只提示这页真有的语言版本：照 <head> 里的 <link rel="alternate" hreflang>，没翻的语言不会出现。
 * - 点了顶上的语言栏、页脚的语言、提示条，或者点 × 关掉，都算「选过语言」，记下来，下次照它提示。
 *   所以每页都加载这个脚本，只有英文的文章页也加载（那里不会出提示条，只记点击）。
 * - 只用 JavaScript 加，网页本身不带这行字，搜索引擎和 AI 读到的正文不变。
 */
(function () {
  if (window.__clLangHint) return;
  window.__clLangHint = 1;
  var KEY = 'catchline-lang';
  // 每种语言用它自己的话说（访客看得懂的那种）。
  var TEXT = {
    'en': ['This page is available in English', 'Close'],
    'zh-Hans': ['这页有简体中文版', '关闭'],
    'es': ['Esta página está disponible en español', 'Cerrar'] // AI translation, to be checked by a native speaker
  };

  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) { /* 隐私模式等存不了，就每次都按浏览器语言 */ } }

  // 浏览器语言 → 站上的语言代码。繁体中文（台湾、香港、澳门）不算简体中文，不提示。es-US、es-MX、es-419 等都算 es。
  function siteCode(tag) {
    tag = String(tag || '').toLowerCase();
    if (tag.indexOf('zh') === 0) return /hant|-tw|-hk|-mo/.test(tag) ? null : 'zh-Hans';
    var base = tag.split('-')[0];
    return TEXT[base] ? base : null;
  }

  function start() {
    var here = document.documentElement.getAttribute('lang');
    var alt = {};
    document.querySelectorAll('link[rel="alternate"][hreflang]').forEach(function (l) {
      var c = l.getAttribute('hreflang');
      if (c !== 'x-default') alt[c] = l.getAttribute('href');
    });

    // 访客点语言菜单里的哪种，就记下哪种
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[hreflang]');
      if (a && TEXT[a.getAttribute('hreflang')]) set(a.getAttribute('hreflang'));
    });

    var want = get();
    if (!want) {
      var list = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language];
      for (var i = 0; i < list.length && !want; i++) want = siteCode(list[i]);
    }
    if (!want || want === here || !alt[want] || !TEXT[want]) return;

    var t = TEXT[want];
    var bar = document.createElement('div');
    bar.className = 'cl-langhint';
    bar.setAttribute('data-nosnippet', '');
    bar.setAttribute('lang', want);
    bar.innerHTML = '<a hreflang="' + want + '"></a><button type="button"></button>';
    var link = bar.firstChild, close = bar.lastChild;
    link.href = new URL(alt[want], location.href).pathname + location.hash;
    link.textContent = t[0] + ' ›';
    close.setAttribute('aria-label', t[1]);
    close.textContent = '×';
    close.addEventListener('click', function () { set(here); bar.remove(); });

    var css = document.createElement('style');
    css.textContent = '.cl-langhint{position:relative;z-index:60;display:flex;align-items:center;justify-content:center;gap:12px;'
      + 'padding:9px 44px;background:#FFF3EE;border-bottom:1px solid #FFD9CC;font:15px/1.4 -apple-system,BlinkMacSystemFont,'
      + '"SF Pro Text","Helvetica Neue","PingFang SC","Hiragino Sans","Apple SD Gothic Neo","Segoe UI","Microsoft YaHei",sans-serif}'
      + '.cl-langhint a{color:#A8402A;text-decoration:none;font-weight:600}.cl-langhint a:hover{text-decoration:underline}'
      + '.cl-langhint button{position:absolute;right:8px;top:50%;transform:translateY(-50%);width:32px;height:32px;border:0;'
      + 'background:none;color:#4D6366;font-size:20px;line-height:1;cursor:pointer;border-radius:8px}'
      + '.cl-langhint button:hover{background:rgba(0,0,0,.05)}';
    document.head.appendChild(css);
    document.body.insertBefore(bar, document.body.firstChild);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
