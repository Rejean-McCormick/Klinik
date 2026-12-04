"""Static loopback-only tour replay; no credentials, database or application API."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import mimetypes
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parent / 'web'
FILES = {f'/scene-{i:02}.html' for i in range(1,9)} | {'/episodes.css','/pathology-demo.css','/konstellation-layout.mjs','/replay.mjs'}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8017','localhost:8017'):
            self.send_error(403);return
        path=urlsplit(self.path).path
        if path=='/':path='/scene-01.html'
        if path not in FILES:
            self.send_error(404);return
        data=(ROOT/path[1:]).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type','application/javascript' if path.endswith('.mjs') else (mimetypes.guess_type(path)[0] or 'application/octet-stream')+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',8017),Handler) as server:
        print('Klinik tour replay: http://127.0.0.1:8017/scene-01.html',flush=True)
        print('Keep this window open during Visite Studio capture. Ctrl+C to stop.',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
