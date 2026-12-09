#!/usr/bin/env python3
"""Builds the self-test report from one run folder (made by run.sh).

    <run>/variants/<variant>/result.xcresult   test results + screenshots
    <run>/variants/<variant>/metrics/*.jsonl   the app's probe (one file per test)
    <run>/run.json                             version, build, commit, mode…

Writes <run>/report.md, <run>/index.html, <run>/summary.json, copies the
screenshots to <run>/screenshots/<variant>/<test>/, and appends one line to
docs/selftest/history.csv.

Usage: report.py RUN_DIR [--history docs/selftest/history.csv] [--no-history]
"""
import argparse
import csv
import html
import json
import os
import re
import shutil
import statistics
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

# Lower is better for every metric. (label, unit, stat used for the threshold)
METRICS = [
    ("cold_start_ms", "Cold start: process start → first screen", "median"),
    ("touch_to_listening_ms", "Tap Start / touch the bar → listening (stream open)", "median"),
    ("onset_to_first_caption_ms", "Speech starts → first caption on screen (live)", "median"),
    ("end_to_final_caption_ms", "Speech ends → caption final", "median"),
    ("onset_to_first_translation_ms", "Speech starts → first translated word", "median"),
    ("end_to_translation_done_ms", "Speech ends → translation complete", "median"),
    ("release_to_sound_warm_ms", "Release → first sound (already listening)", "median"),
    ("release_to_sound_cold_ms", "Release → first sound (the hold started the session)", "median"),
    ("mode_switch_to_stopped_ms", "Switch mode while listening → stopped", "max"),
    ("player_stop_ms", "Main thread stopping playback (replay switch)", "max"),
    ("hang_max_ms", "Longest main-thread hang after launch (> 250 ms)", "max"),
    ("hang_count", "Main-thread hangs after launch (> 250 ms)", "max"),
    ("launch_hang_max_ms", "Longest main-thread hang during launch", "max"),
]
HISTORY_FIELDS = ["run", "commit", "version", "build", "mode", "passed", "failed", "known_failures",
                  "audio_sent_s"] + [m[0] for m in METRICS]


# ---------------------------------------------------------------- metrics

def load_events(path):
    events = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return events


def launches(events):
    """Splits a test's events into app launches (the app may be relaunched)."""
    runs, current = [], []
    for e in sorted(events, key=lambda e: e["t"]):
        if e["e"] == "app.launch" and current:
            runs.append(current)
            current = []
        current.append(e)
    if current:
        runs.append(current)
    return runs


