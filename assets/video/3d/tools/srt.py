"""照 film.py 写出的时刻（<成片>.json）写字幕 docs/marketing/social/subs/<语言>.srt：开口前 0 秒、说完后留 0.35 秒，不压下一句。
    python3 -I 3d/tools/srt.py zh|es|en
旁白的字来自 narration.json；角色的话是原来字幕里那份（一句一条，\\n 是折行）。"""
import json, os, re, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); L = sys.argv[1]
SAY = {
    'en': {'M2': "We're moving the launch up from Friday to Wednesday,\nso all testing has to finish by Monday.", 'M3': 'Lin, can your team get the checkout tests done by then?',
           'L1': "Yes, understood. We'll finish by Monday.", 'R1': 'Hi there! Are you ready to order?', 'LF-es': '[In Spanish] Fish tacos, no cilantro,\nand sauce on the side.',
           'P1': '[iPhone] Fish tacos, no cilantro,\nand sauce on the side.', 'R2': 'You got it! No cilantro, sauce on the side.', 'L2': 'Thank you!'},
    'es': {'M2': 'Vamos a adelantar el lanzamiento del viernes al miércoles,\nasí que todas las pruebas tienen que terminar el lunes.', 'M3': 'Lin, ¿tu equipo puede terminar\nlas pruebas de pago para entonces?', 'L1': 'Sí, entendido. Terminamos el lunes.', 'R1': '¡Hola! ¿Ya quieren pedir?', 'LF-es': 'Tacos de pescado, sin cilantro\ny con la salsa aparte.', 'P1': '[El iPhone, en inglés] Tacos de pescado,\nsin cilantro y con la salsa aparte.', 'R2': '¡Claro! Sin cilantro y con la salsa aparte.', 'L2': '¡Gracias!'},
    'zh': {'M2': '我们把上线从周五提前到周三，\n所以所有测试必须在周一前完成。', 'M3': 'Lin，你们组能在那之前\n把结账的测试做完吗？', 'L1': '好，明白。我们周一前做完。', 'R1': '你好！可以点餐了吗？',
           'LF-zh': '鱼肉塔可，不要香菜，酱汁另外放。', 'P1': '【手机用英语读】鱼肉塔可，\n不要香菜，酱汁另外放。', 'R2': '没问题！不放香菜，酱汁另放。', 'L2': '谢谢！'}}[L]
d = json.load(open(os.path.join(ROOT, f'out/3d/narr/film-{L}.json'), encoding='utf-8'))
assert not d['placeholder'], '旁白还是占位'
def wrap(t):
    lim = 42 if L != 'zh' else 20
    if len(t) <= lim: return t
    cut = [m.end() for m in re.finditer(r'[？。]|[.?!,] ' if L == 'zh' else r'[.?!,] ', t) if m.end() < len(t)] or [m.end() for m in re.finditer(' ', t)]
    i = min(cut, key=lambda c: abs(c - len(t) / 2)); return t[:i].strip() + '\n' + t[i:].strip()
ts = lambda x: f'{int(x // 3600):02d}:{int(x // 60 % 60):02d}:{int(x % 60):02d},{round(x % 1 * 1000) % 1000:03d}'
r = d['rows']; out = os.path.join(ROOT, '../../docs/marketing/social/subs', {'en': 'en', 'es': 'es', 'zh': 'zh-Hans'}[L] + '.srt')
with open(out, 'w', encoding='utf-8') as f:
    for i, x in enumerate(r):
        e = min(x['end'] + .35, r[i + 1]['start'] - .05 if i + 1 < len(r) else d['total'])
        f.write(f"{i + 1}\n{ts(round(x['start'], 2))} --> {ts(round(e, 2))}\n{SAY.get(x['id']) or wrap(x['text'])}\n\n")
print(open(out, encoding='utf-8').read())
