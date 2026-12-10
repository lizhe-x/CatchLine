"""用 Amazon Polly 合成示范语音（剧本第五版 2.1、第 4 节；没改的照第四版 3.1、第 10 节），录制日在 Mac 上放，iPhone 上的 App 听。

第五版的文件（放在 assets/video/voice/）：
  M.wav     开会：M2 M3（Priya，Kiara en-IN）→ L1（Lin，Jasmine en-SG）。M1、M4 不进 WAV（缓存还在，要恢复不花钱）。所有语言共用
  F-zh.wav  餐厅·面对面（中文版）：R1（Sam，Danielle en-US）→ LF-zh（Lin 说中文，LIN_NATIVE['zh']）→ R2（Sam）
  F-es.wav  餐厅·面对面（西语版、英语字版共用）：同上，LF 换成 LF-es（Lin 说西语，LIN_NATIVE['es']）
  P1.wav    手机读出来的那句（PHONE_VOICE，不加速，加一点手机喇叭的音色）。**只给成片音轨用，录制日不放**（录制日是真手机在读）
B 版（第五版 2.5）另出，都只给成片音轨和 B 版的镜头用，录制日不放：
  F-zh-b.wav、F-es-b.wav  同 F-zh、F-es，再加 Lin 在 r_reply 里说的「Thank you!」（L2，Jasmine，1.25 倍），从 B_THANKS 秒开口
                          （= 3d/timeline.json 餐厅的 pull + 0.9 + THANKS_AFTER，r_reply 开始后 THANKS_AFTER 秒）。r_reply 的 B 版拿它动 Lin 的嘴
  N-zh.wav、N-es.wav、N-en.wav  旁白（中文、英语 8 句，在 narration.json；西语 5 句），一句接一句（NARRATOR：中文 Wei（Soniox）、西语 Mia、英语 Ruth；有 generative 用 generative，
                          没有用 neural）。旁白**不加速**（不是示范语音，照正常语速）。B 版拼片时按 json 的起止把每句剪出来，摆到片子的秒上
F 的两个文件按绝对时刻摆（FILES 里的 at）：R1 从 1.9 秒开口；LF 固定格 6.0～9.0（不管哪种语言都从 6.0 开始，超过 3.0 秒就报错，
短了后面补静音）；R2 从 14.4 秒开口。所以两个文件只有 LF 那一格的声音不同，其余逐毫秒相同，R2 的开口、镜头的切点所有语言一样。
F-xx.json 里另写上负责人要动手的四个时刻 tap_mode、tap_listen、hold_down、hold_up（tools/cue.py 读它们倒数），
和手机开始读、读完的估计 speak_start、speak_end（实录出来以后以实录为准）。

每个文件旁边再出：
  <名字>.json                每句起止秒数，每句带 who（priya / sam / lin / phone）和 voice
  <名字>.envelope.json       整条的音量曲线（tools/envelope.py）
  <名字>.envelope-<who>.json 只有这个人的句子的音量曲线（只拿这个人的声音归一化，别人说话时全是 0）：谁的嘴跟谁的声音动
另外把 .json 汇总成 voice/notes.md（语速按人分开量）。

怎么出 1.25 倍（负责人定的，不改）：Polly 按正常语速合成（不用 SSML 调语速），再用 ffmpeg 的 atempo=1.25 加快。只用这一种办法。
P1 例外：它是手机读的，不是示范语音，不加速（第五版 2.1）。
做法：每句单独合成（generative 的 PCM 最高只有 16 kHz，所以要 ogg_vorbis 24 kHz 再用 ffmpeg 解开），剪掉每句前后的空白，
加快，再拼起来。M 照旧：开头、结尾各 0.5 秒，句间默认 0.7 秒，L1 前面 3.5 秒。成品：24 kHz、单声道、16 位 PCM 的 WAV。

引擎：Priya、Sam、Lin 说英语都是 generative。Lin 说中文、西语和手机的声音：先问 Polly 这个声音有没有 generative，有就用，
没有就用 neural（仍是 Polly、同样的商用条款，第五版第 5 节第 2 问）。用了哪个写进 json。

Polly 原样返回的每句音频缓存在 assets/video/out/tts-cache/（out/ 不进 git），按声音 + 引擎 + 格式 + 原文的哈希命名，
重跑不再花钱。要重新合成某句就删掉对应的缓存文件。

用法：python3 assets/video/tools/tts.py                    全部出
      python3 assets/video/tools/tts.py --only F-zh        只出一个
      python3 assets/video/tools/tts.py --dry-run          只列计划和要发给 Polly 的字符数，不连 AWS
      python3 assets/video/tools/tts.py --placeholder      AWS 登录不了时：缓存里没有的句子用**静音**占位（按 EST 估的长度），
                                                           时刻照样排、json 照样写（标 placeholder），嘴按编出来的音量曲线动。
                                                           只给小样对时间用，不能拿去录制日放、不能进成片。登录以后不带它重跑一遍就换成真声音。
要 aws 命令行（profile catchline，SSO 登录：aws sso login --profile catchline）和 ffmpeg。不打印、不写任何密钥。
"""
import argparse, array, hashlib, json, math, os, shutil, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))          # assets/video
VOICE_DIR = os.path.join(ROOT, 'voice')
CACHE_DIR = os.path.join(ROOT, 'out', 'tts-cache')
sys.path.insert(0, HERE)
from envelope import envelope  # noqa: E402

