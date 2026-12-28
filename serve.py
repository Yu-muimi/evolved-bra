"""書き出した立体を見る画面を開く：python serve.py [--no-open]"""
import functools, http.server, sys, threading, webbrowser
from pathlib import Path

PORT = 9655


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, *a):
        pass


web = Path(__file__).parent / "web"
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=str(web)))
print(f"http://localhost:{PORT} で表示中（Ctrl+C で終わる）", flush=True)
if "--no-open" not in sys.argv:
    threading.Timer(0.5, webbrowser.open, [f"http://localhost:{PORT}"]).start()
try:
    srv.serve_forever()
except KeyboardInterrupt:
    pass
