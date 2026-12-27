#!/usr/bin/env python3
"""Loopback-only workbench. Start with python3 -B server.py."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import webbrowser

from equitel.api import catalogue, report
from equitel.audit import all_audits

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate fields")
    return dict(pairs)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # No request contents, IPs or identifiers in logs.

    def reply(self, data, code=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; "
                         "script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
                         "form-action 'none'; img-src data:")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        host = self.headers.get("Host")
        port = self.server.server_port
        if host not in {f"127.0.0.1:{port}", f"localhost:{port}"} or (
                self.headers.get("Origin", "http://" + host) != "http://" + host):
            self.reply({"error": "Local requests only"}, 403)
            return False
        return True

    def do_GET(self):
        if not self.local():
            return
        if self.path == "/api/catalogue":
            return self.reply(catalogue())
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.reply((ROOT / "web" / name).read_bytes(), mime=mime)
        self.reply({"error": "Unknown endpoint"}, 404)

    def do_POST(self):
        if not self.local():
            return
        if self.path != "/api/run":
            return self.reply({"error": "Unknown endpoint"}, 404)
        if self.headers.get_content_type() != "application/json":
            return self.reply({"error": "Expected JSON"}, 415)
        try:
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                raise ValueError
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 1024:
                return self.reply({"error": "Invalid length"}, 413)
            data = json.loads(self.rfile.read(size).decode("utf-8"), object_pairs_hook=unique)
            response = report(data)
        except (ValueError, RecursionError):
            return self.reply({"error": "Use only synthetic presets and valid review steps"}, 400)
        self.reply(response)


def server(port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=0, type=int)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    all_audits()
    with server(args.port) as httpd:
        url = f"http://127.0.0.1:{httpd.server_port}/"
        print(url, flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
