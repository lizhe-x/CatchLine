"""Fake "Try it" endpoint and fake speech WebSocket, for looking at the home page block locally (website/README.md,
试用功能). Nothing leaves this machine: no Turnstile, no AWS, no Soniox.

Usage:
  python3 -I website/tools/fake_demo_api.py [--port 8788] [--scenario ok]
  CATCHLINE_DEMO_API=http://127.0.0.1:8788/ CATCHLINE_TURNSTILE_SITE_KEY=fake python3 -I website/tools/serve_site.py

Scenarios (what POST / answers, and what the WebSocket does):
  ok            200 with a key; the WebSocket captions a scripted sentence as audio arrives and stops at maxSeconds
  ip_limit      429 {"error": "ip_daily_limit"}
  site_limit    429 {"error": "site_daily_limit"}
  verify_fail   403 {"error": "verification_failed"}
  service       502 {"error": "upstream_error"}
  drop          200, then the WebSocket closes without a word after 3 seconds (network cut)
The answer counts down remainingToday from 3 like the real endpoint. Standard library only.
"""
import argparse, base64, hashlib, http.server, json, socket, struct, threading, time

ap = argparse.ArgumentParser()
ap.add_argument('--port', type=int, default=8788)
ap.add_argument('--scenario', default='ok', choices=['ok', 'ip_limit', 'site_limit', 'verify_fail', 'service', 'drop'])
a = ap.parse_args()
MAX_SECONDS = 15
state = {'left': 3}
lock = threading.Lock()

SCRIPT = [  # (original word, translation so far after it), revealed as audio comes in
    ('Hi,', '嗨，'), (' this', '嗨，这'), (' is', '嗨，这是'), (' a', '嗨，这是一个'), (' quick', '嗨，这是一个快速'),
    (' test', '嗨，这是一个快速测试'), (' of', '嗨，这是一个快速测试'), (' live', '嗨，这是一个实时'),
    (' captions.', '嗨，这是一个实时字幕的快速测试。'),
]


def ws_send(sock, text):
    data = text.encode()
    n = len(data)
    head = bytes([0x81]) + (bytes([n]) if n < 126 else bytes([126]) + struct.pack('>H', n) if n < 65536
                            else bytes([127]) + struct.pack('>Q', n))
    sock.sendall(head + data)


def ws_recv(sock):
    """-> (opcode, payload) or (None, None) when the socket is gone."""
    def exact(k):
        buf = b''
        while len(buf) < k:
            chunk = sock.recv(k - len(buf))
            if not chunk:
                raise ConnectionError
            buf += chunk
        return buf
    try:
        b1, b2 = exact(2)
        n = b2 & 0x7F
        if n == 126:
            n = struct.unpack('>H', exact(2))[0]
        elif n == 127:
            n = struct.unpack('>Q', exact(8))[0]
        mask = exact(4) if b2 & 0x80 else b'\0\0\0\0'
        data = bytes(c ^ mask[i % 4] for i, c in enumerate(exact(n)))
        return b1 & 0x0F, data
    except (ConnectionError, OSError):
        return None, None


def captions(sock):
    op, cfg = ws_recv(sock)
    if op != 1:
        return
    print('config', json.loads(cfg), flush=True)
    opened, audio, shown, sent = time.time(), 0, 0, 0
    sock.settimeout(0.5)
    while True:
        if a.scenario == 'drop' and time.time() - opened > 3:
            sock.close()  # no close frame: looks like a network cut
            return
        if time.time() - opened > MAX_SECONDS + 1:
            break  # the real service ends the stream at the cap
        try:
            op, data = ws_recv(sock)
        except socket.timeout:
            continue
        if op is None or op == 8:
            return
        if op == 1 and data == b'':
            break  # client asked to finish
        if op == 2:
            audio += len(data)
            words = min(len(SCRIPT), int(audio / 32000 / 0.6))  # one word per 0.6 s of 16 kHz Int16 audio
            if words > shown:
                shown = words
                fin = max(0, words - 3)  # last three words still non-final
                toks = [{'text': w, 'is_final': i < fin, 'translation_status': 'original'} for i, (w, _) in
                        enumerate(SCRIPT[:words])]
                toks.append({'text': SCRIPT[words - 1][1], 'is_final': False, 'translation_status': 'translation'})
                # the client keeps final tokens, so send each final word only once
                toks = [t for i, t in enumerate(toks) if not (t['is_final'] and i < sent)]
                sent = fin
                ws_send(sock, json.dumps({'tokens': toks}))
    rest = [{'text': w, 'is_final': True, 'translation_status': 'original'} for w, _ in SCRIPT[sent:shown]]
    if shown:
        rest.append({'text': SCRIPT[shown - 1][1], 'is_final': True, 'translation_status': 'translation'})
    ws_send(sock, json.dumps({'tokens': rest}))
    ws_send(sock, json.dumps({'tokens': [], 'finished': True}))
    sock.sendall(bytes([0x88, 0]))


class H(http.server.BaseHTTPRequestHandler):
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', self.headers.get('Origin') or '*')
        self.send_header('Access-Control-Allow-Methods', 'POST')
        self.send_header('Access-Control-Allow-Headers', 'content-type')

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.end_headers()

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        time.sleep(0.4)
        fixed = {'ip_limit': (429, 'ip_daily_limit'), 'site_limit': (429, 'site_daily_limit'),
                 'verify_fail': (403, 'verification_failed'), 'service': (502, 'upstream_error')}
        if a.scenario in fixed:
            code, body = fixed[a.scenario][0], {'error': fixed[a.scenario][1]}
        else:
            with lock:
                if state['left'] <= 0:
                    code, body = 429, {'error': 'ip_daily_limit'}
                else:
                    state['left'] -= 1
                    code, body = 200, {'apiKey': 'fake-key', 'expiresAt': '2099-01-01T00:00:00Z',
                                       'websocketUrl': f'ws://127.0.0.1:{a.port}/ws', 'model': 'stt-rt-v5',
                                       'maxSeconds': MAX_SECONDS, 'remainingToday': state['left']}
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        key = self.headers.get('Sec-WebSocket-Key')
        if self.path != '/ws' or not key:
            self.send_response(404)
            self.end_headers()
            return
        accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()
        self.send_response(101)
        self.send_header('Upgrade', 'websocket')
        self.send_header('Connection', 'Upgrade')
        self.send_header('Sec-WebSocket-Accept', accept)
        # try-demo.js sends the key as the protocols list; a browser drops the connection unless one entry is echoed.
        if 'soniox-api-key' in [p.strip() for p in self.headers.get('Sec-WebSocket-Protocol', '').split(',')]:
            self.send_header('Sec-WebSocket-Protocol', 'soniox-api-key')
        self.end_headers()
        self.wfile.flush()
        captions(self.connection)
        self.close_connection = True


print(f'Fake demo API ({a.scenario}) on http://127.0.0.1:{a.port}/', flush=True)
http.server.ThreadingHTTPServer(('127.0.0.1', a.port), H).serve_forever()