LIN_VOICE = 'Jasmine'            # Lin 说英语：Jasmine（en-SG，generative），2026-12-05 负责人定的（第四版 3.2）
LIN_NATIVE = {'zh': ('Zhiyu', 'cmn-CN'), 'es': ('Lupe', 'es-US')}   # Lin 说自己的语言（第五版第 5 节第 2 问：Zhiyu、Lupe）
PHONE_VOICE = ('Matthew', 'en-US')                                   # 手机读出来的那句（同上：男声，一听就是机器在读）
PHONE_FILTER = 'highpass=f=280,lowpass=f=6500'                       # 一点手机喇叭的音色（只削掉低频和最高频，不做怪声）
# 旁白。和片子里别的声音分开：中文 Wei（Soniox，负责人 2026-12-10 听样音选的；Polly 的普通话只有 Zhiyu，Lin 在用），西语 Mia（es-MX），英语 Ruth（en-US）
NARRATOR = {'zh': ('Wei', 'zh'), 'es': ('Mia', 'es-MX'), 'en': ('Ruth', 'en-US')}

# Soniox 语音合成（条款核对见 docs/marketing/video/script-v5.md 第 6 节）。密钥从 AWS 参数仓库现取，只在内存里，不打印、不落盘
SONIOX = {'Wei'}
SONIOX_MODEL, SONIOX_URL, SONIOX_KEY_PARAM = 'tts-rt-v2', 'https://tts-rt.soniox.com/tts', '/catchline/soniox-api-key'

# ---- 台词：只在这一处写（剧本第五版 2.1，一字不改）。所有语言版本 M3 都叫 Lin。----
LINES = {
    'M1': 'Okay, quick update on Atlas before we run out of time.',          # 第五版不进 WAV（缓存留着）
    'M2': "We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday.",
    'M3': 'Lin, can your team get the checkout tests done by then?',
    'L1': "Yes, understood. We'll finish by Monday.",
    'M4': "If that's too tight, tell me today and we'll shift things around.",   # 第五版不进 WAV（缓存留着）
    'R1': 'Hi there! Are you ready to order?',
    'LF-zh': '鱼肉塔可，不要香菜，酱汁另外放。',
    'LF-es': 'Tacos de pescado, sin cilantro y con la salsa aparte.',
    'R2': 'You got it! No cilantro, sauce on the side.',
    'P1': 'Fish tacos, no cilantro, and sauce on the side.',                 # 预期译文，以 App 实际输出为准
    'L2': 'Thank you!',                                                      # B 版 r_reply：Lin 自己说（第五版 2.5）
    # 旁白：中文、英语读 narration.json（2026-12-10 定稿，8 句）；西语还是第五版的 5 句，等母语者
    'N1-es': 'Abre CatchLine y elige qué quieres hacer.',
    'N2-es': 'Para hablar con alguien frente a ti, cambia a Cara a cara.',
    'N3-es': 'Cada uno habla su idioma. La otra persona no toca tu teléfono.',
    'N4-es': '60 idiomas, sin elegir antes.',
    'N5-es': 'CatchLine. Catch every line.',
}
NARRATION = json.load(open(os.path.join(ROOT, 'narration.json'), encoding='utf-8'))
LINES.update({f"{x['id']}-{l}": x['text'] for l in ('zh', 'en') for x in NARRATION[l]['lines']})
N_IDS = {l: [f'N{i}' for i in range(1, 9 if l in NARRATION else 6)] for l in ('zh', 'es', 'en')}
# 占位（--placeholder）时没合成的句子按多长算（秒，加快以后；剧本第五版 2.1 的估计）
EST = {'M2': 3.8, 'M3': 2.5, 'L1': 2.2, 'R1': 1.7, 'LF-zh': 2.8, 'LF-es': 2.8, 'R2': 2.0, 'P1': 3.1, 'L2': .6}
EST.update({k: len(v) / (5 if k.endswith('zh') else 17.5) for k, v in LINES.items() if k.startswith('N')})
WHO = {'M': 'priya', 'R': 'sam', 'L': 'lin', 'P': 'phone', 'N': 'narrator'}   # 编号开头 → 谁说的