def clip_texts():
    """Clip name → the sentence it says (sentences.json)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sentences.json")
    with open(path) as f:
        return {name: c.get("text", "") for name, c in json.load(f)["clips"].items()}


MAX_CER = 0.25  # same as SelfTestCase.maxCER


def cer(expected, recognized):
    """Character error rate ignoring case, spaces and punctuation (as SelfTestCase)."""
    import unicodedata

    def norm(s):
        return [c for c in s.lower() if not c.isspace() and not unicodedata.category(c).startswith(("P", "S"))]

    a, b = norm(expected), norm(recognized)
    if not a:
        return 0.0
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[len(b)] / len(a)


def recognized_text(run, onset, end, next_onset):
    """Final speech from the clip's onset to the first endpoint / finalize
    answer after it ends (same rule as SelfTestCase.checkRecognition)."""
    until = min(next_onset, end["t"] + 8000)
    text = ""
    for e in run:
        if e["t"] > until:
            break
        if e["e"] != "tokens" or e["t"] < onset["t"]:
            continue
        text += e.get("fs", "")
        if e["t"] >= end["t"] and (e.get("end") or e.get("fin")):
            break
    return text


TEXTS = clip_texts()


def after(events, name, t, until=None, pred=lambda e: True):
    for e in events:
        if e["e"] == name and e["t"] >= t and (until is None or e["t"] <= until) and pred(e):
            return e
    return None


QUIET = {"hang", "stall", "tokens", "clock.sync", "net.path", "status", "mic.sound_on", "mic.sound_off",
         "clip.onset", "clip.end", "clip.heard", "clip.scheduled", "hub.unreachable", "hub.route", "audio.first_sent",
         "mic.first_chunk", "mic.first_data", "audio.start", "speech.audible", "speech.tail"}


def hang_context(run, hang):
    """What the main thread was doing: the first app event inside the hang, else the last one before it."""
    inside = [e for e in run if e["e"] not in QUIET and hang["t"] - 50 <= e["t"] <= hang["t"] + hang["ms"]]
    if inside:
        return "at " + inside[0]["e"] + ("" if len(inside) == 1 else f" (+{inside[-1]['e']})")
    before = [e for e in run if e["e"] not in QUIET and hang["t"] - 1500 <= e["t"] < hang["t"]]
    return f"after {before[-1]['e']}" if before else "(no app event nearby)"


def scenario_metrics(events):
    m = {k: [] for k, _, _ in METRICS}
    m["clips"] = []
    m["hangs"] = []
    m["launch_hangs"] = []
    m["audio_sent_s"] = 0.0
    for run in launches(events):
        launch = next((e for e in run if e["e"] == "app.launch"), None)
        appear = next((e for e in run if e["e"] == "screen.appear"), None)
        if launch and appear and launch.get("process_start"):
            m["cold_start_ms"].append(appear["t"] - launch["process_start"])
        launch_t = launch["t"] if launch else run[0]["t"]

        # Touch → listening: the first stream after each start request.
        for start in (e for e in run if e["e"] == "captions.start_requested"):
            trigger = None
            for e in run:
                if e["e"] in ("captions.start_tap", "bar.down") and start["t"] - 2000 <= e["t"] <= start["t"]:
                    trigger = e
            opened = after(run, "ws.open", start["t"])
            stopped = after(run, "captions.stopped", start["t"])
            if trigger and opened and (not stopped or opened["t"] < stopped["t"]):
                m["touch_to_listening_ms"].append(opened["t"] - trigger["t"])

        # Per clip: from the moment the speech really started / ended.
        onsets = [e for e in run if e["e"] == "clip.onset" and e["clip"] != "click"]  # the calibration click isn't speech
        for onset in onsets:
            end = after(run, "clip.end", onset["t"], pred=lambda e: e["clip"] == onset["clip"])
            if not end:
                continue
            next_onset = min([o["t"] for o in onsets if o["t"] > onset["t"]] + [end["t"] + 8000])
            window = [e for e in run if e["e"] == "tokens" and onset["t"] <= e["t"] <= next_onset]
            first_caption = next((e for e in window if e.get("ls") or e.get("fs")), None)
            first_translation = next((e for e in window if e.get("lt") or e.get("ft")), None)
            finals = [e for e in window if e.get("fs")]
            translations = [e for e in window if e.get("ft")]
            clip = {"scenario_clip": onset["clip"], "lost_ms": onset.get("lost_ms", 0)}
            heard = after(run, "clip.heard", onset["t"] - 1, until=onset["t"] + 1, pred=lambda e: e["clip"] == onset["clip"])
            if heard:
                clip["heard_delta_ms"] = heard.get("delta_ms")
            if end.get("peak_db") is not None:
                clip["peak_db"] = end["peak_db"]
            interrupted = any(e["e"] in ("captions.stop_requested", "mode.switch") and onset["t"] <= e["t"] <= end["t"] for e in run)
            expected = TEXTS.get(onset["clip"], "")
            if expected and not interrupted:
                heard = recognized_text(run, onset, end, min([o["t"] for o in onsets if o["t"] > onset["t"]] + [float("inf")]))
                clip["cer"] = cer(expected, heard)
                clip["heard"] = heard
            if first_caption:
                clip["onset_to_first_caption_ms"] = first_caption["t"] - onset["t"]
            if first_translation:
                clip["onset_to_first_translation_ms"] = first_translation["t"] - onset["t"]
            if finals:
                clip["end_to_final_caption_ms"] = max(0, finals[-1]["t"] - end["t"])
            if translations:
                clip["end_to_translation_done_ms"] = max(0, translations[-1]["t"] - end["t"])
            # My own held words are measured by release → sound instead.
            if not onset["clip"].startswith("me_"):
                for key in ("onset_to_first_caption_ms", "onset_to_first_translation_ms",
                            "end_to_final_caption_ms", "end_to_translation_done_ms"):
                    if key in clip:
                        m[key].append(clip[key])
            m["clips"].append(clip)

        for sound in (e for e in run if e["e"] == "speech.first_sound" and e.get("sinceRelease_ms") is not None):
            press = None
            for e in run:
                if e["e"] == "f2f.press" and e["t"] < sound["t"]:
                    press = e
            cold = press is not None and press.get("listening") is False
            m["release_to_sound_cold_ms" if cold else "release_to_sound_warm_ms"].append(sound["sinceRelease_ms"])

        for switch in (e for e in run if e["e"] == "mode.switch" and e.get("listening")):
            stopped = after(run, "captions.stopped", switch["t"])
            if stopped:
                m["mode_switch_to_stopped_ms"].append(stopped["t"] - switch["t"])

        m["player_stop_ms"] += [e["ms"] for e in run if e["e"] == "player.stop"]
        for h in (e for e in run if e["e"] == "hang"):
            (m["launch_hangs"] if h["t"] - launch_t < 3000 else m["hangs"]).append(h["ms"])
            m.setdefault("hang_details", []).append(f"{h['ms']:.0f} ms {hang_context(run, h)}")
        sent = [e.get("audio_sent_s", 0) for e in run if e["e"] == "captions.stopped"]
        if sent:
            m["audio_sent_s"] += max(sent)
    m["hang_max_ms"] = [max(m["hangs"])] if m["hangs"] else [0]
    m["hang_count"] = [len(m["hangs"])]
    m["launch_hang_max_ms"] = [max(m["launch_hangs"])] if m["launch_hangs"] else [0]
    return m


# A real iPhone (run.sh --device): what the simulator can't measure. Every
# time is on the phone's own clock. (label, stat)
DEVICE_METRICS = [
    ("press_to_shown_ms", "Press / Start → the screen reacts (“connecting”)", "median"),
    ("stop_to_shown_ms", "Stop → the screen reacts (“finishing”)", "median"),
    ("stop_to_mic_off_ms", "Stop → microphone and audio session off", "median"),
    ("request_to_sound_ms", "Sentence ready → first sound (not a cached replay)", "median"),
    ("mic_start_call_ms", "Starting the microphone on the main thread (none since 2.0.2)", "median"),
    ("touch_to_first_audio_ms", "Touch → microphone delivering audio (cold)", "median"),
    ("release_to_audible_ms", "Release → the phone's voice audible at its own microphone", "median"),
    ("first_sound_to_audible_ms", "Voice handed to the player → audible", "median"),
    ("speech_tail_ms", "Phone's voice still audible after playback ended (unmute at +300 ms)", "max"),
    ("stall_count", "Main-thread stalls 100–250 ms after launch", "max"),
    ("stall_max_ms", "Longest main-thread stall 100–250 ms after launch", "max"),
    ("schedule_error_ms", "Timing check: a click heard vs. scheduled (DeviceTests.testClockCalibration)", "median"),
    ("clock_rtt_ms", "Phone ↔ Mac clock sync round trip (best per sync)", "median"),
    ("speech_peak_db", "Speech level at the phone's microphone (peak, dBFS)", "median"),
    ("noise_floor_db", "Room noise floor at the phone's microphone (dBFS)", "median"),
]


def touch_time(e):
    """bar.down / bar.up carry how late they were handled: the touch's own time."""
    return e["t"] - (e.get("late_ms") or 0)


