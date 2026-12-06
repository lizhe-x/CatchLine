#!/usr/bin/env python3
"""Turn one "record this session" folder from the CatchLine debug build into manifest.json.

    python3 assets/video/tools/manifest.py <recording-folder> [-o manifest.json]
        [--audio voice/M.wav [--offset-ms N]] [--envelope envelope.json] [--lines M1,M2,M3,M4,M5]
        [--screen-dir screen --screen-fps 30 --screen-offset-ms N] [--display-lag-ms N]
        [--take 3 --takes 5 --rank 3] [--network wifi] [--ui-lang zh-Hans] [--placeholder]

The folder comes from the app's Debug-only Settings switch (ios/Catchline/Debug/
SessionRecorder.swift): mic.wav, session.jsonl, info.json. The manifest is the one
timing source for the video's timeline, the screen-recording alignment and the
website demo (docs/marketing/video/script.md, section 6). Both formats are written
up in assets/video/manifest-format.md; the video kit (assets/video/kit/data.js,
replay.js, lanes.js) reads only manifest.json.

Clock
-----
Every time in the manifest is milliseconds from the first sample of mic.wav, so
"recv_ms - end_ms" is directly "how long after the word was spoken did it reach
the app". The app logs everything on one monotonic host clock (`t_ms` since the
session started); this script moves that origin to mic.wav's first sample and maps
Soniox's per-stream token times (`start_ms`/`end_ms`, counted from the first byte
sent on that stream) onto the same clock through the `stream_audio` lines.

`recv_ms` is when the app received a result. The screen draws it a frame or two later.

Sentences follow the app's own rules (ios/Catchline/Captioning/Transcript.swift and
the caption list in CaptionScreen.swift): the script replays every message and
records what each caption row showed, and when. kit/replay.js is the same logic in
JavaScript; change one, change the other.

The video-only parts (--audio, --envelope, --screen-*, --lines, ...) say where the
clean demo speech, its loudness curve and the screen recording sit on that clock.
With --audio and no --offset-ms, align.py finds where the demo speech starts in
mic.wav by comparing loudness curves.

Standard library only (align.py and envelope.py also need ffmpeg).
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import statistics
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMAT_VERSION = 1

SAMPLE_RATE = 16_000
# A gap in chunk arrival this much longer than the audio it carried means the mic
# stopped (interruption, route change) and capture resumed later.
GAP_TOLERANCE_MS = 250.0
# Tokens with no timestamps (translations) or markers.
CONTROL_TOKENS = {"<end>", "<fin>"}


# ---------------------------------------------------------------- reading


def read_session(folder: Path) -> tuple[dict, list[dict], dict]:
    info_path = folder / "info.json"
    info = json.loads(info_path.read_text()) if info_path.exists() else {}
    events = []
    with open(folder / "session.jsonl", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                # The app may have been killed mid-line; everything before is fine.
                print(f"warning: session.jsonl line {n} is not JSON, skipped", file=sys.stderr)
    wav_info = {}
    wav_path = folder / "mic.wav"
    if wav_path.exists():
        with wave.open(str(wav_path)) as w:
            wav_info = {"frames": w.getnframes(), "sample_rate": w.getframerate(), "channels": w.getnchannels()}
    return info, events, wav_info


# ---------------------------------------------------------------- clock


class AudioClock:
    """Maps a mic.wav sample index to the session clock (t_ms).

    Each `audio` line says when a chunk reached the app; its last sample was captured
    just before. Callbacks arrive a little late by varying amounts, so around each
    chunk the least-delayed chunk within about +-2 s pins the timeline. A run of
    continuous capture ends where arrival jumps ahead of the audio (the mic was off
    for a while, e.g. a phone call); the next run gets its own origin.
    """

    WINDOW = 20  # chunks on each side (~2 s of 100 ms chunks)

    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("session.jsonl has no audio lines: nothing was captured")
        self.starts = [c["sample"] for c in chunks]
        origins, run_of = [], []
        run = 0
        for k, c in enumerate(chunks):
            end = c["sample"] + c["frames"]
            # t_ms of sample 0 if capture had been continuous up to this chunk
            origins.append(c["t_ms"] - end * 1000 / SAMPLE_RATE)
            if k:
                expected = chunks[k - 1]["t_ms"] + c["frames"] * 1000 / SAMPLE_RATE
                if c["t_ms"] - expected > GAP_TOLERANCE_MS:
                    run += 1
            run_of.append(run)
        w = self.WINDOW
        self.origins = [
            min(origins[j] for j in range(max(0, k - w), min(len(chunks), k + w + 1)) if run_of[j] == run_of[k])
            for k in range(len(chunks))
        ]
        self.runs = [(chunks[k]["sample"], self.origins[k]) for k in range(len(chunks)) if k == 0 or run_of[k] != run_of[k - 1]]

    def t_ms(self, sample: float) -> float:
        k = max(0, bisect.bisect_right(self.starts, sample) - 1)
        return self.origins[k] + sample * 1000 / SAMPLE_RATE


class StreamClock:
    """Maps a stream's own time (Soniox token start_ms/end_ms) to a mic.wav sample."""

    def __init__(self, events: list[dict]):
        self.anchors: dict[int, list[tuple[float, int]]] = {}
        for e in events:
            if e["type"] == "stream_audio":
                self.anchors.setdefault(e["stream"], []).append((e["stream_ms"], e["sample"]))

    def sample(self, stream: int | None, stream_ms: float) -> float | None:
        anchors = self.anchors.get(stream)
        if not anchors:
            return None
        base_ms, base_sample = anchors[0]
        for at_ms, sample in anchors:
            if at_ms <= stream_ms:
                base_ms, base_sample = at_ms, sample
        return base_sample + (stream_ms - base_ms) * SAMPLE_RATE / 1000


