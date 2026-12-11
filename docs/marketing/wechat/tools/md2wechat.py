#!/usr/bin/env python3
"""Turn a WeChat draft (Markdown, docs/marketing/wechat/drafts/) into a page you can copy into the
WeChat Official Account editor (mp.weixin.qq.com) with its formatting intact.

The editor keeps inline styles from pasted rich text but drops <style> blocks and classes, so every
element here carries its own style. Links in an article body can't be tapped in WeChat, so a link is
shown as its text followed by the address in grey.

Usage:
  python3 -I docs/marketing/wechat/tools/md2wechat.py docs/marketing/wechat/drafts/*.md
Writes docs/marketing/wechat/ready/<same name>.html. Open it in a browser, check the title and summary
at the top, then select everything inside the dashed box, copy, and paste into the editor.

The front matter (between the --- lines) is never copied, so its internal notes stay out of the article.
The publish title gets a "CatchLine｜" prefix when the draft title lacks the name (2026-12-05: articles go
out on the DeskFox account, so the title carries the product name for WeChat search and Yuanbao).
"""
import html
import pathlib
import re
import sys

# China mainland App Store page (live since 2026-11-15). appstore-cn-qr.png encodes the same URL.
APP_STORE_CN = 'https://apps.apple.com/cn/app/catchline/id6821463028'

TITLE_MAX = 32

S = {
    'p': 'margin:0 0 1em;font-size:16px;line-height:1.8;color:#222;',
    'h2': 'margin:1.6em 0 .8em;font-size:19px;font-weight:bold;color:#1f4b4f;line-height:1.5;',
    'h3': 'margin:1.4em 0 .6em;font-size:17px;font-weight:bold;color:#1f4b4f;line-height:1.5;',
    'ul': 'margin:0 0 1em;padding-left:1.4em;font-size:16px;line-height:1.8;color:#222;',
    'li': 'margin:.3em 0;',
    'quote': 'margin:0 0 1em;padding:.6em 1em;border-left:3px solid #e07a5f;background:#fbf4f1;'
             'font-size:15px;line-height:1.8;color:#444;',
    'hr': 'border:none;border-top:1px solid #ddd;margin:1.6em 0;',
    'table': 'border-collapse:collapse;width:100%;margin:0 0 1em;font-size:14px;line-height:1.6;',
    'th': 'border:1px solid #ccc;padding:6px 8px;background:#f2f6f6;text-align:left;font-weight:bold;',
    'td': 'border:1px solid #ccc;padding:6px 8px;vertical-align:top;',
    'fig': 'margin:1.4em 0;text-align:center;',
    'img': 'width:100%;height:auto;border-radius:8px;',
    'cap': 'margin:.5em 0 0;font-size:13px;line-height:1.6;color:#888;text-align:center;',
    'url': 'color:#888;font-size:13px;word-break:break-all;',
}


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
               lambda m: f'{m.group(1)}<span style="{S["url"]}">（{m.group(2)}）</span>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)', r'<em>\1</em>', s)
    s = re.sub(r'`([^`]+)`', r'\1', s)
    return s


