"""用 Amazon Polly 合成示范语音（剧本第三版第 2、6 节），录制日在 Mac 上放，iPhone 上的 App 听。

出三个文件，放在 assets/video/voice/：
  M-kiara.wav   Kiara（en-IN），M1～M4，M3 叫 Lin      英→中 会议
  M-ruth.wav    Ruth（en-US），M1～M4，M3 叫 Mateo     英→西 会议
  R-danielle.wav Danielle（en-US），R1～R3            两版的餐厅（服务员是女性，2026-12-05 负责人定的，原来是 Matthew）
每个文件旁边再出 <名字>.json（每句起止秒数）、<名字>.envelope.json（tools/envelope.py），
另外把 voice/ 里所有 <名字>.json 汇总成 voice/notes.md。

怎么出 1.25 倍（负责人定的，不改）：Polly 按正常语速合成（不用 SSML 调语速），再用 ffmpeg 的 atempo=1.25 加快。只用这一种办法。
做法：每句单独合成（generative 的 PCM 最高只有 16 kHz，所以要 ogg_vorbis 24 kHz 再用 ffmpeg 解开），
剪掉每句前后的空白，atempo=1.25，再按精确的停顿拼起来：开头、结尾各 0.5 秒，句间 0.7 秒（都是加快以后的秒数）。
成品：24 kHz、单声道、16 位 PCM 的 WAV。

Polly 原样返回的每句音频缓存在 assets/video/out/tts-cache/（out/ 不进 git），按声音 + 引擎 + 格式 + 原文的哈希命名，
重跑不再花钱。要重新合成某句就删掉对应的缓存文件。

用法：python3 assets/video/tools/tts.py              三个都出
      python3 assets/video/tools/tts.py --only M-kiara 只出一个
      python3 assets/video/tools/tts.py --dry-run      只列计划和要发给 Polly 的字符数，不连 AWS
要 aws 命令行（profile catchline）和 ffmpeg。不打印、不写任何密钥。
"""
import argparse, array, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))          # assets/video
VOICE_DIR = os.path.join(ROOT, 'voice')
CACHE_DIR = os.path.join(ROOT, 'out', 'tts-cache')
sys.path.insert(0, HERE)
from envelope import envelope  # noqa: E402

# ---- 台词：只在这一处写（剧本第三版第 2 节，一字不改）。{name} 按文件换成 Lin 或 Mateo。----
LINES = {
    'M1': 'Okay, quick update on Atlas before we run out of time.',
    'M2': "We're moving the launch up from Friday to Wednesday, so all testing has to finish by Monday.",
    'M3': '{name}, can your team get the checkout tests done by then?',
    'M4': "If that's too tight, tell me today and we'll shift things around.",
    'R1': 'Hi, welcome in! Our specials today are the Baja fish tacos and a mushroom risotto.',
    'R2': 'Both come with soup or salad. Which would you like?',
    'R3': 'And any allergies I should let the kitchen know about?',
}
# 文件名、Polly 声音、语言、念哪几句、{name} 换成什么、用在哪
FILES = [
    ('M-kiara', 'Kiara', 'en-IN', ['M1', 'M2', 'M3', 'M4'], 'Lin', '英→中 会议'),
    ('M-ruth', 'Ruth', 'en-US', ['M1', 'M2', 'M3', 'M4'], 'Mateo', '英→西 会议'),
    ('R-danielle', 'Danielle', 'en-US', ['R1', 'R2', 'R3'], None, '两版的餐厅'),
]

ENGINE = 'generative'
PROFILE = 'catchline'
FALLBACK_REGION = 'us-east-1'
FORMAT, SRC_RATE = 'ogg_vorbis', 24000   # generative 的 pcm 最高 16 kHz，所以要压缩格式的 24 kHz
RATE = 24000                             # 成品采样率
TEMPO = 1.25
LEAD = 0.5                               # 开头、结尾的空白（秒）
GAP = 0.7                                # 句间停顿（秒，加快以后）
SILENCE_DB = -50                         # 低于这个电平算空白（相对满幅）
WIN = 0.01                               # 找空白时每 10 毫秒看一次
DATE = '2026-12-05'


