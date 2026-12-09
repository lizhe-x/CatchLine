#!/usr/bin/env python3
"""Generates the self-test speech clips from tools/selftest/sentences.json.

Each clip becomes <out>/<name>.wav (16 kHz mono little-endian Int16, what the
app streams to Soniox) and gets an entry in <out>/manifest.json:

    {"name": {"file": ..., "lang": ..., "text": ..., "duration_ms": ...,
              "onset_ms": ..., "end_ms": ...}}

onset_ms / end_ms: where speech starts and stops inside the file (first and
last 20 ms frame above -40 dBFS), so the app's feed can log the exact moment
speech starts and ends and latency is measured from real speech times.

Usage: make_clips.py [--out DIR] [--force]
"""
import argparse
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 16000


def speech_bounds(samples):
    frame = RATE // 50  # 20 ms
    threshold = 0.01  # -40 dBFS RMS
    active = []
    for i in range(0, len(samples), frame):
        chunk = samples[i:i + frame]
        if not chunk:
            break
        rms = math.sqrt(sum((s / 32768.0) ** 2 for s in chunk) / len(chunk))
        active.append(rms >= threshold)
    if not any(active):
        return None, None
    first = active.index(True)
    last = len(active) - 1 - active[::-1].index(True)
    return first * 20, (last + 1) * 20


def read_wav(path):
    with wave.open(path, "rb") as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1 and w.getsampwidth() == 2, path
        raw = w.readframes(w.getnframes())
    return list(struct.unpack("<%dh" % (len(raw) // 2), raw))


def write_silence(path, seconds):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"\x00\x00" * int(RATE * seconds))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="/Volumes/zheli/devtools/selftest/clips")
    parser.add_argument("--spec", default=os.path.join(HERE, "sentences.json"), help="which sentences file")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    with open(args.spec, encoding="utf-8") as f:
        spec = json.load(f)["clips"]

    manifest_path = os.path.join(args.out, "manifest.json")
    old = {}
    if os.path.exists(manifest_path) and not args.force:
        with open(manifest_path, encoding="utf-8") as f:
            old = json.load(f)

    manifest = {}
    for name, clip in spec.items():
        path = os.path.join(args.out, name + ".wav")
        key = json.dumps(clip, sort_keys=True, ensure_ascii=False)
        if name in old and old[name].get("spec") == key and os.path.exists(path):
            manifest[name] = old[name]
            continue
        if "silence_seconds" in clip:
            write_silence(path, clip["silence_seconds"])
        else:
            with tempfile.TemporaryDirectory() as tmp:
                aiff = os.path.join(tmp, "say.aiff")
                subprocess.run(["say", "-v", clip["voice"], "-o", aiff, clip["text"]], check=True)
                subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", aiff, path], check=True)
        samples = read_wav(path)
        onset, end = speech_bounds(samples)
        manifest[name] = {
            "file": path,
            "lang": clip.get("lang"),
            "text": clip.get("text", ""),
            "duration_ms": int(len(samples) * 1000 / RATE),
            "onset_ms": onset,
            "end_ms": end,
            "spec": key,
        }
        print(f"{name}: {manifest[name]['duration_ms']} ms, speech {onset}–{end} ms", file=sys.stderr)

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(manifest_path)


if __name__ == "__main__":
    main()