# ---------------------------------------------------------------- the app's caption rows


class Row:
    def __init__(self, row_id: int):
        self.id = row_id
        self.source = ""
        self.segments: list[dict] = []  # {"translated", "text", "done"}
        self.closed = False
        self.has_translation = False
        self.words: list[dict] = []
        self.target_pieces: list[dict] = []

    @property
    def target(self) -> str:
        """Same as CaptionRow.target in Transcript.swift."""
        if not any(s["translated"] for s in self.segments):
            return ""
        out = ""
        for s in self.segments:
            if s["translated"] and not s["text"] and not self.closed:
                break
            out += s["text"]
        return out.lstrip()


class Transcript:
    """A port of Transcript.apply / sessionRestarted (ios/Catchline/Captioning/Transcript.swift)."""

    def __init__(self):
        self.rows: list[Row] = []
        self.live_source = ""
        self.live_target = ""
        self.next_id = 1

    def apply(self, tokens: list[dict], recv_ms: float, to_clock) -> None:
        source = target = ""
        for tok in tokens:
            text = tok.get("text", "")
            if text == "<end>":
                self._close_last()
                continue
            if text == "<fin>":
                continue
            translation = tok.get("translation_status") == "translation"
            if not tok.get("is_final"):
                if translation:
                    target += text
                else:
                    source += text
            elif translation:
                self._append_target(text, recv_ms)
            else:
                self._append_source(tok, recv_ms, to_clock)
        self._seal_filled_segments()
        self.live_source, self.live_target = source, target

    def session_restarted(self) -> None:
        if not self.live_source and not self.live_target:
            return
        self.live_source = self.live_target = ""
        self._close_last()

    def screen(self) -> dict[int, tuple[str, str, str, str]]:
        """What each row shows right now: row id -> (source, live source, target, live target).

        Mirrors CaptionScreen.swift: live text sits under the last row while it's open
        and untranslated, otherwise on a row of its own, which becomes the next row.
        """
        shown = {}
        for row in self.rows:
            live_here = row is self.rows[-1] and not row.closed and not row.has_translation
            shown[row.id] = (
                row.source,
                self.live_source if live_here else "",
                row.target,
                self.live_target if live_here else "",
            )
        last = self.rows[-1] if self.rows else None
        if (last is None and self.live_source) or (
            last is not None and (last.closed or last.has_translation) and (self.live_source or self.live_target)
        ):
            shown[self.next_id] = ("", self.live_source.lstrip(), "", self.live_target)
        return shown

    def _close_last(self):
        if self.rows and not self.rows[-1].closed:
            self.rows[-1].closed = True

    def _new_row(self) -> Row:
        row = Row(self.next_id)
        self.next_id += 1
        self.rows.append(row)
        return row

    def _append_source(self, tok: dict, recv_ms: float, to_clock):
        text = tok["text"]
        untranslated = tok.get("translation_status") == "none"
        last = self.rows[-1] if self.rows else None
        if last is None or last.closed or (last.has_translation and not untranslated):
            row = self._new_row()
            row.source = text.lstrip()
        else:
            row = last
            row.source += text
        if row.segments and row.segments[-1]["translated"] == (not untranslated):
            if untranslated:
                row.segments[-1]["text"] += text
        else:
            row.segments.append({"translated": not untranslated, "text": text if untranslated else "", "done": False})
        start, end = to_clock(tok.get("start_ms")), to_clock(tok.get("end_ms"))
        row.words.append({
            "text": text,
            "start_ms": start,
            "end_ms": end,
            "final_ms": recv_ms,
            "language": tok.get("language"),
            "translated": not untranslated,
        })

    def _append_target(self, text: str, recv_ms: float):
        row = self.rows[-1] if self.rows else self._new_row()
        row.has_translation = True
        for s in row.segments:
            if s["translated"] and not s["done"]:
                s["text"] += text
                break
        else:
            row.segments.append({"translated": True, "text": text, "done": False})
        row.target_pieces.append({"text": text, "recv_ms": recv_ms})

    def _seal_filled_segments(self):
        if not self.rows:
            return
        segs = self.rows[-1].segments
        for j, s in enumerate(segs):
            if s["translated"] and not s["done"] and s["text"] and any(x["translated"] for x in segs[j + 1:]):
                s["done"] = True