def voice_of(lid):
    """(Polly 声音, 语言代码, 要不要先试 generative)"""
    if lid.startswith('LF-'):
        v, lang = LIN_NATIVE[lid[3:]]; return v, lang, 'try'
    if lid == 'P1':
        return PHONE_VOICE[0], PHONE_VOICE[1], 'try'
    if lid.startswith('N'):
        v, lang = NARRATOR[lid.split('-')[1]]; return v, lang, 'soniox' if v in SONIOX else 'try'
    return {'priya': ('Kiara', 'en-IN'), 'sam': ('Danielle', 'en-US'), 'lin': (LIN_VOICE, 'en-SG')}[WHO[lid[0]]] + ('generative',)


def who_of(lid):
    return WHO[lid[0]]


# 文件名、怎么摆、用在哪。seq：按停顿一句接一句；abs：每句从固定的秒数开口（('LF-zh', 6.0, 3.0) = 6.0 开口，最长 3.0 秒）
F_CUES = {'tap_mode': .3, 'tap_listen': 1.2, 'hold_down': 5.8, 'hold_up': 9.2}      # 负责人动手的时刻（第五版 2.3），tools/cue.py 用
SPEAK_START = 10.5                                                                   # 手机开始读（估计，松手 1.3 秒后；实录为准）
SPEAK_LATE = 13.9                                                                    # 手机读完晚于这个，R2 就要往后挪（第五版 2.1）
FILES = [
    ('M', 'seq', ['M2', 'M3', 'L1'], '开会（所有语言共用）'),
    ('F-zh', 'abs', [('R1', 1.9), ('LF-zh', 6.0, 3.0), ('R2', 14.4)], '餐厅·面对面，中文版（Lin 说中文）'),
    ('F-es', 'abs', [('R1', 1.9), ('LF-es', 6.0, 3.0), ('R2', 14.4)], '餐厅·面对面，西语版和英语字版（Lin 说西语）'),
    ('P1', 'seq', ['P1'], '手机读出来的那句：只给成片音轨用，录制日不放（真手机在读）'),
]
THANKS_AFTER = .5                # B 版：r_reply 开始后几秒 Lin 说「Thank you!」（她先笑着点头，Sam 合上本子）
def _b_thanks():
    tl = json.load(open(os.path.join(ROOT, '3d', 'timeline.json'), encoding='utf-8'))['restaurant']
    return round(tl['pull'] + .9 + THANKS_AFTER, 3)              # r_reply 第 0 秒 = PULL + 0.9（bl/dine.py 的 REPLY0）
B_THANKS = _b_thanks()
FILES += [
    ('F-zh-b', 'abs', [('R1', 1.9), ('LF-zh', 6.0, 3.0), ('R2', 14.4), ('L2', B_THANKS)], 'B 版餐厅，中文版：F-zh 再加 Lin 的「Thank you!」'),
    ('F-es-b', 'abs', [('R1', 1.9), ('LF-es', 6.0, 3.0), ('R2', 14.4), ('L2', B_THANKS)], 'B 版餐厅，西语版和英语字版：F-es 再加 Lin 的「Thank you!」'),
] + [(f'N-{l}', 'seq', [f'{i}-{l}' for i in N_IDS[l]], f'B 版旁白（{n}），不加速') for l, n in (('zh', '中文'), ('es', '西语'), ('en', '英语'))]

