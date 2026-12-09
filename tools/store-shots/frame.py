#!/usr/bin/env python3
"""App Store screenshots: a headline (captions.json) above the real screen.

  tools/store-shots/frame.py [zh-Hans en]

Reads run.sh's PNGs, writes 1320 x 2868 PNGs without transparency to
/Volumes/zheli/devtools/store-shots/final/<lang>/<n>-<shot>.png plus
final/<lang>.png, all of them side by side. Needs Google Chrome and ffmpeg.
"""
import html, json, os, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path('/Volumes/zheli/devtools/store-shots')
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
W, H = 1320, 2868

# Colors from the website (website/static/site.css), which come from the icon.
PAGE = '''<!doctype html><html lang="{lang}"><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0 }}
body {{ width: {W}px; height: {H}px; overflow: hidden; color: #fff; text-align: center;
  background: linear-gradient(170deg, #1F4A4E, #123236 55%, #0c2427);
  font-family: -apple-system, "SF Pro Display", "PingFang SC", sans-serif }}
.text {{ height: 500px; padding: 50px 50px 0; display: flex; flex-direction: column; justify-content: center }}
h1 {{ font-size: {size}px; line-height: 1.12; font-weight: 700; letter-spacing: {spacing} }}
p {{ margin-top: 30px; font-size: 50px; line-height: 1.3; color: #FFD27A; font-weight: 500 }}
.phone {{ width: 1084px; margin: 0 auto; padding: 18px; border-radius: 150px; background: #05090a;
  box-shadow: 0 0 0 3px #4d6366, 0 40px 120px rgba(0,0,0,.5) }}
.phone img {{ display: block; width: 100%; border-radius: 132px }}
</style><div class="text"><h1>{title}</h1><p>{sub}</p></div>
<div class="phone"><img src="{src}"></div></html>'''


def main():
    captions = json.loads((HERE / 'captions.json').read_text())
    for lang in sys.argv[1:] or ['zh-Hans', 'en']:
        dest = OUT / 'final' / lang
        dest.mkdir(parents=True, exist_ok=True)
        for old in dest.glob('*.png'):
            old.unlink()
        made = []
        for n, c in enumerate(captions[lang], 1):
            src = OUT / lang / f"{c['shot']}.png"
            if not src.exists():
                sys.exit(f'missing {src}: run tools/store-shots/run.sh first')
            zh = lang.startswith('zh')
            page = PAGE.format(lang=lang, W=W, H=H, size=124 if zh else 98, spacing='0' if zh else '-.02em',
                               title=html.escape(c['title']), sub=html.escape(c['sub']), src=src.as_uri())
            target = dest / f"{n}-{c['shot']}.png"
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                f = pathlib.Path(tmp) / 'page.html'
                f.write_text(page)
                subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                                '--allow-file-access-from-files', '--force-device-scale-factor=1',
                                f'--user-data-dir={tmp}/profile', f'--window-size={W},{H}',
                                f'--screenshot={tmp}/shot.png', f.as_uri()], check=True, capture_output=True)
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/shot.png',
                                '-vf', f'crop={W}:{H}:0:0', '-pix_fmt', 'rgb24', str(target)], check=True)
            made.append(target)
            print(target)
        inputs = [a for t in made for a in ('-i', str(t))]
        scaled = ''.join(f'[{i}]scale=-2:1100,pad=iw+30:ih:15:0:white[s{i}];' for i in range(len(made)))
        joined = ''.join(f'[s{i}]' for i in range(len(made)))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex',
                        f'{scaled}{joined}hstack={len(made)}', '-frames:v', '1',
                        str(OUT / 'final' / f'{lang}.png')], check=True)


main()
