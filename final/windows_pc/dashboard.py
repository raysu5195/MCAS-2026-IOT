import errno
import socket
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        origin = self.headers.get('Origin', self.server.url)
        return (self.headers.get('Host') == self.server.url[7:]
                and origin == self.server.url
                and self.headers.get('Sec-Fetch-Site', 'none') in ('none','same-origin'))

    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Focus') != 'stop' or self.path != '/stop':
            self.send_error(403)
            return
        self.send_response(204)
        self.end_headers()
        self.server.stop.set()

    def do_GET(self):
        if not self.allowed():
            self.send_error(403)
            return
        stamp, status = self.server.snapshot
        fresh = time.monotonic()-stamp < 2
        if self.path == '/':
            data, mime = self.server.html, 'text/html; charset=utf-8'
        elif self.path == '/status':
            data = json.dumps(status if fresh else None).encode()
            mime = 'application/json'
        elif self.path == '/frame':
            if not fresh or not status or not self.server.jpeg:
                self.send_error(503)
                return
            self.server.last_view = time.monotonic()
            data, mime = self.server.jpeg, 'image/jpeg'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('X-Frame-Options', 'DENY')
        if mime == 'image/jpeg':
            self.send_header('X-State', json.dumps(status))
        self.end_headers()
        self.wfile.write(data)


class LocalServer(ThreadingHTTPServer):
    # Windows 上禁止與其他程式共用同一個監聽埠。
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def start(ip='127.0.0.1', port=8080):
    if ip != '127.0.0.1':
        raise ValueError('Local access only')
    candidates = (8080, 8081, 0) if port == 8080 else (port,)
    for candidate in candidates:
        try:
            server = LocalServer((ip, candidate), Handler)
            break
        except OSError as exc:
            if candidate == candidates[-1] or exc.errno not in (errno.EADDRINUSE, errno.EACCES):
                raise
            print(f"本機埠 {candidate} 已被占用或無法使用，改用其他埠。", flush=True)
    server.html = Path(__file__).with_name('index.html').read_bytes()
    server.snapshot = (0, None)
    server.jpeg = None
    server.stop = threading.Event()
    server.last_view = None
    server.url = f'http://{ip}:{server.server_port}'
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f'監測網頁 {server.url}/', flush=True)
    return server
