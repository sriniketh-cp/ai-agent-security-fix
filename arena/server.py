"""The Arena web page. One page, served with Python's built-in web server.

    python -m arena serve        then open http://127.0.0.1:8000
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .attacks import ATTACKS
from .blackbox import build_report
from .engine import MODES, run

PAGE = Path(__file__).with_name("index.html")


class ArenaHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data) -> None:
        self._send(200, json.dumps(data).encode("utf-8"), "application/json")

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path.startswith("/report.md"):
            manager = self.path.endswith("manager=yes")
            runs = [{mode: run(a.id, mode, manager) for mode in MODES} for a in ATTACKS]
            body = build_report(runs, manager).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="arena-incident-report.md"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/attacks":
            self._json([{"id": a.id, "title": a.title, "story": a.story} for a in ATTACKS])
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self) -> None:
        if self.path != "/api/run":
            self._send(404, b"Not found", "text/plain")
            return
        size = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(size) or b"{}")
            attack_id = str(data["attack"])
            manager = bool(data.get("manager", False))
            self._json({mode: run(attack_id, mode, manager) for mode in MODES})
        except (KeyError, ValueError, StopIteration):
            self._send(400, b"Bad request", "text/plain")

    def log_message(self, format, *args) -> None:  # keep the terminal quiet
        pass


def serve(port: int = 8000) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), ArenaHandler)
    print(f"Attack Arena is running: open http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
