#!/usr/bin/env python3
"""노트북 중계 서버: 휴대폰 ──Wi-Fi── 노트북 ──USB── 아두이노 (macOS, 추가 설치 없음)

    python3 bridge.py            # 휴대폰에서 화면에 표시된 주소를 엽니다.

화면(prototype/index.html)은 고치지 않고, 내보낼 때 Web Serial을 흉내 내는 코드를 끼워 넣습니다.
"""
import argparse, glob, gzip, json, os, queue, re, select, socket, subprocess, termios, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PAGE = Path(__file__).resolve().parent / 'prototype' / 'index.html'
READING = re.compile(r'^\s*-?\d+(\.\d+)?\s*,\s*\d+(\.\d+)?\s*$')
COMMAND = re.compile(r'^([IO]\d{1,5}|H|X)$')

# 브라우저의 navigator.serial 자리에, 이 서버로 통신하는 가짜 포트를 넣습니다.
SHIM = '''<script>
(() => {
  const id = Math.random().toString(36).slice(2);
  let touched = -1e9;                          // 마지막으로 이 화면을 만진 시각
  let sent = 0;                                // 명령 순번
  for (const type of ['pointerdown', 'keydown']) addEventListener(type, () => { touched = performance.now(); }, true);
  const port = {
    async open() {
      const encoder = new TextEncoder(), decoder = new TextDecoder();
      this.readable = new ReadableStream({ start(stream) {
        new EventSource(`/events?id=${id}`).onmessage = e => stream.enqueue(encoder.encode(e.data + '\\n'));
      } });
      this.writable = new WritableStream({ write(chunk) {
        const active = performance.now() - touched < 1500 ? 1 : 0;
        // 응답을 기다리지 않습니다. 인터넷(터널)을 거치면 왕복이 길어 촛불 효과가 늘어집니다.
        fetch(`/led?id=${id}&active=${active}&n=${++sent}`, { method: 'POST', body: decoder.decode(chunk) }).catch(() => {});
      } });
    },
  };
  Object.defineProperty(navigator, 'serial', { value: { getPorts: async () => [port], requestPort: async () => port } });
})();
</script>
'''

# 터널로 접속하면 이미지를 터널 대신 GitHub Pages에서 받게 합니다. (무료 터널은 느립니다.)
PUBLIC = 'https://lipadung.github.io/genie-lamp/src/'
SIZES = [(123, 234), (202, 227), (167, 199), (150, 150), (201, 330), (201, 201), (201, 265), (126, 143), (137, 459), (98, 330)]
IMAGES = {'__BIGGLOW__': 'd110111e911e4b65.png', '__BIGSTAR__': '6b994410d4a0113e.svg', '__STARGLOW__': '9fcce9de75ffe86b.png',
          '__STAR__': '7bf02b2d09bc27f6.svg', '__GLITTER__': 'glitter.webp', '__MOON__': '1f65fefdb1e97725.svg'}


def light_page():
    page = (PAGE.parent.parent / 'src' / 'template.html').read_text(encoding='utf-8')
    for mark, file in IMAGES.items():
        page = page.replace(mark, f'{PUBLIC}chat_assets/{file}')
    assets = [[f'{PUBLIC}hi/{i}.png', w, h] for i, (w, h) in enumerate(SIZES, 1)]
    return page.replace('__ASSETS__', json.dumps(assets))


lock = threading.Lock()
clients = {}          # id → 센서값을 기다리는 큐
owner = None          # 조명을 조작 중인 화면 (마지막으로 만진 화면)
latest = {}           # id → 마지막으로 전달한 명령 순번
serial_fd = None