def die(msg):
    sys.exit('tts.py：' + msg)


def text_of(line_id, name):
    t = LINES[line_id]
    return t.format(name=name) if '{name}' in t else t


def cache_path(voice, text):
    h = hashlib.sha1(f'{voice}|{ENGINE}|{FORMAT}|{SRC_RATE}|{text}'.encode()).hexdigest()[:12]
    return os.path.join(CACHE_DIR, f'{voice}-{h}.ogg')


def check_tools(need_aws):
    for tool in ('ffmpeg',) + (('aws',) if need_aws else ()):
        if not shutil.which(tool):
            die(f'找不到 {tool}。' + ('brew install ffmpeg' if tool == 'ffmpeg' else '要装 AWS 命令行（brew install awscli），并配好 profile catchline'))
    if need_aws:
        r = subprocess.run(['aws', 'configure', 'list-profiles'], capture_output=True, text=True)
        if PROFILE not in r.stdout.split():
            die(f'aws 里没有 profile「{PROFILE}」。请负责人用 aws configure --profile {PROFILE} 配好（密钥别发给 Claude）')


def region():
    r = subprocess.run(['aws', 'configure', 'get', 'region', '--profile', PROFILE], capture_output=True, text=True)
    return r.stdout.strip() or FALLBACK_REGION


def synth(voice, text, out, reg):
    """调一次 Polly，原样存下来。按正常语速念，不用 SSML。"""
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = out + '.part'
    cmd = ['aws', '--profile', PROFILE, '--region', reg, 'polly', 'synthesize-speech',
           '--engine', ENGINE, '--voice-id', voice, '--output-format', FORMAT, '--sample-rate', str(SRC_RATE),
           '--text-type', 'text', '--text', text, tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        die(f'Polly 合成失败（{voice}，{reg}）：\n{r.stderr.strip()}')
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


def speed_up(a):
    """atempo=1.25：先把剪好的一句写成 WAV，再让 ffmpeg 加快。"""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 's.wav')
        write_wav(p, a)
        return decode(p, f'atempo={TEMPO}')


