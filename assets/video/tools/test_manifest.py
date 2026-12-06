#!/usr/bin/env python3
"""Tests for manifest.py.

    python3 -m unittest discover -s assets/video/tools -v

A made-up session (two streams, a reconnect, translation) checks the clock and the
per-sentence times; the two real Soniox sessions in ios/CatchlineTests/Fixtures check
that the sentence rules match the app's Transcript.swift (same expectations as
TranscriptTests.swift).

The video side: the optional settings the video kit needs (demo speech offset, line
labels, screen frames, placeholder flag), the placeholder pipeline end to end
(sample_take.py writes the same session.jsonl as the app, then runs this script),
and that kit/replay.js shows the same rows as this script's Transcript port.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import manifest  # noqa: E402

FIXTURES = Path(__file__).resolve().parents[3] / "ios" / "CatchlineTests" / "Fixtures"


def tok(text, final, start=None, end=None, status="original", lang="en"):
    t = {"text": text, "is_final": final, "translation_status": status, "language": lang}
    if start is not None:
        t["start_ms"], t["end_ms"] = start, end
    return t


def zh(text, final=True):
    return tok(text, final, status="translation", lang="zh")


def write_session(folder: Path, events, seconds=3.0, info=None):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "info.json").write_text(json.dumps(info or {"started_at": "2026-12-05T10:00:00.000+08:00",
                                                          "device_model": "iPhone17,3", "system": "iOS 26.1",
                                                          "app_version": "1.0.1", "app_build": "5"}))
    with wave.open(str(folder / "mic.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16_000)
        w.writeframes(b"\0\0" * int(16_000 * seconds))
    with open(folder / "session.jsonl", "w") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def audio_lines(count, first_arrival, start_sample=0, jitter=(0, 3, 7, 2)):
    """100 ms chunks; chunk k's last sample is captured at first_arrival + 100k, delivered a few ms late."""
    return [{"type": "audio", "t_ms": first_arrival + 100 * k + jitter[k % len(jitter)],
             "sample": start_sample + 1600 * k, "frames": 1600} for k in range(count)]


def made_up_session():
    """Session clock (t_ms): mic sample 0 is captured at t=50, so manifest time = t_ms - 50.

    Stream 1 gets the audio from sample 0: "Hello world." -> "你好世界。"
    Stream 2 opens after a reconnect and its audio starts at mic sample 28800 (1800 ms):
    " Bye." at stream 100-300 ms -> manifest 1900-2100 ms -> "再见。"
    """
    events = [{"type": "start", "t_ms": 0.0, "wall": "2026-12-05T10:00:00.000+08:00"},
              {"type": "audio_first", "t_ms": 150.0}]
    audio = audio_lines(30, first_arrival=150)  # chunk 0 = samples 0..1599 ends at 100 ms -> arrives t=150
    cfg = {"model": "stt-rt-v5", "language_hints": ["en"], "translation": {"type": "one_way", "target_language": "zh"},
           "context": {"terms": ["Atlas"]}}
    timeline = [
        (300, {"type": "stream_open", "t_ms": 300, "stream": 1, "config": cfg}),
        (301, {"type": "stream_audio", "t_ms": 301, "stream": 1, "stream_ms": 0, "sample": 0}),
        (900, {"type": "message", "t_ms": 900, "stream": 1, "response": {"tokens": [tok("Hello", False, 100, 400)]}}),
        (1300, {"type": "message", "t_ms": 1300, "stream": 1, "response": {"tokens": [
            tok("Hello", True, 100, 400), tok(" world.", False, 500, 800)]}}),
        (1500, {"type": "message", "t_ms": 1500, "stream": 1, "response": {"tokens": [
            tok(" world.", True, 500, 800), zh("你好", False)]}}),
        (1700, {"type": "message", "t_ms": 1700, "stream": 1, "response": {"tokens": [
            zh("你好"), zh("世界。"), tok("<end>", True, status="none")]}}),
        (1800, {"type": "message", "t_ms": 1800, "stream": 1, "response": {"tokens": [], "finished": True}}),
        (2000, {"type": "stream_open", "t_ms": 2000, "stream": 2, "config": cfg}),
        (2001, {"type": "stream_audio", "t_ms": 2001, "stream": 2, "stream_ms": 0, "sample": 28800}),
        (2600, {"type": "message", "t_ms": 2600, "stream": 2, "response": {"tokens": [tok(" Bye.", True, 100, 300)]}}),
        (2800, {"type": "message", "t_ms": 2800, "stream": 2, "response": {"tokens": [zh("再见。")]}}),
        (3100, {"type": "stop", "t_ms": 3100}),
    ]
    merged = sorted([(a["t_ms"], a) for a in audio] + timeline, key=lambda x: x[0])
    return events + [e for _, e in merged]


class MadeUpSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name) / "20261205-100000"
        write_session(folder, made_up_session())
        manifest.main([str(folder), "-o", str(Path(cls.tmp.name) / "manifest.json")])
        cls.m = json.loads((Path(cls.tmp.name) / "manifest.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_clock_zero_is_first_mic_sample(self):
        self.assertEqual(self.m["clock"]["session_t_ms_of_zero"], 50.0)
        self.assertEqual(self.m["events"]["session_start_ms"], -50.0)
        self.assertEqual(self.m["events"]["first_audio_ms"], 100.0)
        self.assertEqual(self.m["events"]["stop_ms"], 3050.0)
        self.assertEqual(self.m["audio"]["mic_duration_ms"], 3000.0)

    def test_messages_keep_tokens_on_one_clock(self):
        first = self.m["messages"][0]
        self.assertEqual(first["recv_ms"], 850.0)
        self.assertEqual(first["tokens"][0]["start_ms"], 100.0)
        self.assertEqual(first["tokens"][0]["stream_start_ms"], 100)
        bye = next(m for m in self.m["messages"] if m["stream"] == 2)
        self.assertEqual((bye["tokens"][0]["start_ms"], bye["tokens"][0]["end_ms"]), (1900.0, 2100.0))
        self.assertEqual(bye["tokens"][0]["stream_end_ms"], 300)

    def test_sentences(self):
        s1, s2 = self.m["sentences"]
        self.assertEqual((s1["source"], s1["target"]), ("Hello world.", "你好世界。"))
        self.assertEqual((s1["speech_start_ms"], s1["speech_end_ms"]), (100.0, 800.0))
        self.assertEqual(s1["first_word_ms"], 850.0)
        self.assertEqual(s1["source_final_ms"], 1450.0)
        self.assertEqual(s1["target_first_ms"], 1450.0)  # non-final translation shows dimmed
        self.assertEqual(s1["target_done_ms"], 1650.0)
        self.assertEqual(s1["latency"], {"first_word_ms": 450.0, "source_final_ms": 650.0, "target_done_ms": 850.0})
        self.assertEqual([w["final_ms"] for w in s1["words"]], [1250.0, 1450.0])
        self.assertEqual([p["text"] for p in s1["target_pieces"]], ["你好", "世界。"])
        self.assertEqual(s1["source_events"], [
            {"t_ms": 850.0, "final": "", "live": "Hello"},
            {"t_ms": 1250.0, "final": "Hello", "live": " world."},
            {"t_ms": 1450.0, "final": "Hello world.", "live": ""},
        ])
        self.assertEqual(s1["target_events"][-1], {"t_ms": 1650.0, "final": "你好世界。", "live": ""})

        self.assertEqual((s2["source"], s2["target"]), ("Bye.", "再见。"))
        self.assertEqual((s2["speech_start_ms"], s2["speech_end_ms"]), (1900.0, 2100.0))
        self.assertEqual(s2["latency"]["target_done_ms"], 2750.0 - 2100.0)

    def test_meta(self):
        meta = self.m["meta"]
        self.assertEqual(meta["target_language"], "zh")
        self.assertEqual(meta["source_languages"], ["en"])
        self.assertEqual(meta["terms"], ["Atlas"])
        self.assertEqual(meta["device_model"], "iPhone17,3")
        self.assertEqual(self.m["summary"]["target_done_ms"]["median"], (850.0 + 650.0) / 2)


class AudioClockGaps(unittest.TestCase):
    def test_mic_restart_starts_a_new_run(self):
        # 10 chunks, then the mic is off for 2 s, then 10 more chunks.
        chunks = audio_lines(10, first_arrival=100) + audio_lines(10, first_arrival=3100, start_sample=16_000)
        clock = manifest.AudioClock(chunks)
        self.assertEqual(clock.t_ms(0), 0.0)
        self.assertEqual(clock.t_ms(15_999), 15_999 / 16)
        self.assertEqual(clock.t_ms(16_000), 3000.0)  # resumed 2 s later than the audio alone says


class AppSentenceRules(unittest.TestCase):
    """Replays the real fixtures through the port; expectations are TranscriptTests.swift's."""

    def replay(self, name):
        messages = json.loads((FIXTURES / name).read_text())
        t = manifest.Transcript()
        for i, tokens in enumerate(messages):
            t.apply(tokens, float(i), lambda ms: ms)
        return t

    def test_real_session(self):
        t = self.replay("soniox-session.json")
        self.assertEqual(len(t.rows), 6)
        self.assertEqual(t.rows[0].source, "Okay, so here's the thing:")
        self.assertEqual(t.rows[0].target, "好，事情是这样的：")
        self.assertEqual(t.rows[-1].source, "and your W-2 form.")
        self.assertTrue(all(r.target for r in t.rows))

    def test_real_mixed_session(self):
        t = self.replay("soniox-mixed-session.json")
        self.assertEqual([r.source for r in t.rows], [
            "Hi.", "Hello. 小朋友。", "Today we have a meeting", "with the client. 然后我们一起去吃饭。",
            "I think the budget is too high. 你觉得呢？"])
        self.assertEqual([r.target for r in t.rows], [
            "你好。", "你好。 小朋友。", "今天我们有个会议，", "和客户见面。 然后我们一起去吃饭。",
            "我觉得预算太高了。 你觉得呢？"])


def write_silence(path: Path, seconds: float):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16_000)
        w.writeframes(b"\0\0" * int(16_000 * seconds))


class VideoSettings(unittest.TestCase):
    """The optional settings the video kit reads: demo speech, labels, screen frames, placeholder."""

    def test_options_land_in_the_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            folder = tmp / "session"
            write_session(folder, made_up_session())
            write_silence(tmp / "M.wav", 1.5)
            (tmp / "screen").mkdir()
            for k in range(3):
                (tmp / "screen" / f"f{k:05d}.jpg").write_bytes(b"")
            manifest.main([str(folder), "--out", str(tmp / "manifest.json"), "--audio", str(tmp / "M.wav"),
                           "--offset-ms", "500", "--lines", "M1,M2", "--screen-dir", "screen", "--screen-offset-ms", "-850",
                           "--display-lag-ms", "40", "--take", "2", "--takes", "5", "--rank", "3",
                           "--network", "wifi", "--ui-lang", "zh-Hans", "--placeholder"])
            m = json.loads((tmp / "manifest.json").read_text())
        self.assertEqual((m["format"], m["version"]), ("catchline-video-manifest", 1))
        a = m["audio"]
        self.assertEqual((a["file"], a["offset_ms"], a["offset_from"], a["duration_ms"], a["envelope"]),
                         ("M.wav", 500.0, "--offset-ms", 1500.0, "envelope.json"))
        self.assertEqual([s["line"] for s in m["sentences"]], ["M1", "M2"])
        self.assertEqual(m["screen"], {"dir": "screen", "fps": 30, "offset_ms": -850, "frames": 3, "pattern": "f%05d.jpg"})
        self.assertEqual(m["display_lag_ms"], 40)
        meta = m["meta"]
        self.assertEqual((meta["take"], meta["takes_total"], meta["take_rank"]), (2, 5, 3))
        self.assertEqual((meta["network"], meta["ui_lang"], meta["placeholder"]), ("wifi", "zh-Hans", True))

    def test_without_video_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "session"
            write_session(folder, made_up_session())
            m = manifest.build_manifest(folder)
        self.assertIsNone(m["audio"]["file"])
        self.assertIsNone(m["audio"]["offset_ms"])
        self.assertFalse(m["meta"]["placeholder"])
        self.assertNotIn("screen", m)
        self.assertEqual([s["line"] for s in m["sentences"]], [None, None])

    def test_demo_offset_follows_the_clock_across_a_mic_gap(self):
        # Capture runs 1 s, stops for 2 s, resumes: mic.wav position 1500 ms is 3500 ms on the clock.
        events = [{"type": "start", "t_ms": 0.0}] + audio_lines(10, first_arrival=100) \
            + audio_lines(10, first_arrival=3100, start_sample=16_000) + [{"type": "stop", "t_ms": 4200.0}]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            write_session(tmp / "s", events, seconds=2.0)
            write_silence(tmp / "M.wav", 1.0)
            m = manifest.build_manifest(tmp / "s", {"audio": tmp / "M.wav", "offset_ms": 1500, "out_dir": tmp})
        self.assertEqual(m["audio"]["offset_ms"], 3500.0)


@unittest.skipUnless(shutil.which("say") and shutil.which("ffmpeg"), "needs macOS say and ffmpeg")
class PlaceholderPipeline(unittest.TestCase):
    """sample_take.py writes what the recorder writes, then goes through manifest.py and align.py."""

    RECORDER_TYPES = {"start", "audio_first", "audio", "stream_open", "stream_audio", "stream_audio_unmatched", "message", "stop"}

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "sample-en-zh"
        subprocess.run([sys.executable, "-I", str(HERE / "sample_take.py"), "--pair", "en-zh", "--out", str(cls.out)],
                       check=True, capture_output=True)
        cls.m = json.loads((cls.out / "manifest.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_session_folder_looks_like_the_recorders(self):
        session = self.out / "session"
        self.assertEqual(sorted(p.name for p in session.iterdir()), ["info.json", "mic.wav", "session.jsonl"])
        lines = [json.loads(x) for x in (session / "session.jsonl").read_text().splitlines()]
        self.assertTrue({e["type"] for e in lines} <= self.RECORDER_TYPES)
        self.assertEqual(lines[0], {"t_ms": 0.0, "type": "start", "wall": lines[0]["wall"]})
        self.assertTrue(all("t_ms" in e for e in lines))
        self.assertTrue(all("tokens" in e["response"] for e in lines if e["type"] == "message"))
        info = json.loads((session / "info.json").read_text())
        self.assertEqual(info["format"], "catchline-session-recording")

    def test_manifest(self):
        m = self.m
        self.assertTrue(m["meta"]["placeholder"])
        self.assertEqual(m["meta"]["target_language"], "zh")
        self.assertEqual(m["meta"]["ui_lang"], "zh-Hans")
        self.assertEqual(m["clock"]["session_t_ms_of_zero"], 80.0)
        self.assertEqual(m["audio"]["offset_from"], "align.py")
        self.assertAlmostEqual(m["audio"]["offset_ms"], 1200, delta=10)  # sample_take puts 1.2 s of silence first
        self.assertEqual([s["line"] for s in m["sentences"]], ["M1", "M2", "M3", "M4", "M5"])
        self.assertEqual(m["sentences"][1]["source"], "We're moving it from Friday to next Wednesday.")
        self.assertEqual(m["sentences"][1]["target"], "我们把它从周五改到下周三。")
        for s in m["sentences"]:
            self.assertTrue(all(v is not None and v > 0 for v in s["latency"].values()), s["latency"])
            self.assertLess(s["target_first_ms"], s["target_done_ms"])


def py_screens(m: dict) -> dict:
    """What manifest.py's Transcript port shows after each moment, replaying the manifest itself."""
    steps = [(o["open_ms"], 0, None) for o in m["events"]["streams"]]
    steps += [(x["recv_ms"], 1, x["tokens"]) for x in m["messages"] if x["tokens"]]
    steps.sort(key=lambda s: (s[0], s[1]))
    t, out = manifest.Transcript(), {}
    for ms, _, tokens in steps:
        if tokens is None:
            t.session_restarted()
        else:
            t.apply(tokens, ms, lambda x: x)
        out[ms] = [list(v) for _, v in sorted(t.screen().items())]
    return out


@unittest.skipUnless(shutil.which("node"), "needs node")
class ReplayJsMatchesPython(unittest.TestCase):
    """kit/replay.js (what the video and the website demo draw) == manifest.py's port of Transcript.swift."""

    def check(self, m: dict):
        expected = py_screens(m)
        script = ("const R=require(process.argv[1]);const m=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                  "const out={};for(const ms of JSON.parse(process.argv[2]))out[ms]=R.at(m,ms)"
                  ".map(r=>[r.srcFinal,r.srcLive,r.tgtFinal,r.tgtLive]);console.log(JSON.stringify(out));")
        res = subprocess.run(["node", "-e", script, str(HERE.parent / "kit" / "replay.js"), json.dumps(list(expected))],
                             input=json.dumps(m), capture_output=True, text=True, check=True)
        got = {float(k): v for k, v in json.loads(res.stdout).items()}
        self.assertEqual(len(got), len(expected))
        strip = lambda rows: [[c.strip() for c in r] for r in rows]  # noqa: E731
        for ms, rows in expected.items():
            self.assertEqual(strip(got[float(ms)]), strip(rows), f"at {ms} ms")

    def test_made_up_session_with_live_text_across_a_reconnect(self):
        events = made_up_session()
        # Live words still on screen when stream 2 opens: the app closes that row.
        events.append({"type": "message", "t_ms": 1900, "stream": 1, "response": {"tokens": [tok(" Then", False, 900, 1000)]}})
        with tempfile.TemporaryDirectory() as tmp:
            write_session(Path(tmp) / "s", events)
            self.check(manifest.build_manifest(Path(tmp) / "s"))

    def test_real_fixture(self):
        messages = json.loads((FIXTURES / "soniox-mixed-session.json").read_text())
        m = {"events": {"streams": []}, "messages": [{"recv_ms": float(i), "tokens": t} for i, t in enumerate(messages)]}
        self.check(m)


if __name__ == "__main__":
    unittest.main()