PROFILE = 'catchline'
FALLBACK_REGION = 'us-east-1'
FORMAT, SRC_RATE = 'ogg_vorbis', 24000   # generative 的 pcm 最高 16 kHz，所以要压缩格式的 24 kHz
RATE = 24000                             # 成品采样率
TEMPO = 1.25
LEAD = 0.5                               # 开头、结尾的空白（秒）
GAP = 0.7                                # 句间默认停顿（秒，加快以后）
GAP_BEFORE = {'L1': 3.5}                 # L1 前面：翻译落定 + 看 0.6 + 拉镜头 0.9 + 切到脸（第四版 3.1）
SILENCE_DB = -50                         # 低于这个电平算空白（相对满幅）
WIN = 0.01                               # 找空白时每 10 毫秒看一次
DATE = '2026-12-08'
_engines = {}


def die(msg):
    sys.exit('tts.py：' + msg)


LOGIN = f'AWS 登录过期或没登录。请负责人在终端跑：aws sso login --profile {PROFILE}（浏览器里点确认），再重跑这个脚本。'


def cache_path(voice, engine, text):
    if engine == 'soniox':
        h = hashlib.sha1(f'{SONIOX_MODEL}|zh|{voice}|{text}'.encode()).hexdigest()[:12]
        return os.path.join(CACHE_DIR, f'Soniox-{voice}-{h}.wav')
    h = hashlib.sha1(f'{voice}|{engine}|{FORMAT}|{SRC_RATE}|{text}'.encode()).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f'{voice}-{h}.ogg' if engine == 'generative' else f'{voice}-{engine}-{h}.ogg')


def cached(lid):
    """缓存里已有的那份（generative 优先），没有就 None"""
    voice, _, mode = voice_of(lid)
    pj = os.path.join(VOICE_DIR, 'picked', 'picked.json')                     # 负责人挑中的那一遍（voice/picked/）优先
    if os.path.exists(pj):
        x = json.load(open(pj, encoding='utf-8')).get(lid)
        if x and x['voice'] == voice and x['text'] == LINES[lid]:
            return os.path.join(VOICE_DIR, 'picked', lid + '.wav'), mode
    for eng in ((mode,) if mode in ('generative', 'soniox') else ('generative', 'neural')):
        p = cache_path(voice, eng, LINES[lid])
        if os.path.exists(p):
            return p, eng
    return None


