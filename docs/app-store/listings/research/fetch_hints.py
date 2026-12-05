import sys, json, re, urllib.request, urllib.parse, html, time, os
SF = {'us-es':'143441-28,29','mx':'143468-28,29','es':'143454-8,29','br':'143503-15,29','jp':'143462-9,29','kr':'143466-13,29','fr':'143442-3,29','de':'143443-4,29','us':'143441-1,29'}
def hints(sf, term):
    u='https://search.itunes.apple.com/WebObjects/MZSearchHints.woa/wa/hints?clientApplication=Software&term='+urllib.parse.quote(term)
    r=urllib.request.Request(u,headers={'X-Apple-Store-Front':SF[sf],'User-Agent':'Mozilla/5.0'})
    t=urllib.request.urlopen(r,timeout=20).read().decode()
    s=[html.unescape(x) for x in re.findall(r'<string>([^<]*)</string>',t)]
    return [x for x in s if not x.startswith('http') and x!='Suggestions']
sf=sys.argv[1]
path=os.path.join(os.path.dirname(__file__),f'hints_{sf}.json')
out=json.load(open(path)) if os.path.exists(path) else {}
for term in sys.argv[2:]:
    try: out[term]=hints(sf,term)
    except Exception as e: out[term]=['ERR '+str(e)]
    print(term,'->',' / '.join(out[term]),flush=True); time.sleep(0.3)
json.dump(out,open(path,'w'),ensure_ascii=False,indent=1)
