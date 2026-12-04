"""Serve only recorded fictional demonstration frames, on loopback."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser
import threading
class Handler(SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(403)
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
if __name__ == '__main__':
    root = Path(__file__).resolve().parent / 'web'
    with ThreadingHTTPServer(('127.0.0.1', 8018), partial(Handler, directory=str(root))) as server:
        print('Klinik Grande Visite: http://127.0.0.1:8018/', flush=True)
        print('Keep this window open during rendering. Ctrl+C to stop.', flush=True)
        threading.Thread(target=lambda: webbrowser.open('http://127.0.0.1:8018/'), daemon=True).start()
        try: server.serve_forever()
        except KeyboardInterrupt: pass