def check_tools(need_aws):
    for tool in ('ffmpeg',) + (('aws',) if need_aws else ()):
        if not shutil.which(tool):
            die(f'找不到 {tool}。' + ('brew install ffmpeg' if tool == 'ffmpeg' else '要装 AWS 命令行（brew install awscli），并配好 profile catchline'))
    if need_aws:
        r = subprocess.run(['aws', 'configure', 'list-profiles'], capture_output=True, text=True)
        if PROFILE not in r.stdout.split():
            die(f'aws 里没有 profile「{PROFILE}」。请负责人配好（密钥别发给 Claude）')
        r = subprocess.run(['aws', '--profile', PROFILE, 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text'], capture_output=True, text=True)
        if r.returncode != 0:
            die(LOGIN + '\n（等不及：带 --placeholder 先出静音占位，只给小样对时间用）')


def region():
    r = subprocess.run(['aws', 'configure', 'get', 'region', '--profile', PROFILE], capture_output=True, text=True)
    return r.stdout.strip() or FALLBACK_REGION


def engine_for(lid, reg):
    """generative 有就用，没有就 neural（只对 LIN_NATIVE、PHONE_VOICE 问；问一次记住）"""
    voice, lang, mode = voice_of(lid)
    if mode in ('generative', 'soniox'):
        return mode
    if voice not in _engines:
        r = subprocess.run(['aws', '--profile', PROFILE, '--region', reg, 'polly', 'describe-voices', '--engine', 'generative',
                            '--language-code', lang, '--query', 'Voices[].Id', '--output', 'json'], capture_output=True, text=True)
        if r.returncode != 0:
            die(f'问 Polly 有哪些 generative 声音失败（{lang}）：\n{r.stderr.strip()}')
        _engines[voice] = 'generative' if voice in json.loads(r.stdout or '[]') else 'neural'
        print(f'  {voice}（{lang}）：{"有" if _engines[voice] == "generative" else "没有"} generative，用 {_engines[voice]}')
    return _engines[voice]


def synth(voice, engine, text, out, reg):
    """调一次 Polly，原样存下来。按正常语速念，不用 SSML。"""
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = out + '.part'
    if engine == 'soniox':
        k = subprocess.run(['aws', '--profile', PROFILE, '--region', reg, 'ssm', 'get-parameter', '--with-decryption', '--name', SONIOX_KEY_PARAM,
                            '--query', 'Parameter.Value', '--output', 'text'], capture_output=True, text=True)
        if k.returncode != 0:
            die('取不到 Soniox 密钥。' + LOGIN)
        body = json.dumps({'model': SONIOX_MODEL, 'language': 'zh', 'voice': voice, 'audio_format': 'wav', 'sample_rate': SRC_RATE, 'text': text})
        r = subprocess.run(['curl', '-sS', '--fail-with-body', '-X', 'POST', SONIOX_URL, '-H', 'Content-Type: application/json', '--data-binary', body, '-o', tmp, '-K', '-'],
                           input=f'header = "Authorization: Bearer {k.stdout.strip()}"', capture_output=True, text=True)      # 密钥走标准输入，不进命令行
        if r.returncode != 0:
            die(f'Soniox 合成失败（{voice}）：{r.stderr.strip()[:300]}')
        os.replace(tmp, out)
        return
    cmd = ['aws', '--profile', PROFILE, '--region', reg, 'polly', 'synthesize-speech',
           '--engine', engine, '--voice-id', voice, '--output-format', FORMAT, '--sample-rate', str(SRC_RATE),
           '--text-type', 'text', '--text', text, tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        die(f'Polly 合成失败（{voice}，{engine}，{reg}）：\n{r.stderr.strip()}' + ('\n' + LOGIN if 'token' in r.stderr.lower() or 'expired' in r.stderr.lower() else ''))
    os.replace(tmp, out)


def decode(path, af=None):
    """用 ffmpeg 读成 24 kHz 单声道 16 位整数样本，可以顺带加滤镜。"""
    cmd = ['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', '1', '-ar', str(RATE), '-f', 's16le', '-']
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        die(f'ffmpeg 读不了 {path}：{r.stderr.decode(errors="replace").strip()}')
    a = array.array('h', r.stdout)
    if sys.byteorder == 'big':
        a.byteswap()
    return a


def trim(a):
    """剪掉前后的空白：找第一个和最后一个电平高于 SILENCE_DB 的 10 毫秒窗。"""
    th = 32768 * 10 ** (SILENCE_DB / 20)
    n = int(RATE * WIN)
    loud = [i for i in range(0, len(a), n) if max(abs(x) for x in a[i:i + n]) > th]
    if not loud:
        die('有一句整段都是空白，Polly 可能没念出来')
    return a[loud[0]:min(len(a), loud[-1] + n)]


def write_wav(path, a):
    if sys.byteorder == 'big':
        a = array.array('h', a)
        a.byteswap()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(a.tobytes())


def process(a, af):
    """加快（atempo）或加音色：先把剪好的一句写成 WAV，再让 ffmpeg 处理"""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 's.wav')
        write_wav(p, a)
        return decode(p, af)


def wpm(rows):
    """词数 ÷ 说话时间（每句起止之间的秒数加起来）"""
    speak = sum(r['end'] - r['start'] for r in rows)
    words = sum(r['words'] for r in rows)
    return words, speak, round(words / speak * 60, 1) if speak else 0


def silence(sec):
    return array.array('h', bytes(2 * max(0, round(sec * RATE))))


def one_line(lid, reg, placeholder):
    """一句：(样本, 加快前的秒数, 引擎)。占位且没缓存：静音，长度按 EST"""
    voice, _, _ = voice_of(lid)
    c = cached(lid)
    if not c:
        if placeholder:
            return silence(EST[lid]), None, 'placeholder'
        eng = engine_for(lid, reg)
        p = cache_path(voice, eng, LINES[lid])
        print(f'  合成 {lid}（{voice}，{eng}，{len(LINES[lid])} 字符）…', flush=True)
        synth(voice, eng, LINES[lid], p, reg)
        c = (p, eng)
    raw = trim(decode(c[0]))
    af = PHONE_FILTER if lid == 'P1' else 'anull' if lid.startswith('N') else f'atempo={TEMPO}'
    return trim(process(raw, af)), len(raw) / RATE, c[1]


def fake_env(n, hz, windows):
    """占位句子（静音）的音量曲线：说话的那几段按每秒 3.6 个音节编一个起伏，嘴照样会动（不是真声音，只给小样看嘴型）"""
    v = [0.0] * n
    for a, b in windows:
        for i in range(int(a * hz), min(n, int(b * hz) + 1)):
            t = i / hz - a
            v[i] = round(.25 + .65 * abs(math.sin(math.pi * 3.6 * t)) * (.75 + .25 * math.sin(t * 2.3)), 3)
    return {'hz': hz, 'values': v}


def build(name, kind, spec, use, reg, placeholder):
    os.makedirs(VOICE_DIR, exist_ok=True)
    rows, out = [], silence(LEAD) if kind == 'seq' else array.array('h')
    for k, item in enumerate(spec):
        lid = item if kind == 'seq' else item[0]
        a, raw_sec, eng = one_line(lid, reg, placeholder)
        voice, lang, _ = voice_of(lid)
        if kind == 'seq':
            if k:
                out += silence(GAP_BEFORE.get(lid, GAP))
            gap = GAP_BEFORE.get(lid, GAP) if k else LEAD
        else:
            at = item[1]
            if len(item) > 2 and len(a) / RATE > item[2] + 1e-3:
                die(f'{lid} 加快以后 {len(a) / RATE:.2f} 秒，超过固定格的 {item[2]} 秒（第五版 2.1）。改短台词，别改格子')
            if len(out) > round(at * RATE):
                die(f'{lid} 要从 {at} 秒开口，可前一句到 {len(out) / RATE:.2f} 秒才说完')
            gap = round(at - len(out) / RATE, 3)
            out += silence(at - len(out) / RATE)
        start = len(out) / RATE
        out += a
        end = len(out) / RATE
        if kind == 'abs' and len(item) > 2:
            out += silence(start + item[2] - end)                    # 固定格：短了后面补静音
        rows.append({'id': lid, 'who': who_of(lid), 'voice': voice, 'language': lang, 'engine': eng, 'text': LINES[lid],
                     'start': round(start, 3), 'end': round(end, 3), 'gap_before': gap,
                     'raw_sec': round(raw_sec, 3) if raw_sec else None, 'words': len(LINES[lid].split()) if ' ' in LINES[lid] else len(LINES[lid]),
                     **({'placeholder': True} if eng == 'placeholder' else {}),
                     **({'slot': [item[1], round(item[1] + item[2], 3)]} if kind == 'abs' and len(item) > 2 else {})})
    out += silence(LEAD)
    wav = os.path.join(VOICE_DIR, name + '.wav')
    write_wav(wav, out)

    total = len(out) / RATE
    people = {}
    for r in rows:
        people.setdefault(r['who'], []).append(r)
    speakers = {}
    for who, rs in people.items():
        words, speak, rate = wpm(rs)
        speakers[who] = {'voice': rs[0]['voice'], 'language': rs[0]['language'], 'lines': [r['id'] for r in rs],
                         'words': words, 'speaking_sec': round(speak, 3), 'wpm': rate}
    ph = [r['id'] for r in rows if r.get('placeholder')]
    meta = {
        'file': name + '.wav', 'engines': sorted({r['engine'] for r in rows}), 'region': reg,
        'polly_format': f'Soniox {SONIOX_MODEL}，wav {SRC_RATE} Hz' if any(r['engine'] == 'soniox' for r in rows) else f'{FORMAT} {SRC_RATE} Hz，按正常语速（不用 SSML）',
        'speed': 'P1 不加速，只加手机音色 ' + PHONE_FILTER if name == 'P1' else '旁白不加速' if name.startswith('N-') else f'ffmpeg atempo={TEMPO}',
        'output': f'{RATE} Hz 单声道 16 位 PCM', 'layout': '一句接一句（开头、结尾各 0.5 秒）' if kind == 'seq' else '每句从固定的秒数开口（第五版 2.1）',
        'date': DATE, 'use': use, 'duration': round(total, 3), 'speakers': speakers, 'sentences': rows,
    }
    if ph:
        meta['placeholder'] = True
        meta['placeholder_lines'] = ph
        meta['placeholder_note'] = '这些句子是静音占位（AWS 没登录），长度按估计；不能录制、不能进成片。登录后不带 --placeholder 重跑'
    if name.startswith('F-'):
        p1 = os.path.join(VOICE_DIR, 'P1.json')
        p1d = json.load(open(p1))['sentences'][0] if os.path.exists(p1) else None
        speak = (p1d['end'] - p1d['start']) if p1d else EST['P1']
        r2 = next(r for r in rows if r['id'] == 'R2')['start']
        meta['cues'] = dict(F_CUES, speak_start=SPEAK_START, speak_end=round(SPEAK_START + speak, 3))
        meta['cues_note'] = ('tap_mode 点「面对面」、tap_listen 点一下说话条、hold_down 按住、hold_up 松手：负责人在录制日照 tools/cue.py 的倒数动手。'
                             'speak_start、speak_end 是手机开始读、读完的估计（P1 的长度' + ('' if p1d and not p1d.get('placeholder') else '，占位') +
                             f'），以实录为准；读完晚于 {SPEAK_LATE} 秒就把 R2（现在 {r2} 秒）往后挪，重出 WAV')
        if meta['cues']['speak_end'] > r2 - .5:
            print(f'  注意：估计手机 {meta["cues"]["speak_end"]} 秒才读完，离 R2 开口（{r2}）不到 0.5 秒')
    with open(os.path.join(VOICE_DIR, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write('\n')
    hz = 60
    env = envelope(wav, hz)
    pw = [(r['start'], r['end']) for r in rows if r.get('placeholder')]
    if pw:
        fk = fake_env(len(env['values']), hz, pw)
        env['values'] = [max(a, b) for a, b in zip(env['values'], fk['values'])]
    with open(os.path.join(VOICE_DIR, name + '.envelope.json'), 'w') as f:
        json.dump(env, f, separators=(',', ':'))
    # 每个人一条：别人的句子换成静音，只拿这个人的声音归一化（Jasmine 和 Kiara 的响度不一样，嘴张多大各按各的）
    for who, rs in people.items():
        solo = array.array('h', bytes(2 * len(out)))
        for r in rs:
            i0, i1 = round(r['start'] * RATE), round(r['end'] * RATE)
            solo[i0:i1] = out[i0:i1]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'solo.wav')
            write_wav(p, solo)
            e = envelope(p, hz)
        fw = [(r['start'], r['end']) for r in rs if r.get('placeholder')]
        if fw:
            fk = fake_env(len(e['values']), hz, fw)
            e['values'] = [max(a, b) for a, b in zip(e['values'], fk['values'])]
        e['who'] = who
        with open(os.path.join(VOICE_DIR, f'{name}.envelope-{who}.json'), 'w') as f:
            json.dump(e, f, separators=(',', ':'))
    print(f'  {wav}：{total:.2f} 秒' + (f'（占位：{"、".join(ph)} 是静音）' if ph else '') + '；'
          + '，'.join(f'{w} {s["voice"]} {s["wpm"]:.0f} 词/分钟' for w, s in speakers.items() if w != 'phone'))


def notes():
    """把 voice/ 里每个文件的 .json 汇总成 notes.md。"""
    parts = ['# 示范语音（Amazon Polly 合成）\n',
             f'由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 {DATE}。\n',
             '剧本第五版：开会 `M.wav`（M2 M3 L1）所有语言共用；餐厅·面对面 `F-zh.wav`、`F-es.wav` 只有 LF 那一格（6.0～9.0 秒）的声音不同，'
             '其余逐毫秒相同；`P1.wav` 是手机读出来的那句，只给成片音轨用，录制日不放。第四版的 `R.wav` 不再用。\n',
             f'**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo={TEMPO}` 加快（P1 不加速）。只用这一种办法。\n',
             '**语速**是量出来的，按人分开：词数 ÷ 说话时间。对外只能写这里量出来的数。\n',
             f'**声音**：Priya = Kiara（en-IN），Sam = Danielle（en-US），Lin 说英语 = {LIN_VOICE}（en-SG），都是 generative；'
             f'Lin 说中文 = {LIN_NATIVE["zh"][0]}、说西语 = {LIN_NATIVE["es"][0]}，手机 = {PHONE_VOICE[0]}，B 版旁白 = ' + '、'.join(f'{v[0]}（{k}）' for k, v in NARRATOR.items()) +
             '：有 generative 用 generative，没有用 neural（每句的 engine 写在 json 里）。B 版的 `F-zh-b.wav`、`F-es-b.wav` = F 再加 Lin 的「Thank you!」（L2）；`N-*.wav` 是旁白（不加速）。\n',
             '**占位**：json 里 `placeholder: true` 的文件有静音占位的句子（AWS 没登录时 `--placeholder` 出的），只给小样对时间，不能录制、不能进成片。\n']
    for name, *_ in FILES:
        p = os.path.join(VOICE_DIR, name + '.json')
        if not os.path.exists(p):
            continue
        m = json.load(open(p, encoding='utf-8'))
        parts.append(f'## `voice/{m["file"]}`（{m["use"]}）\n')
        parts.append(f'- 引擎 {"、".join(m["engines"])}，区域 {m["region"]}；合成输出：{m["polly_format"]}；{m["speed"]}；成品：{m["output"]}；{m["layout"]}')
        parts.append(f'- 总长 {m["duration"]:.2f} 秒' + ('；**占位：' + '、'.join(m['placeholder_lines']) + ' 是静音**' if m.get('placeholder') else ''))
        if m.get('cues'):
            parts.append('- 录制日的时刻（秒）：' + '，'.join(f'{k} {v}' for k, v in m['cues'].items()))
        for who, s in m['speakers'].items():
            parts.append(f'- {who}：{s["voice"]}（{s["language"]}），{"、".join(s["lines"])}，{s["words"]} 词，'
                         f'说话 {s["speaking_sec"]:.2f} 秒，**实测语速 {s["wpm"]:.0f} 词/分钟**')
        parts.append('')
        parts.append('| 编号 | 谁 | 声音 | 引擎 | 原文 | 前面停（秒） | 开始（秒） | 结束（秒） | 加快前（秒） |')
        parts.append('|---|---|---|---|---|---|---|---|---|')
        for r in m['sentences']:
            raw = f'{r["raw_sec"]:.3f}' if r.get('raw_sec') else '—'
            parts.append(f'| {r["id"]} | {r["who"]} | {r["voice"]} | {r["engine"]} | {r["text"]} | {r["gap_before"]} | {r["start"]:.3f} | {r["end"]:.3f} | {raw} |')
        parts.append('')
    with open(os.path.join(VOICE_DIR, 'notes.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(parts))


def main():
    ap = argparse.ArgumentParser(description='用 Amazon Polly 合成示范语音')
    ap.add_argument('--only', choices=[f[0] for f in FILES], help='只出这一个文件')
    ap.add_argument('--dry-run', action='store_true', help='只列计划和字符数，不连 AWS')
    ap.add_argument('--placeholder', action='store_true', help='缓存里没有的句子用静音占位（AWS 登录不了时，只给小样对时间）')
    a = ap.parse_args()
    # P1 先出：F 的 json 要用它的长度估手机几时读完
    jobs = sorted([f for f in FILES if not a.only or f[0] == a.only], key=lambda f: f[0] != 'P1')

    total = new = 0
    for name, kind, spec, use in jobs:
        print(f'{name}.wav  {use}')
        for item in spec:
            lid = item if kind == 'seq' else item[0]
            t = LINES[lid]
            voice, _, mode = voice_of(lid)
            c = cached(lid)
            total += len(t)
            new += 0 if c else len(t)
            print(f'  {lid:6s} {voice:8s} {"已缓存（" + c[1] + "）" if c else "要合成" + ("" if mode in ("generative", "soniox") else "（generative，没有就 neural）")}  {len(t):3d} 字符  {t}')
    print(f'共 {total} 字符，这次要发给 Polly 的 {new} 字符（其余已缓存）')
    if a.dry_run:
        return

    check_tools(need_aws=new > 0 and not a.placeholder)
    reg = region() if shutil.which('aws') else FALLBACK_REGION
    for name, kind, spec, use in jobs:
        print(f'出 {name}.wav（区域 {reg}）')
        build(name, kind, spec, use, reg, a.placeholder)
    notes()
    print(f'已更新 {os.path.join(VOICE_DIR, "notes.md")}')


if __name__ == '__main__':
    main()
