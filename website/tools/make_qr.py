"""Make the App Store QR codes the site shows to computer visitors (build_site.py get(): "scan with your iPhone camera").

Usage:  <python with segno> website/tools/make_qr.py
  segno is not in the standard library and not in the daily publish Lambda, so the codes are made here once and kept
  in the repo: website/static/qr/app-<en|zh|es>.svg. Each one encodes build_site.store_url(CT[lang] + 'qr'), the
  App Store link with its own campaign tag (ct=site-qr, site-zh-qr, site-es-qr), so App Store Connect counts the
  downloads that came from a scan.
  Every SVG starts with a comment naming the address it encodes; build_site.py reads it and stops when it differs
  from what store_url() gives now (say, after APP_STORE_PT or APP_ID changed): then run this again.
Black on white, no logo in the middle, the standard 4-module quiet zone. The site puts it on a white rounded card.
"""
import pathlib, sys

import segno

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_site as B  # noqa: E402  (same folder: store_url, CT, LANGS)

OUT = B.STATIC / 'qr'


def main():
    OUT.mkdir(exist_ok=True)
    for lang, _, folder, _ in B.LANGS:
        url = B.store_url(B.CT[lang] + 'qr')
        qr = segno.make(url, error='m', micro=False)
        path = OUT / f'app-{folder}.svg'
        qr.save(str(path), kind='svg', scale=1, border=4, dark='#000', light='#fff', xmldecl=False,
                omitsize=True, title=f'{B.NAME} on the App Store', nl=True)
        svg = path.read_text(encoding='utf-8')
        # The comment build_site.qr_src() checks. Comments may hold "&" as is (only "--" is not allowed).
        path.write_text(f'<!-- {B.QR_MARK} {url} -->\n' + svg, encoding='utf-8')
        print(f'{path.relative_to(B.REPO)}: version {qr.version}, {qr.error} error correction, {url}')


if __name__ == '__main__':
    main()
