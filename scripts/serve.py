"""Local preview that mirrors vercel.json: static public/, COOP/COEP headers,
/session, and the /files & /lineage rewrites proxied to the wasmdroid GitHub release.

    python scripts/serve.py [port]     (default 3000)

Standard library only.
"""

import json
import os
import sys
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
CONFIG = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))

REWRITES = {r["source"]: r["destination"] for r in CONFIG["rewrites"]}
BASE_HEADERS = {h["key"]: h["value"] for h in CONFIG["headers"][0]["headers"]}
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 3000


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",
        ".mjs": "text/javascript",
        ".js": "text/javascript",
        ".json": "application/json",
        ".woff2": "font/woff2",
        ".md": "text/markdown; charset=utf-8",
        ".svg": "image/svg+xml",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def end_headers(self):
        for k, v in BASE_HEADERS.items():
            self.send_header(k, v)
        super().end_headers()

    def _proxy(self, dest):
        req = urllib.request.Request(dest)
        if "Range" in self.headers:
            req.add_header("Range", self.headers["Range"])
        try:
            upstream = urllib.request.urlopen(req)
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            self.end_headers()
            return
        self.send_response(upstream.status)
        for name in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "ETag"):
            value = upstream.headers.get(name)
            if value:
                self.send_header(name, value)
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        while True:
            chunk = upstream.read(1 << 16)
            if not chunk:
                break
            try:
                self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                break

    def do_POST(self):
        if self.path == "/session":
            body = json.dumps({"ok": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("x-wasmdroid", "1")
            self.send_header("Set-Cookie", "wd=local; Path=/; Max-Age=43200; HttpOnly; Secure; SameSite=Strict")
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(405)

    def do_HEAD(self):
        self._dispatch(head=True)

    def do_GET(self):
        self._dispatch(head=False)

    def _dispatch(self, head):
        path = self.path.split("?", 1)[0]
        if path in REWRITES:
            return self._proxy(REWRITES[path])
        if head:
            return super().do_HEAD()
        return super().do_GET()


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