# ---------------------------------------------------------------- building the manifest


def r1(x):
    return None if x is None else round(x, 1)


def build_manifest(folder: Path, video: dict | None = None) -> dict:
    """`video` holds the optional video-only settings (see main() / --help)."""
    video = video or {}
    info, events, wav_info = read_session(folder)
    audio_chunks = [e for e in events if e["type"] == "audio"]
    audio_clock = AudioClock(audio_chunks)
    stream_clock = StreamClock(events)
    origin = audio_clock.t_ms(0)  # session t_ms of mic.wav's first sample = manifest 0

    def to_manifest(t_ms):
        return None if t_ms is None else t_ms - origin

    def first(kind):
        return next((to_manifest(e["t_ms"]) for e in events if e["type"] == kind), None)

    configs = {e["stream"]: e.get("config", {}) for e in events if e["type"] == "stream_open"}
    unmatched = [e for e in events if e["type"] == "stream_audio_unmatched"]

    transcript = Transcript()
    messages = []
    timelines: dict[int, list[tuple[float, tuple]]] = {}
    current_stream = None
    # Lines are written in order; sort anyway (stable) so messages come out by recv_ms,
    # which kit/replay.js relies on.
    for e in sorted(events, key=lambda e: e.get("t_ms", 0.0)):
        if e["type"] == "stream_open":
            # Captioner calls transcript.sessionRestarted() when a new stream opens.
            transcript.session_restarted()
            current_stream = e["stream"]
            record_screen(transcript, to_manifest(e["t_ms"]), timelines)
            continue
        if e["type"] != "message":
            continue
        response = e.get("response")
        if not isinstance(response, dict):
            continue
        stream = e.get("stream", current_stream)
        recv_ms = to_manifest(e["t_ms"])

        def to_clock(stream_ms, stream=stream):
            if stream_ms is None:
                return None
            sample = stream_clock.sample(stream, stream_ms)
            return None if sample is None else r1(audio_clock.t_ms(sample) - origin)

        tokens = response.get("tokens") or []
        out_tokens = []
        for tok in tokens:
            t = dict(tok)
            if "start_ms" in tok:
                t["stream_start_ms"], t["start_ms"] = tok["start_ms"], to_clock(tok["start_ms"])
            if "end_ms" in tok:
                t["stream_end_ms"], t["end_ms"] = tok["end_ms"], to_clock(tok["end_ms"])
            out_tokens.append(t)
        messages.append({"recv_ms": r1(recv_ms), "stream": stream, "tokens": out_tokens,
                         **({"finished": True} if response.get("finished") else {}),
                         **({"error_code": response["error_code"]} if "error_code" in response else {})})
        if tokens:
            transcript.apply(tokens, r1(recv_ms), to_clock)
            record_screen(transcript, recv_ms, timelines)

    sentences = [sentence(row, timelines.get(row.id, [])) for row in transcript.rows]
    sentences = [s for s in sentences if s["source"] or s["target"]]
    # Script line labels (M1, M2, ...) go on the sentences that have timed speech, in order.
    labels = list(video.get("lines") or [])
    # Who says each line (script v4): from the demo speech's json (tts.py writes "who"), else by the label's
    # first letter: M -> priya, R -> sam, L -> lin.
    who_of = {}
    if video.get("audio"):
        demo_json = Path(video["audio"]).with_suffix(".json")
        if demo_json.exists():
            who_of = {x["id"]: x.get("who") for x in json.loads(demo_json.read_text(encoding="utf-8")).get("sentences", [])}
    for s in sentences:
        s["line"] = labels.pop(0) if labels and s["speech_start_ms"] is not None else None
        s["who"] = (who_of.get(s["line"]) or {"M": "priya", "R": "sam", "L": "lin"}.get(s["line"][0])) if s["line"] else None

    config = configs.get(min(configs)) if configs else {}
    translation = config.get("translation") or {}
    context = config.get("context") or {}
    latencies = {k: [s["latency"][k] for s in sentences if s["latency"][k] is not None]
                 for k in ("first_word_ms", "source_final_ms", "target_done_ms")}

    audio = {
        "file": None,  # the clean demo speech (--audio), relative to manifest.json
        "offset_ms": None,  # where it starts on this clock
        "offset_from": None,  # "align.py" or "--offset-ms"
        "align_corr": None,  # align.py's correlation; below 0.6 means it didn't line up
        "duration_ms": None,
        "envelope": video.get("envelope") or "envelope.json",
        "mic_file": "mic.wav",
        "mic_duration_ms": r1(wav_info["frames"] * 1000 / wav_info["sample_rate"]) if wav_info else None,
    }
    if video.get("audio"):
        demo = Path(video["audio"]).resolve()
        out_dir = Path(video.get("out_dir") or folder).resolve()
        audio["file"] = os.path.relpath(demo, out_dir)
        audio["duration_ms"] = r1(wav_ms(demo))
        mic_ms = video.get("offset_ms")
        if mic_ms is None:
            mic_ms, audio["align_corr"] = run_align(folder / "mic.wav", demo)
            audio["offset_from"] = "align.py"
        else:
            audio["offset_from"] = "--offset-ms"
        # align.py and --offset-ms give a position in mic.wav; map it onto the clock
        # (the same unless capture stopped and resumed before that point).
        audio["offset_ms"] = r1(audio_clock.t_ms(mic_ms * SAMPLE_RATE / 1000) - origin)

    manifest = {
        "format": "catchline-video-manifest",
        "version": FORMAT_VERSION,
        "meta": {
            "recording": folder.name,
            "recorded_at": info.get("started_at"),
            "device_model": info.get("device_model"),
            "system": info.get("system"),
            "app_version": info.get("app_version"),
            "app_build": info.get("app_build"),
            "network": video.get("network"),  # by hand: wifi / cellular
            "ui_lang": video.get("ui_lang"),  # by hand: the app's interface language, e.g. zh-Hans
            "source_languages": config.get("language_hints"),
            "target_language": translation.get("target_language"),
            "terms": context.get("terms"),
            "model": config.get("model"),
            "take": video.get("take"),
            "takes_total": video.get("takes"),  # fill in when picking the median take
            "take_rank": video.get("rank"),
            "audio_file_input": info.get("audio_file_input"),
            # Made-up data (sample_take.py): every frame of the video says so.
            "placeholder": bool(video.get("placeholder") or info.get("placeholder")),
        },
        "clock": {
            "zero": "first sample of mic.wav",
            "unit": "ms",
            "note": "recv_ms = when the app received the result; the screen shows it a frame or two later",
            "session_t_ms_of_zero": r1(origin),
            "audio_runs": [{"sample": s, "ms": r1(audio_clock.t_ms(s) - origin)} for s, _ in audio_clock.runs],
        },
        "audio": audio,
        "events": {
            "session_start_ms": r1(first("start")),
            "first_audio_ms": r1(first("audio_first")),
            "stop_ms": r1(first("stop")),
            "streams": [{"stream": e["stream"], "open_ms": r1(to_manifest(e["t_ms"]))}
                        for e in events if e["type"] == "stream_open"],
            "unmatched_audio_chunks": len(unmatched),
        },
        "summary": {k: {"median": r1(statistics.median(v)) if v else None, "min": r1(min(v)) if v else None,
                        "max": r1(max(v)) if v else None} for k, v in latencies.items()},
        "messages": messages,
        "sentences": sentences,
    }
    if video.get("screen_dir"):
        out_dir = Path(video.get("out_dir") or folder)
        frames_dir = out_dir / video["screen_dir"]
        frames = len([f for f in os.listdir(frames_dir) if f.endswith(".jpg")]) if frames_dir.is_dir() else 0
        manifest["screen"] = {"dir": video["screen_dir"], "fps": video.get("screen_fps") or 30,
                              "offset_ms": video.get("screen_offset_ms") or 0, "frames": frames, "pattern": "f%05d.jpg"}
    if video.get("display_lag_ms"):
        manifest["display_lag_ms"] = video["display_lag_ms"]
    return manifest