def device_metrics(events):
    m = {k: [] for k, _, _ in DEVICE_METRICS}
    m["cold_presses"] = []
    for run in launches(events):
        launch = next((e for e in run if e["e"] == "app.launch"), None)
        launch_t = launch["t"] if launch else run[0]["t"]
        # The microphone: each start, how long the caller was blocked, when audio came.
        for start in (e for e in run if e["e"] == "mic.start"):
            started = after(run, "mic.started", start["t"])
            first = after(run, "mic.first_chunk", start["t"])
            if started and started.get("main"):
                m["mic_start_call_ms"].append(started["ms"])
            trigger = None
            for e in run:
                if e["e"] in ("bar.down", "captions.start_tap") and start["t"] - 3000 <= e["t"] <= start["t"]:
                    trigger = e
            touched = (touch_time(trigger) if trigger["e"] == "bar.down" else trigger["t"]) if trigger else None
            # A permission prompt between the touch and the microphone isn't a cold press.
            if trigger and first and start["t"] - touched < 1000:
                m["touch_to_first_audio_ms"].append(first["audio_start"] - touched)
                m["cold_presses"].append({"trigger": trigger["e"], "mic_start_call_ms": started.get("ms") if started else None,
                                          "touch_to_first_audio_ms": round(first["audio_start"] - touched),
                                          "first_chunk_zero": first.get("zero")})
        # What the user sees: how long after a press or Stop the screen changes.
        for e in run:
            if e["e"] in ("bar.down", "captions.start_tap"):
                shown = after(run, "status", e["t"], until=e["t"] + 2000)
                asked = after(run, "captions.start_requested", e["t"], until=e["t"] + 1000)
                if asked and shown and shown.get("value") == "starting":
                    m["press_to_shown_ms"].append(shown["t"] - e["t"])
            elif e["e"] == "captions.stop_requested":
                shown = after(run, "status", e["t"], until=e["t"] + 2000)
                off = after(run, "audio.stop", e["t"], until=e["t"] + 3000)
                if shown:
                    m["stop_to_shown_ms"].append(shown["t"] - e["t"])
                if off:
                    m["stop_to_mic_off_ms"].append(off["t"] - e["t"])
            elif e["e"] == "speech.requested" and not e.get("cached"):
                sound = after(run, "speech.first_sound", e["t"], until=e["t"] + 8000)
                if sound:
                    m["request_to_sound_ms"].append(sound["t"] - e["t"])
        # Release → the voice: handed to the player, and audible at the phone's own microphone.
        for heard in (e for e in run if e["e"] == "speech.audible" and e.get("after_first_sound_ms") is not None):
            m["first_sound_to_audible_ms"].append(heard["after_first_sound_ms"])
            sound = None
            for e in run:
                if e["e"] == "speech.first_sound" and e["t"] <= heard["t"]:
                    sound = e
            if sound is None or sound.get("sinceRelease_ms") is None:
                continue  # a replay, not a release
            release = None
            for e in run:
                if e["e"] == "bar.up" and e["t"] <= sound["t"]:
                    release = e
            if release:
                m["release_to_audible_ms"].append(heard["t"] - touch_time(release))
        m["speech_tail_ms"] += [e["after_end_ms"] for e in run if e["e"] == "speech.tail" and e.get("after_end_ms") is not None]
        m["stall_count"].append(sum(1 for e in run if e["e"] == "stall" and e["t"] - launch_t >= 3000))
        m["stall_max_ms"] += [e["ms"] for e in run if e["e"] == "stall" and e["t"] - launch_t >= 3000]
        m["schedule_error_ms"] += [e["delta_ms"] for e in run if e["e"] == "clip.heard" and e.get("delta_ms") is not None
                                   and e.get("clip") == "click"]
        m["clock_rtt_ms"] += [e["rtt_ms"] for e in run if e["e"] == "clock.sync"]
        m["speech_peak_db"] += [e["peak_db"] for e in run if e["e"] == "clip.end" and e.get("peak_db") is not None
                                and e.get("clip") != "click"]
        # The room before anyone speaks: the first sound onset after each microphone start.
        for first in (e for e in run if e["e"] == "mic.first_chunk"):
            onset = after(run, "mic.sound_on", first["t"] - 200, until=first["t"] + 3000)
            if onset and onset.get("floor_db") is not None:
                m["noise_floor_db"].append(onset["floor_db"])
    m["stall_count"] = [sum(m["stall_count"])]
    return m


