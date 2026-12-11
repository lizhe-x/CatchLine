#!/usr/bin/env python3
"""Put a WeChat article (docs/marketing/wechat/drafts/*.md) into the Official Account's draft box.

It creates a DRAFT only. There is no publish call here on purpose: the owner previews the draft on a
phone and publishes it at mp.weixin.qq.com.

Usage (from anywhere):
  python3 -I wechat_draft.py <draft.md>                     check everything locally, send nothing
  python3 -I wechat_draft.py <draft.md> --send              upload the images and create the draft
  python3 -I wechat_draft.py <draft.md> --send --update ID  replace the draft with this media_id

Needs: AppSecret in SSM (/catchline/wechat-appsecret, AWS profile catchline) and this machine's public
address in the account's IP allowlist (error 40164 names the address WeChat saw). The AppSecret and the
access token are never printed. The stable_token endpoint is used so other systems on the account keep
their own token.

Front matter used: 标题, 摘要 (at most 120 characters), 作者 (16), 封面 (path from the draft), 封面方图
(x1,y1,x2,y2 of the square crop, 0 to 1).
"""
import argparse
import html
import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import md2wechat  # noqa: E402

APP_ID = 'wx97317fb0137294bc'  # Official Account 棱界财经 (not verified, so it can make drafts but not publish by API); not a secret
SECRET_NAME, AWS_PROFILE, AWS_REGION = '/catchline/wechat-appsecret', 'catchline', 'us-east-1'
API = 'https://api.weixin.qq.com/cgi-bin/'
HINTS = {
    40164: 'This address is not in the IP allowlist. Add the address named above.',
    40125: 'The AppSecret is wrong or was reset. Store the new one in SSM.',
    40001: 'The AppSecret does not match the AppID, or the token is no longer valid.',
    48001: 'The account has no permission for this call.',
}


class WeChatError(Exception):
    pass


def die(msg):
    sys.exit(f'ERROR: {msg}')


def call(path, body, content_type='application/json'):
    req = urllib.request.Request(API + path, data=body, headers={'Content-Type': content_type})
    name = path.split('?')[0]  # the rest holds the token
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            data = json.loads(res.read().decode('utf-8'))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise WeChatError(f'{name}: {type(e).__name__}') from None
    if data.get('errcode'):
        code = data['errcode']
        raise WeChatError(f'{name}: {code} {data.get("errmsg", "")}\n{HINTS.get(code, "")}')
    return data


def call_json(path, obj):
    # WeChat stores \\uXXXX escapes as literal text, so the characters are sent as they are.
    return call(path, json.dumps(obj, ensure_ascii=False).encode('utf-8'))


def upload(path, file):
    kind = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'}[file.suffix.lower()]
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="media"; filename="image{file.suffix.lower()}"\r\n'
            f'Content-Type: {kind}\r\n\r\n').encode() + file.read_bytes() + f'\r\n--{b}--\r\n'.encode()
    return call(path, body, f'multipart/form-data; boundary={b}')


def get_token():
    r = subprocess.run(['aws', 'ssm', 'get-parameter', '--profile', AWS_PROFILE, '--region', AWS_REGION,
                        '--name', SECRET_NAME, '--with-decryption', '--query', 'Parameter.Value',
                        '--output', 'text'], capture_output=True, text=True)
    if r.returncode:
        die(f'could not read {SECRET_NAME}: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "?"}')
    return call_json('stable_token', {'grant_type': 'client_credential', 'appid': APP_ID,
                                      'secret': r.stdout.strip()})['access_token']


def build(path):
    meta, body = md2wechat.split_front(path.read_text(encoding='utf-8'))
    title, blocks = md2wechat.convert(body)
    art = {'title': md2wechat.publish_title(meta.get('标题') or title),
           'digest': meta.get('摘要') or md2wechat.summary_of(blocks),
           'author': meta.get('作者', 'CatchLine 团队'),
           'content': ''.join(blocks)}
    base = path.parent
    images = {s: (base / html.unescape(s)).resolve() for s in re.findall(r'<img src="([^"]+)"', art['content'])}
    cover = (base / meta['封面']).resolve() if meta.get('封面') else None
    crop = [float(x) for x in meta['封面方图'].split(',')] if meta.get('封面方图') else None

    bad = []
    for key, limit in (('title', md2wechat.TITLE_MAX), ('digest', 120), ('author', 16)):
        if len(art[key]) > limit:
            bad.append(f'{key} has {len(art[key])} characters, the limit is {limit}')
    if len(art['content']) >= 20000:
        bad.append(f'content has {len(art["content"])} characters, it must stay under 20000')
    if cover is None:
        bad.append('no 封面 in the front matter')
    if crop and (len(crop) != 4 or not all(0 <= x <= 1 for x in crop)):
        bad.append('封面方图 must be four numbers from 0 to 1')
    for f in [*images.values(), *([cover] if cover else [])]:
        if not f.is_file():
            bad.append(f'missing image {f}')
        elif f.suffix.lower() not in ('.png', '.jpg', '.jpeg') or f.stat().st_size >= 1_000_000:
            bad.append(f'{f.name}: must be a PNG or JPEG under 1 MB')
    if bad:
        die('\n  '.join(['fix these first:', *bad]))
    return art, images, cover, crop


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('draft', type=pathlib.Path)
    ap.add_argument('--send', action='store_true', help='create the draft (default: check only)')
    ap.add_argument('--update', metavar='MEDIA_ID', help='replace this draft instead of creating one')
    a = ap.parse_args()
    if a.update and not a.send:
        die('--update needs --send')
    art, images, cover, crop = build(a.draft.resolve())
    print(f'title   {art["title"]} ({len(art["title"])})\ndigest  {art["digest"]} ({len(art["digest"])})\n'
          f'author  {art["author"]}\ncontent {len(art["content"])} characters, {len(images)} images, cover {cover.name}')
    if not a.send:
        print('Checked only, nothing sent. Add --send to create the draft.')
        return
    try:
        token = get_token()
        for src, f in images.items():
            url = upload(f'media/uploadimg?access_token={token}', f)['url']
            art['content'] = art['content'].replace(f'src="{src}"', f'src="{html.escape(url)}"')
        article = {'article_type': 'news', **art, 'content_source_url': md2wechat.APP_STORE_CN,
                   'thumb_media_id': upload(f'material/add_material?access_token={token}&type=image', cover)['media_id'],
                   'need_open_comment': 0, 'only_fans_can_comment': 0}
        if crop:
            full = {'ratio': '2.35_1', 'x1': '0', 'y1': '0', 'x2': '1', 'y2': '1'}
            square = dict(zip(('x1', 'y1', 'x2', 'y2'), (f'{x:g}' for x in crop)), ratio='1_1')
            article['cover_info'] = {'crop_percent_list': [full, square]}
        if a.update:
            call_json(f'draft/update?access_token={token}', {'media_id': a.update, 'index': 0, 'articles': article})
            print(f'Draft updated: {a.update}')
        else:
            print('Draft created:', call_json(f'draft/add?access_token={token}', {'articles': [article]})['media_id'])
        print('Preview and publish it at mp.weixin.qq.com (草稿箱).')
    except WeChatError as e:
        die(str(e))


if __name__ == '__main__':
    main()
