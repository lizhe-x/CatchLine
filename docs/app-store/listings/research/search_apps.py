import sys, json, urllib.request, urllib.parse, time
country, lang = sys.argv[1], sys.argv[2]
for term in sys.argv[3:]:
    u = 'https://itunes.apple.com/search?' + urllib.parse.urlencode({'term': term, 'country': country, 'lang': lang, 'entity': 'software', 'limit': 12})
    d = json.load(urllib.request.urlopen(u, timeout=30))
    print(f'## {country} "{term}"')
    for r in d['results']:
        print(f"  {r['trackId']} | {r['trackName']} | ratings={r.get('userRatingCount',0)} | {r.get('primaryGenreName')}")
    time.sleep(1)