def split_front(text):
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def convert(body):
    out, lines, i = [], body.splitlines(), 0
    title = ''
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith('# '):
            title = line[2:].strip()  # the editor has its own title field
            i += 1
            continue
        if line.startswith('### '):
            out.append(f'<h3 style="{S["h3"]}">{inline(line[4:].strip())}</h3>')
            i += 1
            continue
        if line.startswith('## '):
            out.append(f'<h2 style="{S["h2"]}">{inline(line[3:].strip())}</h2>')
            i += 1
            continue
        m_img = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)\s*$', line)
        if m_img:
            alt, src = html.escape(m_img.group(1)), html.escape(m_img.group(2))
            out.append(f'<section style="{S["fig"]}"><img src="{src}" alt="{alt}" style="{S["img"]}">'
                       + (f'<p style="{S["cap"]}">{alt}</p>' if alt else '') + '</section>')
            i += 1
            continue
        if re.match(r'^-{3,}\s*$', line):
            out.append(f'<hr style="{S["hr"]}">')
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{3,}:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            head, rest = rows[0], rows[1:]
            t = [f'<table style="{S["table"]}"><tr>'
                 + ''.join(f'<th style="{S["th"]}">{inline(c)}</th>' for c in head) + '</tr>']
            for r in rest:
                t.append('<tr>' + ''.join(f'<td style="{S["td"]}">{inline(c)}</td>' for c in r) + '</tr>')
            out.append(''.join(t) + '</table>')
            continue
        if line.startswith('>'):
            buf = []
            while i < len(lines) and lines[i].startswith('>'):
                buf.append(lines[i].lstrip('>').strip())
                i += 1
            out.append(f'<p style="{S["quote"]}">' + '<br>'.join(inline(b) for b in buf if b) + '</p>')
            continue
        m_ul, m_ol = re.match(r'^\s*[-*] (.*)', line), re.match(r'^\s*\d+\. (.*)', line)
        if m_ul or m_ol:
            tag, rx = ('ul', r'^\s*[-*] (.*)') if m_ul else ('ol', r'^\s*\d+\. (.*)')
            items = []
            while i < len(lines) and re.match(rx, lines[i]):
                items.append(re.match(rx, lines[i]).group(1))
                i += 1
            out.append(f'<{tag} style="{S["ul"]}">'
                       + ''.join(f'<li style="{S["li"]}">{inline(x)}</li>' for x in items) + f'</{tag}>')
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#|>|!\[|\||\s*[-*] |\s*\d+\. |-{3,}\s*$)', lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append(f'<p style="{S["p"]}">{inline(" ".join(buf))}</p>')
    return title, out


def summary_of(blocks):
    for b in blocks:
        if b.startswith('<p style="' + S['p']):
            text = html.unescape(re.sub(r'<[^>]+>', '', b))
            if len(text) <= 120:
                return text
            cut = max(text.rfind(c, 0, 120) for c in '。！？；')  # the digest field takes 120 characters
            return text[:cut + 1] if cut > 20 else text[:119] + '…'
    return ''


def publish_title(title):
    """WeChat's draft API takes at most 32 characters, the CatchLine prefix included."""
    pub = title if 'CatchLine' in title else f'CatchLine｜{title}'
    if len(pub) > TITLE_MAX:
        print(f'WARNING: title is {len(pub)} characters, the limit is {TITLE_MAX}: {pub}', file=sys.stderr)
    return pub


def main(paths):
    ready = pathlib.Path(__file__).resolve().parent.parent / 'ready'
    ready.mkdir(exist_ok=True)
    for p in map(pathlib.Path, paths):
        meta, body = split_front(p.read_text(encoding='utf-8'))
        title, blocks = convert(body)
        title = meta.get('标题') or title
        pub = publish_title(title)
        summ = meta.get('摘要') or summary_of(blocks)
        page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(pub)}</title></head>
<body style="margin:0;background:#f4f4f4;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;">
<div style="max-width:680px;margin:0 auto;padding:16px;">
<div style="background:#fff8e6;border:1px solid #f0d48a;border-radius:8px;padding:12px 14px;margin-bottom:14px;font-size:14px;line-height:1.7;color:#5a4a1a;">
<b>公众号标题</b>（填进编辑器的标题栏）：{html.escape(pub)}<br>
<b>摘要</b>（填进摘要栏，可改短）：{html.escape(summ)}<br>
<b>阅读原文</b>（填进「原文链接」，发表后不能补）：{APP_STORE_CN}<br>
<b>二维码</b>：粘贴正文后，在「长按识别下面的二维码」那段下面，用编辑器的「图片」插入 <code>docs/marketing/wechat/appstore-cn-qr.png</code>（扫出来就是上面这个链接）。<br>
用法：选中下面虚线框里的全部内容，复制，粘贴到公众号编辑器正文。上面这块不要复制。
</div>
<section style="background:#fff;border:2px dashed #bbb;border-radius:8px;padding:20px 18px;">
{chr(10).join(blocks)}
</section>
</div></body></html>
"""
        dest = ready / (p.stem + '.html')
        dest.write_text(page, encoding='utf-8')
        print(f'{dest}  title: {pub}')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
