#!/usr/bin/env python3
"""The Mac's side of the device self-test (phase 2, docs/selftest/README.md).

Runs for the length of one `run.sh --device` run, on the local network only:

    /<token>/api/...   the app's backend: forwarded to the local mock
                       (web/vite.config.ts on 127.0.0.1), which mints
                       short-lived Soniox keys from the repo's .env
    /<token>/clock     this Mac's monotonic clock (ms), for the phone's clock sync
    /<token>/play      play a clip (only from the clips folders) so that its
                       first sample is heard at a given Mac time; answers with
                       when it will be heard
    /<token>/events    the app's probe lines: a live copy, <out>/<label>.jsonl
    /<token>/music     a page with a PLAY button, for Safari on the phone: "another
                       app plays something" (DeviceTests.testOpeningTheAppLeavesMusicAlone)

Anything without the run's token gets 404. It binds the given private
addresses only (never 0.0.0.0): the Mac's Wi-Fi/LAN address and, if the Mac
shares its connection over USB (a bridge interface), that one too, so a phone
whose Wi-Fi is off for the app still gets through. Nothing is reachable from
the internet.

The clips come out of one output device through tools/selftest/speaker.swift
(`selftest-speaker serve <device>`), scheduled on the same monotonic clock.

Usage: device_hub.py --bind IP[,IP…] --port N --token T --mock URL --clips DIR[,DIR…]
                     --out DIR --speaker BIN --device NAME
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


MUSIC_PAGE = b"""<!doctype html><meta name=viewport content="width=device-width"><title>CatchLine self-test</title>
<button id=p style="font-size:40px;padding:40px" onclick="a.play().then(()=>p.textContent='PLAYING N')">PLAY N</button>
<audio id=a loop src="music.wav"></audio>"""


def mono_ms():
    # CLOCK_UPTIME_RAW: the speaker's clock (mach_absolute_time in ns). Not
    # time.monotonic(): Apple's Python 3.9 counts that from process start.
    return time.clock_gettime_ns(time.CLOCK_UPTIME_RAW) / 1e6


class Speaker:
    """selftest-speaker serve: one process, commands on stdin, answers on stdout."""

    def __init__(self, binary, device, log):
        self.log = log
        self.proc = subprocess.Popen([binary, "serve", device], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, bufsize=1)
        ready = self.proc.stdout.readline().split()
        if not ready or ready[0] != "ready":
            raise SystemExit(f"speaker didn't start: {ready}")
        self.latency_ms = int(ready[1]) / 1e6
        skew = int(ready[2]) / 1e6 - mono_ms()
        # Same clock (CLOCK_UPTIME_RAW): only the time between the two reads.
        if abs(skew) > 50:
            raise SystemExit(f"speaker clock differs from Python's by {skew:.1f} ms")
        self.lock = threading.Lock()
        self.waiting = {}
        self.next_id = 0
        threading.Thread(target=self._read, daemon=True).start()
        log({"e": "speaker.ready", "device": device, "latency_ms": round(self.latency_ms, 1), "skew_ms": round(skew, 2)})

    def _read(self):
        for line in self.proc.stdout:
            parts = line.split()
            if not parts:
                continue
            kind, ident = parts[0], parts[1] if len(parts) > 1 else "-"
            if kind == "done":
                self.log({"e": "speaker.done", "id": ident, "end": int(parts[2]) / 1e6})
                continue
            with self.lock:
                slot = self.waiting.pop(ident, None)
            if slot:
                slot["reply"] = parts
                slot["event"].set()
            else:
                self.log({"e": "speaker.unexpected", "line": line.strip()})

    def play(self, path, at_ms):
        with self.lock:
            self.next_id += 1
            ident = str(self.next_id)
            slot = {"event": threading.Event(), "reply": None}
            self.waiting[ident] = slot
            self.proc.stdin.write(f"play {ident} {path} {int(at_ms * 1e6)}\n")
            self.proc.stdin.flush()
        if not slot["event"].wait(3) or slot["reply"][0] != "ok":
            return None, ident, slot["reply"]
        return int(slot["reply"][2]) / 1e6, ident, None

    def close(self):
        try:
            self.proc.stdin.write("quit\n")
            self.proc.stdin.flush()
            self.proc.wait(3)
        except Exception:
            self.proc.kill()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--mock", required=True)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--speaker", required=True)
    parser.add_argument("--device", default="Mac mini Speakers")
    args = parser.parse_args()
    binds = [b for b in args.bind.split(",") if b]
    if not binds or any(b in ("0.0.0.0", "::") for b in binds):
        raise SystemExit("bind private addresses, not all of them")
    os.makedirs(args.out, exist_ok=True)
    clips = [os.path.realpath(c) for c in args.clips.split(",") if c]
    prefix = f"/{args.token}/"
    log_lock = threading.Lock()
    hub_log = open(os.path.join(args.out, "hub.jsonl"), "a", buffering=1)

    def log(entry):
        entry.setdefault("t", mono_ms())
        with log_lock:
            hub_log.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")

    speaker = Speaker(args.speaker, args.device, log)
    files = {}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # keep-alive: the clock sync wants short round trips

        def log_message(self, *a):  # quiet; hub.jsonl has what matters (never the token)
            pass

        def reply(self, status, body=b"{}", content_type="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, obj, status=200):
            self.reply(status, json.dumps(obj).encode())

        def body(self):
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def route(self):
            if not self.path.startswith(prefix):
                self.body()
                return None
            return self.path[len(prefix):]

        def do_GET(self):
            path = self.route()
            if path == "clock":
                return self.json_reply({"mac": mono_ms()})
            if path is not None and path.startswith("music?"):
                number = "".join(c for c in path if c.isdigit())[:9]  # this run's button, not an old tab's
                return self.reply(200, MUSIC_PAGE.replace(b" N", b" " + number.encode()), "text/html; charset=utf-8")
            if path == "music.wav":
                for folder in clips:
                    file = os.path.join(folder, "en_lecture.wav")
                    if os.path.isfile(file):
                        with open(file, "rb") as f:
                            return self.reply(200, f.read(), "audio/wav")
            if path is not None and path.startswith("api/"):
                return self.proxy("GET", path, b"")
            self.reply(404)

        def do_POST(self):
            path = self.route()
            if path is None:
                return self.reply(404)
            data = self.body()
            if path.startswith("api/"):
                return self.proxy("POST", path, data)
            try:
                obj = json.loads(data or b"{}")
            except ValueError:
                return self.reply(400)
            if path == "events":
                return self.events(obj)
            if path == "play":
                return self.play(obj)
            self.reply(404)

        def events(self, obj):
            label = os.path.basename(str(obj.get("label") or "unlabelled"))
            lines = obj.get("lines") or []
            with log_lock:
                f = files.get(label)
                if f is None:
                    f = files[label] = open(os.path.join(args.out, label + ".jsonl"), "a", buffering=1)
                for line in lines:
                    f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
            self.json_reply({"ok": len(lines)})

        def play(self, obj):
            path = os.path.realpath(str(obj.get("file", "")))
            if not any(path.startswith(c + os.sep) for c in clips) or not path.endswith(".wav") or not os.path.isfile(path):
                log({"e": "play.refused", "file": obj.get("file")})
                return self.reply(403)
            asked = float(obj.get("at") or 0)
            received = mono_ms()
            start, ident, error = speaker.play(path, asked)
            if start is None:
                log({"e": "play.failed", "clip": obj.get("clip"), "error": error})
                return self.reply(500)
            log({"e": "play", "id": ident, "clip": obj.get("clip"), "label": obj.get("label"), "asked": asked,
                 "start": start, "received": received, "late_ms": round(start - asked, 1),
                 "lead_ms": round(asked - received, 1), "client": self.client_address[0]})
            self.json_reply({"start": start, "latency": speaker.latency_ms})

        def proxy(self, method, path, data):
            request = urllib.request.Request(args.mock.rstrip("/") + "/" + path, data=data if method == "POST" else None,
                                             method=method)
            request.add_header("Content-Type", self.headers.get("Content-Type") or "application/json")
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status, body = response.status, response.read()
            except urllib.error.HTTPError as error:
                status, body = error.code, error.read()
            except Exception as error:  # the mock is down
                log({"e": "proxy.failed", "path": path, "error": str(error)})
                return self.reply(502)
            log({"e": "api", "path": path, "status": status, "client": self.client_address[0]})
            self.reply(status, body)

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)  # run.sh's cleanup: close the speaker too
    servers = []
    for address in binds:
        server = ThreadingHTTPServer((address, args.port), Handler)
        server.daemon_threads = True
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    log({"e": "hub.start", "bind": binds, "port": args.port})
    print(f"hub on {', '.join(f'http://{b}:{args.port}/<token>/' for b in binds)} · speaker {args.device} "
          f"(latency {speaker.latency_ms:.1f} ms)", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        for server in servers:
            server.shutdown()
        speaker.close()
        log({"e": "hub.stop"})


if __name__ == "__main__":
    sys.exit(main())