def open_serial(path):
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    attr = termios.tcgetattr(fd)
    attr[0] = attr[1] = attr[3] = 0                            # 입출력 가공 없음
    attr[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
    attr[4] = attr[5] = termios.B9600
    attr[6][termios.VMIN] = attr[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, attr)
    return fd


def serial_loop(wanted):
    global serial_fd
    said = None
    def say(text):                                             # 같은 안내는 한 번만
        nonlocal said
        if text != said:
            print(text, flush=True)
            said = text

    while True:
        path = wanted or next(iter(sorted(glob.glob('/dev/cu.usbserial*') + glob.glob('/dev/cu.usbmodem*'))), None)
        if not path:
            say('아두이노를 찾는 중입니다. USB 연결을 확인해 주세요.')
            time.sleep(2)
            continue
        fd = None
        try:
            fd = open_serial(path)
            serial_fd = fd
            say(f'아두이노 연결됨: {path}')
            text, warned = b'', False
            last = time.monotonic()
            while True:
                if select.select([fd], [], [], 1)[0]:
                    chunk = os.read(fd, 256)
                    if not chunk:
                        raise OSError('연결이 끊어졌습니다')
                    *lines, text = (text + chunk).split(b'\n')
                    text = text[-200:]
                    for raw in lines:
                        line = raw.decode('ascii', 'ignore').strip()
                        if READING.match(line):
                            last, warned = time.monotonic(), False
                            with lock:
                                for inbox in clients.values():
                                    inbox.put(line)
                if not warned and time.monotonic() - last > 10:
                    print('센서값이 들어오지 않습니다. Chrome 탭이나 Arduino 시리얼 모니터가 포트를 쓰고 있으면 닫아 주세요.', flush=True)
                    warned = True
        except (OSError, termios.error) as error:
            say(f'아두이노 연결 실패: {error}')
        finally:
            serial_fd = None
            if fd is not None:
                os.close(fd)
        time.sleep(2)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body=b'', kind='text/plain'):
        packed = len(body) > 1024 and 'gzip' in self.headers.get('Accept-Encoding', '')
        if packed:
            body = gzip.compress(body)
        self.send_response(status)
        if packed:
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == '/':
            tunneled = '.lhr.life' in self.headers.get('Host', '')
            page = light_page() if tunneled else PAGE.read_text(encoding='utf-8')
            page = page.replace('<script', SHIM + '<script', 1)
            return self.reply(200, page.encode(), 'text/html; charset=utf-8')
        if url.path != '/events':
            return self.reply(404)
        client = parse_qs(url.query).get('id', [''])[0]
        inbox = queue.Queue()
        with lock:
            clients[client] = inbox
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            while True:
                try:
                    message = f'data: {inbox.get(timeout=3)}\n\n'
                except queue.Empty:
                    message = ': alive\n\n'          # 끊긴 화면을 알아채기 위한 신호
                self.wfile.write(message.encode())
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with lock:
                if clients.get(client) is inbox:
                    del clients[client]

    def do_POST(self):
        global owner
        url = urlparse(self.path)
        if url.path != '/led':
            return self.reply(404)
        query = parse_qs(url.query)
        client = query.get('id', [''])[0]
        length = self.headers.get('Content-Length', '')
        length = min(int(length), 64) if length.isdigit() else 0     # 음수·이상한 값은 읽지 않습니다.
        command = self.rfile.read(length).decode('ascii', 'ignore').strip()
        if not COMMAND.match(command):
            return self.reply(400)
        with lock:
            # 여러 화면이 열려 있으면 마지막으로 만진 화면의 명령만 따릅니다.
            if query.get('active') == ['1'] or owner not in clients:
                owner = client
            number = query.get('n', ['0'])[0]
            number = int(number) if number.isdigit() else 0
            late = number <= latest.get(client, 0)          # 늦게 도착한 옛 명령은 버립니다.
            latest[client] = max(number, latest.get(client, 0))
            if owner == client and not late and serial_fd is not None:
                try:
                    os.write(serial_fd, (command + '\n').encode())
                except OSError:
                    pass
        self.reply(204)


class Server(ThreadingHTTPServer):
    """IPv4와 IPv6를 함께 받습니다. IPv6만 쓰는 핫스팟에서도 접속할 수 있어야 합니다."""
    address_family = socket.AF_INET6
    daemon_threads = True

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def local_name():                                  # 네트워크가 바뀌어도 그대로인 주소
    try:
        name = subprocess.run(['scutil', '--get', 'LocalHostName'], capture_output=True, text=True).stdout.strip()
    except OSError:
        return None
    return f'{name.lower()}.local' if name else None


def lan_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('10.255.255.255', 1))      # 실제로 보내지 않고, 사용할 네트워크 주소만 알아냅니다.
            address = s.getsockname()[0]
            return None if address.startswith('192.0.0.') else address   # IPv6 전용망의 가짜 IPv4
        except OSError:
            return None


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--http', type=int, default=8000, help='웹 포트 (기본 8000)')
    parser.add_argument('--serial', help='시리얼 포트 (기본: 자동으로 찾음)')
    args = parser.parse_args()

    try:
        server = Server(('::', args.http), Handler)
    except OSError:
        raise SystemExit(f'{args.http}번 포트를 이미 사용 중입니다. 실행 중인 중계 서버를 끄거나 --http 8001 처럼 바꿔 주세요.')
    name, address = local_name(), lan_address()
    print('Genie Lamp 중계 서버 (끄려면 Control + C)')
    if name:
        print(f'  휴대폰: http://{name}:{args.http}')
    if address:
        print(f'  휴대폰(이름이 안 될 때): http://{address}:{args.http}')
    print(f'  이 노트북: http://localhost:{args.http}', flush=True)
    threading.Thread(target=serial_loop, args=(args.serial,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n중계 서버를 종료합니다.')