def build(name, voice, lang, ids, who, use, reg):
    os.makedirs(VOICE_DIR, exist_ok=True)
    silence = lambda sec: array.array('h', bytes(2 * round(sec * RATE)))
    out = silence(LEAD)
    rows = []
    for k, lid in enumerate(ids):
        text = text_of(lid, who)
        c = cache_path(voice, text)
        if not os.path.exists(c):
            print(f'  合成 {lid}（{len(text)} 字符）…', flush=True)
            synth(voice, text, c, reg)
        raw = trim(decode(c))
        fast = trim(speed_up(raw))
        if k:
            out += silence(GAP)
        start = len(out) / RATE
        out += fast
        end = len(out) / RATE
        rows.append({'id': lid, 'text': text, 'start': round(start, 3), 'end': round(end, 3),
                     'raw_sec': round(len(raw) / RATE, 3), 'words': len(text.split())})
    out += silence(LEAD)
    wav = os.path.join(VOICE_DIR, name + '.wav')
    write_wav(wav, out)

    total = len(out) / RATE
    speak = sum(r['end'] - r['start'] for r in rows)
    words = sum(r['words'] for r in rows)
    span = rows[-1]['end'] - rows[0]['start']
    meta = {
        'file': name + '.wav', 'voice': voice, 'language': lang, 'engine': ENGINE, 'region': reg,
        'polly_format': f'{FORMAT} {SRC_RATE} Hz，按正常语速（不用 SSML）', 'speed': f'ffmpeg atempo={TEMPO}',
        'output': f'{RATE} Hz 单声道 16 位 PCM', 'lead_sec': LEAD, 'gap_sec': GAP, 'date': DATE, 'use': use,
        'duration': round(total, 3), 'words': words, 'speaking_sec': round(speak, 3),
        'wpm': round(words / speak * 60, 1), 'wpm_with_gaps': round(words / span * 60, 1),
        'sentences': rows,
    }
    with open(os.path.join(VOICE_DIR, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write('\n')
    env = envelope(wav)
    with open(os.path.join(VOICE_DIR, name + '.envelope.json'), 'w') as f:
        json.dump(env, f, separators=(',', ':'))
    print(f'  {wav}：{total:.2f} 秒，{words} 词，说话 {speak:.2f} 秒，{meta["wpm"]} 词/分钟')


def notes():
    """把 voice/ 里每个文件的 .json 汇总成 notes.md。"""
    parts = ['# 示范语音（Amazon Polly 合成）\n',
             f'由 `assets/video/tools/tts.py` 生成，别手改；改台词改 tts.py 顶上的 LINES，再跑一遍。合成日期 {DATE}。\n',
             f'**倍速的做法**：Polly 按正常语速合成（不用 SSML 调语速），每句剪掉前后空白后用 ffmpeg `atempo={TEMPO}` 加快，'
             f'再拼成一段：开头、结尾各 {LEAD} 秒空白，句间 {GAP} 秒停顿（都是加快以后的秒数）。只用这一种办法。\n',
             '**语速**是量出来的：词数 ÷ 说话时间（每句起止之间的秒数加起来，不算句间停顿和头尾空白）。'
             '对外只能写这里量出来的数。括号里是把句间停顿也算进去的数，只供参考。\n',
             '**餐厅的声音**：2026-12-05 负责人定了餐厅服务员是女性，餐厅那段从 Matthew 换成 Danielle（en-US，generative），'
             '`voice/R-matthew.*` 已删掉，只留 `voice/R-danielle.*`。\n']
    for name, *_ in FILES:
        p = os.path.join(VOICE_DIR, name + '.json')
        if not os.path.exists(p):
            continue
        m = json.load(open(p, encoding='utf-8'))
        parts.append(f'## `voice/{m["file"]}`（{m["use"]}）\n')
        parts.append(f'- 声音：{m["voice"]}（{m["language"]}），引擎 {m["engine"]}，区域 {m["region"]}')
        parts.append(f'- Polly 输出：{m["polly_format"]}；加快：{m["speed"]}；成品：{m["output"]}')
        parts.append(f'- 总长 {m["duration"]:.2f} 秒；{m["words"]} 词，说话 {m["speaking_sec"]:.2f} 秒')
        parts.append(f'- **实测语速 {m["wpm"]:.0f} 词/分钟**（含句间停顿 {m["wpm_with_gaps"]:.0f}）')
        parts.append(f'- 每句时间：`voice/{name}.json`；音量曲线：`voice/{name}.envelope.json`\n')
        parts.append('| 编号 | 原文 | 开始（秒） | 结束（秒） | 加快前（秒） |')
        parts.append('|---|---|---|---|---|')
        for r in m['sentences']:
            parts.append(f'| {r["id"]} | {r["text"]} | {r["start"]:.3f} | {r["end"]:.3f} | {r["raw_sec"]:.3f} |')
        parts.append('')
    with open(os.path.join(VOICE_DIR, 'notes.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(parts))


def main():
    ap = argparse.ArgumentParser(description='用 Amazon Polly 合成示范语音')
    ap.add_argument('--only', choices=[f[0] for f in FILES], help='只出这一个文件')
    ap.add_argument('--dry-run', action='store_true', help='只列计划和字符数，不连 AWS')
    a = ap.parse_args()
    jobs = [f for f in FILES if not a.only or f[0] == a.only]

    total = new = 0
    for name, voice, lang, ids, who, use in jobs:
        print(f'{name}.wav  {voice}（{lang}，{ENGINE}）  {use}')
        for lid in ids:
            t = text_of(lid, who)
            cached = os.path.exists(cache_path(voice, t))
            total += len(t)
            new += 0 if cached else len(t)
            print(f'  {lid}  {"已缓存" if cached else "要合成"}  {len(t):3d} 字符  {t}')
    print(f'共 {total} 字符，这次要发给 Polly 的 {new} 字符（其余已缓存）')
    if a.dry_run:
        return

    check_tools(need_aws=new > 0)
    reg = region() if shutil.which('aws') else FALLBACK_REGION
    for job in jobs:
        print(f'出 {job[0]}.wav（区域 {reg}）')
        build(*job, reg)
    notes()
    print(f'已更新 {os.path.join(VOICE_DIR, "notes.md")}')


if __name__ == '__main__':
    main()