def stat(values, how):
    if not values:
        return None
    if how == "max":
        return max(values)
    return statistics.median(values)


def p90(values):
    if not values:
        return None
    s = sorted(values)
    return s[min(len(s) - 1, int(round(0.9 * (len(s) - 1))))]


# ---------------------------------------------------------------- tests

def xcresult_json(*args):
    out = subprocess.run(["xcrun", "xcresulttool", *args], capture_output=True, text=True)
    if out.returncode != 0:
        return None
    return json.loads(out.stdout)


def test_cases(bundle):
    tree = xcresult_json("get", "test-results", "tests", "--path", bundle)
    cases = []

    def walk(node, suite=None):
        if node.get("nodeType") == "Test Suite":
            suite = node.get("name")
        if node.get("nodeType") == "Test Case":
            messages, hits = [], []

            def collect(n):
                if n.get("nodeType") == "Failure Message":
                    messages.append(n.get("name", ""))
                if n.get("nodeType") == "Expected Failure":
                    hits.append(n.get("name", ""))
                for c in n.get("children", []):
                    collect(c)
            collect(node)
            cases.append({"suite": suite, "test": node.get("name", "").rstrip("()"), "result": node.get("result"),
                          "seconds": round(node.get("durationInSeconds", 0)), "messages": messages,
                          "known_hits": hits})
        for c in node.get("children", []):
            walk(c, suite)
    for n in (tree or {}).get("testNodes", []):
        walk(n)
    return cases


ATTACHMENT = re.compile(r"^(?P<variant>[^_]+)__(?P<test>.+?)__(?P<step>.+?)_\d+_[0-9A-F-]{36}(\.\w+)?$")


def export_screenshots(bundle, out_dir):
    shots = {}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["xcrun", "xcresulttool", "export", "attachments", "--path", bundle, "--output-path", tmp],
                       capture_output=True)
        manifest = os.path.join(tmp, "manifest.json")
        if not os.path.exists(manifest):
            return shots
        with open(manifest) as f:
            entries = json.load(f)
        for test in entries:
            for a in test.get("attachments", []):
                name = a.get("suggestedHumanReadableName", "")
                match = ATTACHMENT.match(name)
                if not match:
                    continue
                test_name = match["test"].replace("~", ".")
                ext = os.path.splitext(a["exportedFileName"])[1] or ".txt"
                dest_dir = os.path.join(out_dir, test_name)
                os.makedirs(dest_dir, exist_ok=True)
                dest = os.path.join(dest_dir, match["step"] + ext)
                shutil.copyfile(os.path.join(tmp, a["exportedFileName"]), dest)
                shots.setdefault(test_name, []).append(dest)
    for v in shots.values():
        v.sort()
    return shots


# ---------------------------------------------------------------- report

def fmt(v, unit="ms"):
    if v is None:
        return "–"
    if unit == "ms":
        return f"{v:,.0f}"
    return f"{v}"


