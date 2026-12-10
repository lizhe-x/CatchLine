#!/Users/zheli/.appstoreconnect/venv/bin/python
"""Replace the App Store screenshots of a version that hasn't been submitted.

  tools/store-shots/upload.py 2.0.2            # shows what it would do
  tools/store-shots/upload.py 2.0.2 --apply    # uploads (owner approved the set)

Uploads the approved PNGs (DIR below) for en-US and zh-Hans in file name order,
waits until Apple has processed them, and only then deletes the old ones of
that version. Refuses a version that can't be edited. Doesn't submit anything.
"""
import hashlib, json, pathlib, subprocess, sys, time
import requests

APP = '6821463028'
DIR = pathlib.Path('/Volumes/zheli/devtools/store-shots/approved-2026-12-09')
LOCALES = {'en-US': 'en', 'zh-Hans': 'zh-Hans'}
DISPLAY = 'APP_IPHONE_67'  # Apple's name for the 6.7 / 6.9-inch slot
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
ASC = pathlib.Path.home() / '.appstoreconnect/asc'


def asc(path, method='GET', body=None):
    args = [str(ASC), path, method] + ([json.dumps(body)] if body else [])
    out = subprocess.run(args, capture_output=True, text=True, check=True).stdout
    status, _, text = out.partition('\n')
    if not status.startswith('2'):
        sys.exit(f'{method} {path}: {out}')
    return json.loads(text) if text.strip() else {}


def upload(set_id, file):
    data = file.read_bytes()
    shot = asc('/v1/appScreenshots', 'POST', {'data': {
        'type': 'appScreenshots', 'attributes': {'fileName': file.name, 'fileSize': len(data)},
        'relationships': {'appScreenshotSet': {'data': {'type': 'appScreenshotSets', 'id': set_id}}}}})['data']
    for op in shot['attributes']['uploadOperations']:
        r = requests.request(op['method'], op['url'], headers={h['name']: h['value'] for h in op['requestHeaders']},
                             data=data[op['offset']:op['offset'] + op['length']])
        r.raise_for_status()
    asc(f"/v1/appScreenshots/{shot['id']}", 'PATCH', {'data': {
        'type': 'appScreenshots', 'id': shot['id'],
        'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
    for _ in range(60):
        state = asc(f"/v1/appScreenshots/{shot['id']}")['data']['attributes']['assetDeliveryState']
        if state['state'] == 'COMPLETE':
            return shot['id']
        if state['state'] == 'FAILED':
            sys.exit(f'{file.name}: {state}')
        time.sleep(3)
    sys.exit(f'{file.name}: Apple is still processing it; the old screenshots are untouched')


def main():
    args = [a for a in sys.argv[1:] if a != '--apply']
    if len(args) != 1:
        sys.exit(__doc__)
    apply = '--apply' in sys.argv
    found = asc(f'/v1/apps/{APP}/appStoreVersions?filter[versionString]={args[0]}&filter[platform]=IOS')['data']
    if not found:
        sys.exit(f'App Store Connect has no version {args[0]} yet')
    state = found[0]['attributes']['appVersionState']
    if state not in EDITABLE:
        sys.exit(f'{args[0]} is {state}: its screenshots can\'t be changed')
    localizations = {l['attributes']['locale']: l['id'] for l in
                     asc(f"/v1/appStoreVersions/{found[0]['id']}/appStoreVersionLocalizations")['data']}
    for locale, folder in LOCALES.items():
        files = sorted((DIR / folder).glob('*.png'))
        if not files or locale not in localizations:
            sys.exit(f'{locale}: no files in {DIR / folder}, or the version has no such language')
        sets = asc(f'/v1/appStoreVersionLocalizations/{localizations[locale]}/appScreenshotSets')['data']
        mine = next((s for s in sets if s['attributes']['screenshotDisplayType'] == DISPLAY), None)
        old = asc(f"/v1/appScreenshotSets/{mine['id']}/appScreenshots")['data'] if mine else []
        if len(old) + len(files) > 10:
            sys.exit(f'{locale}: {len(old)} already there; Apple allows 10')
        print(locale, 'remove:', [o['attributes']['fileName'] for o in old], 'add:', [f.name for f in files])
        if not apply:
            continue
        set_id = mine['id'] if mine else asc('/v1/appScreenshotSets', 'POST', {'data': {
            'type': 'appScreenshotSets', 'attributes': {'screenshotDisplayType': DISPLAY},
            'relationships': {'appStoreVersionLocalization': {
                'data': {'type': 'appStoreVersionLocalizations', 'id': localizations[locale]}}}}})['data']['id']
        new = [upload(set_id, f) for f in files]
        for o in old:
            asc(f"/v1/appScreenshots/{o['id']}", 'DELETE')
        asc(f'/v1/appScreenshotSets/{set_id}/relationships/appScreenshots', 'PATCH',
            {'data': [{'type': 'appScreenshots', 'id': i} for i in new]})
        print(locale, 'done')
    if not apply:
        print('Nothing changed. Add --apply to upload.')


main()
