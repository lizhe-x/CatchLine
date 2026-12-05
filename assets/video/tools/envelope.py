"""示范语音的音量曲线 envelope.json：每 1/60 秒一个 0～1 的值，片子里的嘴和声波条都按它动。

用法：python3 -I assets/video/tools/envelope.py 示范语音.wav 输出/envelope.json [--hz 60]
任何格式的音频都行（先用 ffmpeg 转成 16 kHz 单声道）。两个语言对共用一份（同一个语音文件）。
"""
import argparse, array, json, math, os, subprocess, sys, tempfile, wave


def pcm(path, rate):
    """读成 16 kHz 单声道的整数样本。"""
    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, 'a.wav')
        subprocess.check_call(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(rate), '-c:a', 'pcm_s16le', tmp])
        with wave.open(tmp) as w:
            a = array.array('h', w.readframes(w.getnframes()))
    if sys.byteorder == 'big':
        a.byteswap()
    return a


def envelope(path, hz=60, rate=16000):
    a = pcm(path, rate)
    step = rate // hz
    rms = [math.sqrt(sum(x * x for x in a[i:i + step]) / step) if len(a[i:i + step]) else 0 for i in range(0, len(a), step)]
    peak = sorted(rms)[int(len(rms) * .98)] or 1
    floor = peak * .04   # 底噪以下算没声音
    vals = [0.0 if r < floor else min(1.0, (r - floor) / (peak - floor)) ** .6 for r in rms]
    # 稍微平滑（前后各 1 格），嘴不会一帧一跳
    sm = [round(max(vals[i], (vals[max(0, i - 1)] + vals[i] + vals[min(len(vals) - 1, i + 1)]) / 3), 3) for i in range(len(vals))]
    return {'hz': hz, 'values': sm}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('audio')
    ap.add_argument('out')
    ap.add_argument('--hz', type=int, default=60)
    a = ap.parse_args()
    env = envelope(a.audio, a.hz)
    with open(a.out, 'w') as f:
        json.dump(env, f, separators=(',', ':'))
    print(f"{a.out}：{len(env['values'])} 个值，{len(env['values']) / a.hz:.2f} 秒")
