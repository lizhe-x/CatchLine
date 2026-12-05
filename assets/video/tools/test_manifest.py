#!/usr/bin/env python3
"""Tests for manifest.py.

    python3 -m unittest discover -s assets/video/tools -v

A made-up session (two streams, a reconnect, translation) checks the clock and the
per-sentence times; the two real Soniox sessions in ios/CatchlineTests/Fixtures check
that the sentence rules match the app's Transcript.swift (same expectations as
TranscriptTests.swift).
"""

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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


if __name__ == "__main__":
    unittest.main()