def read_history(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--history", default=os.path.join(REPO, "docs", "selftest", "history.csv"))
    parser.add_argument("--no-history", action="store_true")
    parser.add_argument("--simulator", help="device mode: the simulator run (folder) to compare with")
    args = parser.parse_args()
    run_dir = os.path.abspath(args.run)
    with open(os.path.join(run_dir, "run.json")) as f:
        info = json.load(f)
    with open(os.path.join(HERE, "thresholds.json")) as f:
        thresholds = json.load(f)["metrics"]
    known = {}
    known_path = os.path.join(HERE, "known_issues.json")
    if os.path.exists(known_path):
        with open(known_path) as f:
            known = json.load(f)

    device_mode = info.get("mode") == "device"
    primary = "device" if device_mode else "main"
    variants_dir = os.path.join(run_dir, "variants")
    variants = sorted(os.listdir(variants_dir)) if os.path.isdir(variants_dir) else []
    all_cases, shots = [], {}
    per_scenario = {}
    pooled = {k: [] for k, _, _ in METRICS}
    device_pooled = {k: [] for k, _, _ in DEVICE_METRICS}
    routes = set()
    cold_presses, echo_checks, test_notes = [], [], {}
    audio_total = 0.0
    for variant in variants:
        vdir = os.path.join(variants_dir, variant)
        for bundle in sorted(x for x in os.listdir(vdir) if x.endswith(".xcresult")):
            for case in test_cases(os.path.join(vdir, bundle)):
                case["variant"] = variant
                all_cases.append(case)
            for test, files in export_screenshots(os.path.join(vdir, bundle),
                                                  os.path.join(run_dir, "screenshots", variant)).items():
                shots.setdefault((variant, test), []).extend(files)
        mdir = os.path.join(vdir, "metrics")
        if not os.path.isdir(mdir):
            continue
        for name in sorted(os.listdir(mdir)):
            if name.endswith(".test.jsonl") and variant == primary:
                notes = load_events(os.path.join(mdir, name))
                label = name[:-len(".test.jsonl")]
                test_notes[label] = notes
                cold_presses += [dict(n, scenario=label) for n in notes if n["e"] == "test.coldpress"]
                echo_checks += [dict(n, scenario=label) for n in notes if n["e"] == "test.echo"]
            if not name.endswith(".jsonl") or name.endswith(".test.jsonl"):
                continue
            events = load_events(os.path.join(mdir, name))
            m = scenario_metrics(events)
            label = name[:-len(".jsonl")]
            per_scenario[(variant, label)] = m
            audio_total += m["audio_sent_s"]
            if variant == primary:
                for k, _, _ in METRICS:
                    if k in ("hang_count",):
                        continue
                    pooled[k] += m[k]
                if device_mode:
                    routes.update(e.get("host", "?") for e in events if e["e"] == "hub.route")
                    d = device_metrics(events)
                    m["device"] = d
                    for k, _, _ in DEVICE_METRICS:
                        device_pooled[k] += d[k]
    device_pooled["stall_count"] = [sum(device_pooled["stall_count"])]
    pooled["hang_count"] = [sum(len(m["hangs"]) for (v, _), m in per_scenario.items() if v == primary)]
    all_hangs = [h for (v, _), m in per_scenario.items() if v == primary for h in m["hangs"]]
    pooled["hang_max_ms"] = [max(all_hangs)] if all_hangs else [0]
    launch_hangs = [h for (v, _), m in per_scenario.items() if v == primary for h in m["launch_hangs"]]
    pooled["launch_hang_max_ms"] = [max(launch_hangs)] if launch_hangs else [0]

    def shown(case):
        """Result as reported: a known bug hit inside a passing test is called out."""
        if case["result"] in ("Passed", "Expected Failure") and case["known_hits"]:
            return "Passed, known bug hit"
        return case["result"]

    def note(case):
        if case["result"] == "Failed":
            return "; ".join(m.replace("|", "/")[:240] for m in case["messages"][:3])
        if case["known_hits"]:
            return "; ".join(m.replace("|", "/")[:240] for m in case["known_hits"][:3])
        return ""

    passed = sum(1 for c in all_cases if c["result"] in ("Passed", "Expected Failure"))
    expected = sum(1 for c in all_cases if c["known_hits"])
    failed = sum(1 for c in all_cases if c["result"] == "Failed")

    history = [h for h in read_history(args.history) if h.get("run") != info["run"]]  # not this run itself
    previous = next((h for h in reversed(history) if h.get("mode") == info["mode"]), None)
    if previous is None and not device_mode:
        previous = history[-1] if history else None
    # A real iPhone's numbers next to the latest simulator run's.
    simulator = None
    if device_mode and args.simulator and os.path.exists(os.path.join(args.simulator, "summary.json")):
        with open(os.path.join(args.simulator, "summary.json")) as f:
            simulator = json.load(f)["summary"]
    elif device_mode:
        simulator = next((h for h in reversed(history) if h.get("mode") in ("quick", "full")), None)

    summary = {"run": info["run"], "commit": info["commit"], "version": info["version"], "build": info["build"],
               "mode": info["mode"], "passed": passed, "failed": failed, "known_failures": expected,
               "audio_sent_s": round(audio_total, 1)}
    rows = []
    misses = []
    for key, label, how in METRICS:
        values = pooled[key]
        value = stat(values, how)
        summary[key] = None if value is None else round(value)
        limit = thresholds.get(key, {}).get("max")
        prev = previous.get(key) if previous else None
        prev = float(prev) if prev not in (None, "", "None") else None
        status = []
        if value is not None and limit is not None and value > limit:
            status.append("over threshold")
        # Small absolute changes (< 50 ms) aren't regressions, whatever the %.
        if value is not None and prev is not None and prev > 0 and value > prev * 1.2 and value - prev >= 50:
            status.append(f"+{(value / prev - 1) * 100:.0f}% vs previous")
        if status:
            misses.append(f"{label}: {fmt(value)} ({', '.join(status)})")
        sim = simulator.get(key) if simulator else None
        sim = float(sim) if sim not in (None, "", "None") else None
        rows.append({"key": key, "label": label, "stat": how, "n": len(values), "value": value,
                     "p90": p90(values) if how == "median" else None, "max": max(values) if values else None,
                     "limit": limit, "previous": prev, "simulator": sim, "status": "; ".join(status) or "ok"})
    device_rows = []
    for key, label, how in (DEVICE_METRICS if device_mode else []):
        values = device_pooled[key]
        value = stat(values, how)
        summary[key] = None if value is None else round(value, 1)
        device_rows.append({"key": key, "label": label, "stat": how, "n": len(values), "value": value,
                            "p90": p90(values) if how == "median" else None,
                            "min": min(values) if values else None, "max": max(values) if values else None})

    with open(os.path.join(run_dir, "summary.json"), "w") as f:
        json.dump({"summary": summary, "metrics": rows, "device_metrics": device_rows, "cold_presses": cold_presses,
                   "echo_checks": echo_checks, "tests": all_cases,
                   "scenarios": {f"{v}/{k}": {kk: vv for kk, vv in m.items()} for (v, k), m in per_scenario.items()}},
                  f, indent=2, ensure_ascii=False, default=str)

    # ---- report.md
    md = []
    md.append(f"# CatchLine self-test — {info['version']} ({info['build']}) — {info['run']}\n")
    md.append(f"- Commit: `{info['commit']}` on `{info['branch']}`{' (uncommitted changes)' if info.get('dirty') else ''}")
    md.append(f"- Mode: **{info['mode']}** · devices: {', '.join(info.get('devices', []))} · took {info.get('minutes', '?')} min")
    md.append(f"- Result: **{passed} passed, {failed} failed** ({expected} hit a known app bug) · audio sent to Soniox: {audio_total:.0f} s")
    md.append(f"- Previous run compared: {previous['run'] if previous else 'none'}\n")
    if device_mode:
        snd, load_ = info.get("sound", {}), info.get("mac_load", {})
        md.append(f"- Real iPhone: {', '.join(info.get('devices', []))}. Speech from the Mac's “{snd.get('speaker')}” at volume "
                  f"{snd.get('volume_during_run')} (before the run {snd.get('volume_before')}, muted {snd.get('muted_before')}; "
                  f"{'restored' if snd.get('restored') else 'unchanged'}); {snd.get('distance')}.")
        wifi = info.get("network", {}).get("mac")
        paths = ", ".join(f"{r} ({'Wi-Fi' if r == wifi else 'USB, the Mac’s Internet Sharing'})" for r in sorted(routes)) or "–"
        md.append(f"- Mac load average (1/5/15 min): start {load_.get('start')} · end {load_.get('end')}. "
                  f"The app reached the Mac at: {paths}; its Soniox traffic took the same way out.")
        md.append(f"- Simulator run compared: {simulator['run'] if simulator else 'none'}\n")
    if misses:
        md.append("**Flags:** " + "; ".join(misses) + "\n")
    md.append("## Scenarios\n")
    md.append("| Device | Scenario | Result | Time | Notes |")
    md.append("|---|---|---|---|---|")
    for c in all_cases:
        name = f"{c['suite']}.{c['test']}"
        md.append(f"| {c['variant']} | {name} | {shown(c)} | {c['seconds']} s | {note(c)} |")
    findings = known.get("findings", [])
    if findings:
        md.append("\n## App findings (known; the self-test doesn't change the app)\n")
        for f in findings:
            md.append(f"- **{f['title']}** — {f['detail']} Where: {f['where']}. Evidence: {f['evidence']}.")
    md.append(f"\n## Speed ({'real iPhone' if device_mode else 'main device'})\n")
    md.append("Thresholds: tools/selftest/thresholds.json. Flags: over threshold, or > 20 % (and ≥ 50 ms) slower than the previous run.\n")
    if device_mode:
        md.append("On the iPhone the speech travels through the air from the Mac's speaker, so “speech starts” is when it "
                  "reaches the phone (scheduled on the Mac, checked against the phone's own microphone). The thresholds were "
                  "set on the simulator; the Simulator column is the latest simulator run.\n")
        md.append("| Metric | Stat | n | iPhone (ms) | p90 | Max | Simulator | Threshold | Previous (device) | Status |")
        md.append("|---|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            md.append(f"| {r['label']} | {r['stat']} | {r['n']} | {fmt(r['value'])} | {fmt(r['p90'])} | {fmt(r['max'])} | "
                      f"{fmt(r['simulator'])} | {fmt(r['limit'])} | {fmt(r['previous'])} | {r['status']} |")
        md.append("\n### Only on the iPhone\n")
        md.append("| Metric | Stat | n | Value | p90 | Min | Max |")
        md.append("|---|---|---|---|---|---|---|")
        for r in device_rows:
            md.append(f"| {r['label']} | {r['stat']} | {r['n']} | {fmt(r['value'])} | {fmt(r['p90'])} | {fmt(r['min'])} | {fmt(r['max'])} |")
        if cold_presses:
            md.append("\n### Cold presses: when the speech starts vs. the microphone (DeviceTests.testColdPressFirstWord)\n")
            md.append("| # | Speech scheduled | Mic start (ms) | Touch → mic audio (ms) | Speech after touch (ms) | "
                      "Speech after mic (ms) | Lost (ms) | First word “你好” | CER | Heard |")
            md.append("|---|---|---|---|---|---|---|---|---|---|")
            for c in cold_presses:
                cer_ = c.get("cer")
                md.append(f"| {c.get('i', 0) + 1} | {c.get('trigger')} + {c.get('delay')} s | {fmt(c.get('mic_start_call_ms'))} | "
                          f"{fmt(c.get('touch_to_first_audio_ms'))} | {fmt(c.get('onset_after_touch_ms'))} | "
                          f"{fmt(c.get('onset_after_mic_ms'))} | {fmt(c.get('lost_ms'))} | {'yes' if c.get('first_word') else '**no**'} | "
                          f"{'–' if cer_ is None else f'{cer_ * 100:.0f} %'} | {str(c.get('text', '')).replace('|', '/')} |")
        if echo_checks:
            md.append("\n### The phone's own voice (DeviceTests.testOwnVoiceIsNotCaptioned)\n")
            for c in echo_checks:
                md.append(f"- Said “{c.get('spoken')}”; caption rows from it: {c.get('their_rows') or 'none'}; "
                          f"speech recognized after it started: {c.get('later_speech') or 'none'}.")
    else:
        md.append("| Metric | Stat | n | Value (ms) | p90 | Max | Threshold | Previous | Status |")
        md.append("|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            md.append(f"| {r['label']} | {r['stat']} | {r['n']} | {fmt(r['value'])} | {fmt(r['p90'])} | {fmt(r['max'])} | "
                      f"{fmt(r['limit'])} | {fmt(r['previous'])} | {r['status']} |")
    md.append(f"\n## Per clip ({'real iPhone' if device_mode else 'main device'})\n")
    if device_mode:
        over = [c for (v, _), m in per_scenario.items() if v == primary for c in m["clips"] if c.get("cer", 0) > MAX_CER]
        heard = [c for (v, _), m in per_scenario.items() if v == primary for c in m["clips"] if "cer" in c]
        md.append(f"Recognition accuracy: character error rate against the clip's script (sentences.json). Through the air it "
                  f"is reported, not asserted (the simulator asserts ≤ {int(MAX_CER * 100)} %): {len(over)} of {len(heard)} "
                  f"clips over {int(MAX_CER * 100)} % this run. – = not checked (clip cut short).\n")
    else:
        md.append(f"Recognition accuracy: character error rate of the recognized speech against the clip's script "
                  f"(sentences.json); the tests fail above {int(MAX_CER * 100)} %. – = not checked (clip cut short).\n")
    if device_mode:
        md.append("Onsets are when the Mac scheduled the speech to be heard, on the phone's clock (the click calibration "
                  "above: right to about ±20 ms). First sound Δ: the first sound the phone's microphone picked up near "
                  "that onset, minus the onset; it runs early for speech with a soft start, or right after the microphone "
                  "opened (its own start-up noise), so it's a sanity check only. Peak: the speech level at the phone (dBFS).\n")
    md.append("| Scenario | Clip | Lost at start | Onset → caption | Onset → translation | End → final | End → translation done | Recognition (CER) | Recognized |"
              + (" First sound Δ | Peak |" if device_mode else ""))
    md.append("|---|---|---|---|---|---|---|---|---|" + ("---|---|" if device_mode else ""))
    for (v, label), m in sorted(per_scenario.items()):
        if v != primary:
            continue
        for c in m["clips"]:
            acc = "–"
            if "cer" in c:
                acc = f"{c['cer'] * 100:.0f} %" + (" **over**" if c["cer"] > MAX_CER else "")
            heard = c.get("heard", "").strip().replace("|", "/")
            if len(heard) > 60:
                heard = heard[:57] + "…"
            md.append(f"| {label} | {c['scenario_clip']} | {fmt(c.get('lost_ms'))} | {fmt(c.get('onset_to_first_caption_ms'))} | "
                      f"{fmt(c.get('onset_to_first_translation_ms'))} | {fmt(c.get('end_to_final_caption_ms'))} | "
                      f"{fmt(c.get('end_to_translation_done_ms'))} | {acc} | {heard} |"
                      + (f" {fmt(c.get('heard_delta_ms'))} | {fmt(c.get('peak_db'), '')} |" if device_mode else ""))
    md.append("\n## Hangs (> 250 ms, main thread)\n")
    for (v, label), m in sorted(per_scenario.items()):
        if m["hangs"] or m["launch_hangs"]:
            md.append(f"- {v} / {label}: launch {m['launch_hangs'] or '–'}, after launch {m['hangs'] or '–'}")
            if device_mode and m.get("hang_details"):
                md.append("  - " + "; ".join(m["hang_details"]))
    md.append("\n## Screenshots\n")
    md.append("See index.html in this folder (grouped by device and scenario).")
    for (v, test), files in sorted(shots.items()):
        md.append(f"- {v} / {test}: " + ", ".join(os.path.relpath(f, run_dir) for f in files if f.endswith(".png")))
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    # ---- index.html
    h = []
    h.append("<!doctype html><meta charset=utf-8><title>CatchLine self-test</title><style>"
             "body{font:14px -apple-system,system-ui,sans-serif;margin:24px;color:#222}"
             "table{border-collapse:collapse;margin:8px 0 24px}td,th{border:1px solid #ddd;padding:4px 8px;text-align:left;vertical-align:top}"
             ".Passed{color:#137333}.Failed{color:#c5221f;font-weight:600}.Known{color:#b06000}"
             ".grid{display:flex;flex-wrap:wrap;gap:12px}.grid figure{margin:0;width:200px}"
             ".grid img{width:200px;border:1px solid #ccc;border-radius:8px}figcaption{font-size:12px;color:#555}"
             ".flag{color:#c5221f}</style>")
    h.append(f"<h1>CatchLine self-test · {html.escape(info['version'])} ({html.escape(info['build'])}) · {html.escape(info['run'])}</h1>")
    h.append(f"<p>Commit <code>{html.escape(info['commit'])}</code> on {html.escape(info['branch'])} · mode {info['mode']} · "
             f"<b>{passed} passed, {failed} failed</b> ({expected} hit a known app bug) · audio sent to Soniox {audio_total:.0f} s</p>")
    if misses:
        h.append("<p class=flag>" + "<br>".join(html.escape(x) for x in misses) + "</p>")
    h.append("<h2>Scenarios</h2><table><tr><th>Device<th>Scenario<th>Result<th>Time<th>Notes")
    for c in all_cases:
        name = f"{c['suite']}.{c['test']}"
        result = shown(c)
        cls = "Known" if "known" in result else result
        h.append(f"<tr><td>{c['variant']}<td><a href='#{html.escape(c['variant'] + '-' + name)}'>{html.escape(name)}</a>"
                 f"<td class='{cls}'>{result}<td>{c['seconds']} s<td>{html.escape(note(c))}")
    if findings:
        h.append("</table><h2>App findings</h2><ul>")
        for f in findings:
            h.append(f"<li><b>{html.escape(f['title'])}</b> — {html.escape(f['detail'])} <i>Where:</i> {html.escape(f['where'])}. "
                     f"<i>Evidence:</i> {html.escape(f['evidence'])}.</li>")
        h.append("</ul><table style='display:none'>")
    h.append("</table><h2>Speed</h2><table><tr><th>Metric<th>Stat<th>n<th>Value (ms)<th>p90<th>Max<th>Threshold<th>Previous<th>Status")
    for r in rows:
        cls = "Failed" if r["status"] != "ok" else ""
        h.append(f"<tr><td>{html.escape(r['label'])}<td>{r['stat']}<td>{r['n']}<td>{fmt(r['value'])}<td>{fmt(r['p90'])}"
                 f"<td>{fmt(r['max'])}<td>{fmt(r['limit'])}<td>{fmt(r['previous'])}<td class='{cls}'>{html.escape(r['status'])}")
    h.append("</table><h2>Screenshots</h2>")
    for (v, test), files in sorted(shots.items()):
        h.append(f"<h3 id='{html.escape(v + '-' + test)}'>{html.escape(v)} · {html.escape(test)}</h3><div class=grid>")
        for path in files:
            rel = os.path.relpath(path, run_dir)
            caption = html.escape(os.path.splitext(os.path.basename(path))[0])
            if path.endswith(".png"):
                h.append(f"<figure><a href='{rel}'><img loading=lazy src='{rel}'></a><figcaption>{caption}</figcaption></figure>")
            else:
                h.append(f"<figure><a href='{rel}'>{caption}</a></figure>")
        h.append("</div>")
    with open(os.path.join(run_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write("\n".join(h))

    if not args.no_history:
        os.makedirs(os.path.dirname(args.history), exist_ok=True)
        new = not os.path.exists(args.history)
        with open(args.history, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=HISTORY_FIELDS, extrasaction="ignore")
            if new:
                writer.writeheader()
            writer.writerow(summary)
    print(os.path.join(run_dir, "report.md"))
    print(f"{passed} passed, {failed} failed ({expected} hit a known app bug)")
    for x in misses:
        print("FLAG:", x)
    return 1 if failed or not all_cases else 0


if __name__ == "__main__":
    raise SystemExit(main())
