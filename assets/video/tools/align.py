"""示范语音在这次会话里从第几毫秒开始：拿 App 收到的 mic.wav 和干净的示范语音比对音量曲线，找最对得上的位置。

用法：python3 -I assets/video/tools/align.py mic.wav 示范语音.wav [--max-s 20]
打出一个整数（毫秒），就是 manifest.json 里的 audio.offset_ms：会话的钟 = 示范语音里的位置 + offset_ms。
精度 10 毫秒（一帧是 33 毫秒，够用）。打出的第二个数是相关系数，低于 0.6 说明没对上，要人看一下。
不用 numpy（本机没有），先比 100 Hz 的曲线粗找，再在附近细找。
"""
import argparse, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from envelope import pcm  # noqa: E402


def curve(path, hz=100, rate=16000):
    a = pcm(path, rate)
    step = rate // hz
    out = []
    for i in range(0, len(a) - step + 1, step):
        seg = a[i:i + step]
        out.append(math.log1p(math.sqrt(sum(x * x for x in seg) / step)))
    return out


def corr(mic, ref, lag):
    """ref 往后挪 lag 格以后和 mic 的相关系数（只算重叠的部分）。"""
    xs, ys = [], []
    for i, r in enumerate(ref):
        j = i + lag
        if 0 <= j < len(mic):
            xs.append(mic[j]); ys.append(r)
    n = len(xs)
    if n < 50:
        return -1
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs); syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else -1


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mic')
    ap.add_argument('ref')
    ap.add_argument('--max-s', type=float, default=20, help='最多往前往后找几秒')
    a = ap.parse_args()
    mic, ref = curve(a.mic), curve(a.ref)
    lim = int(a.max_s * 100)
    coarse = max(range(-lim, lim + 1, 5), key=lambda L: corr(mic, ref, L))
    best = max(range(coarse - 5, coarse + 6), key=lambda L: corr(mic, ref, L))
    print(best * 10, round(corr(mic, ref, best), 3))