def wav_ms(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() * 1000 / w.getframerate()


def run_align(mic: Path, demo: Path) -> tuple[float, float]:
    """align.py: where the demo speech starts in mic.wav (ms) and how well it matched."""
    out = subprocess.check_output([sys.executable, "-I", str(HERE / "align.py"), str(mic), str(demo)]).decode().split()
    offset, corr = float(out[0]), float(out[1])
    if corr < 0.6:
        print(f"warning: align.py correlation {corr} is below 0.6; check the offset by ear", file=sys.stderr)
    return offset, corr


def record_screen(transcript: Transcript, t_ms: float, timelines: dict):
    for row_id, shown in transcript.screen().items():
        timeline = timelines.setdefault(row_id, [])
        if not timeline or timeline[-1][1] != shown:
            timeline.append((t_ms, shown))
    # Rows that were showing live text and no longer appear (stream restarted) show nothing now.
    current = transcript.screen()
    for row_id, timeline in timelines.items():
        if row_id not in current and timeline and timeline[-1][1] != ("", "", "", ""):
            timeline.append((t_ms, ("", "", "", "")))


def sentence(row: Row, timeline: list[tuple[float, tuple]]) -> dict:
    source_events, target_events = [], []
    for t, (src, live_src, tgt, live_tgt) in timeline:
        if not source_events or (source_events[-1]["final"], source_events[-1]["live"]) != (src, live_src):
            if src or live_src or source_events:
                source_events.append({"t_ms": r1(t), "final": src, "live": live_src})
        if not target_events or (target_events[-1]["final"], target_events[-1]["live"]) != (tgt, live_tgt):
            if tgt or live_tgt or target_events:
                target_events.append({"t_ms": r1(t), "final": tgt, "live": live_tgt})

    timed = [w for w in row.words if w["start_ms"] is not None]
    speech_start = timed[0]["start_ms"] if timed else None
    speech_end = timed[-1]["end_ms"] if timed else None
    first_word = next((e["t_ms"] for e in source_events if e["final"] or e["live"]), None)
    source_final = row.words[-1]["final_ms"] if row.words else None
    target_first = next((e["t_ms"] for e in target_events if e["final"] or e["live"]), None)
    target_done = row.target_pieces[-1]["recv_ms"] if row.target_pieces else None
    first_word_end = timed[0]["end_ms"] if timed else None

    def diff(a, b):
        return None if a is None or b is None else r1(a - b)

    return {
        "id": row.id,
        "source": row.source,
        "target": row.target,
        "speech_start_ms": speech_start,
        "speech_end_ms": speech_end,
        "first_word_ms": first_word,
        "source_final_ms": source_final,
        "target_first_ms": target_first,
        "target_done_ms": target_done,
        "latency": {
            "first_word_ms": diff(first_word, first_word_end),
            "source_final_ms": diff(source_final, speech_end),
            "target_done_ms": diff(target_done, speech_end),
        },
        "words": row.words,
        "target_pieces": row.target_pieces,
        "source_events": source_events,
        "target_events": target_events,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folder", type=Path, help="a SessionRecordings/<yyyyMMdd-HHmmss> folder (unzipped)")
    parser.add_argument("-o", "--output", "--out", type=Path, help="default: <folder>/manifest.json")
    video = parser.add_argument_group("video (all optional)")
    video.add_argument("--audio", type=Path, help="the clean demo speech the video plays (e.g. voice/M.wav)")
    video.add_argument("--offset-ms", type=float,
                       help="where the demo speech starts in mic.wav, ms; default: let align.py find it")
    video.add_argument("--envelope", default="envelope.json", help="loudness curve from envelope.py, relative to manifest.json")
    video.add_argument("--lines", default="", help="script line labels for the sentences in order, e.g. M1,M2,M3,M4,M5")
    video.add_argument("--screen-dir", help="screen-recording frames from frames.sh, relative to manifest.json")
    video.add_argument("--screen-fps", type=float, default=30)
    video.add_argument("--screen-offset-ms", type=float, default=0, help="where frame 0 sits on the manifest clock")
    video.add_argument("--display-lag-ms", type=float, default=0, help="how much later text shows on screen than recv_ms")
    video.add_argument("--take", type=int, help="which take this is")
    video.add_argument("--takes", type=int, help="how many takes were recorded")
    video.add_argument("--rank", type=int, help="rank by translation latency (use the median take)")
    video.add_argument("--network", help="wifi / cellular (not recorded by the app)")
    video.add_argument("--ui-lang", help="the app's interface language, e.g. zh-Hans or en (not recorded by the app)")
    video.add_argument("--placeholder", action="store_true", help="made-up data: the video marks every frame")
    args = parser.parse_args(argv)
    out = args.output or args.folder / "manifest.json"
    manifest = build_manifest(args.folder, {
        "out_dir": out.resolve().parent,
        "audio": args.audio, "offset_ms": args.offset_ms, "envelope": args.envelope,
        "lines": [x for x in args.lines.split(",") if x],
        "screen_dir": args.screen_dir, "screen_fps": args.screen_fps, "screen_offset_ms": args.screen_offset_ms,
        "display_lag_ms": args.display_lag_ms, "take": args.take, "takes": args.takes, "rank": args.rank,
        "network": args.network, "ui_lang": args.ui_lang, "placeholder": args.placeholder,
    })
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    s = manifest["summary"]
    print(f"{out}: {len(manifest['sentences'])} sentences, {len(manifest['messages'])} messages")
    a = manifest["audio"]
    if a["file"]:
        corr = f", correlation {a['align_corr']}" if a["align_corr"] is not None else ""
        print(f"  demo speech {a['file']} starts at {a['offset_ms']} ms ({a['offset_from']}{corr})")
    for k, v in s.items():
        print(f"  {k} latency: median {v['median']} ms (min {v['min']}, max {v['max']})")
    for x in manifest["sentences"]:
        lat = x["latency"]
        print(f"  {x['line'] or '-'}  first word {lat['first_word_ms']} · source final {lat['source_final_ms']}"
              f" · translation done {lat['target_done_ms']} ms | {x['source']} / {x['target']}")
    if manifest["events"]["unmatched_audio_chunks"]:
        print(f"  warning: {manifest['events']['unmatched_audio_chunks']} sent chunks not found in mic.wav", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
