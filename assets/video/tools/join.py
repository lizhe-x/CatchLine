"""把几段 MP4 接成一片，段和段之间淡 0.4 秒（ffmpeg xfade；每段都有音轨时声音也交叉淡）。B 版各段接起来用。
用法：python3 -I assets/video/tools/join.py 输出.mp4 段1.mp4 段2.mp4 …（照 CouchShip tools/join.py）
"""
import subprocess, sys

out, parts, X = sys.argv[1], sys.argv[2:], 0.4
probe = lambda p, k: subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', k, '-of', 'csv=p=0', p]).decode().strip()
dur = [float(probe(p, 'format=duration')) for p in parts]
audio = all(probe(p, 'stream=codec_type').count('audio') for p in parts)
filt, pv, pa, off = [], '0:v', '0:a', 0.0
for i in range(1, len(parts)):
    off += dur[i - 1] - X
    filt.append(f'[{pv}][{i}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[v{i}]')
    pv = f'v{i}'
    if audio:
        filt.append(f'[{pa}][{i}:a]acrossfade=d={X}[a{i}]')
        pa = f'a{i}'
args = ['ffmpeg', '-y', '-loglevel', 'error']
for p in parts:
    args += ['-i', p]
args += ['-filter_complex', ';'.join(filt), '-map', f'[{pv}]'] + (['-map', f'[{pa}]', '-c:a', 'aac', '-b:a', '160k'] if audio else [])
args += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
subprocess.check_call(args)
print(out, round(sum(dur) - X * (len(parts) - 1), 2), '秒')
