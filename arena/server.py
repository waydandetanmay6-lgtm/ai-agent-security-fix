"""The Red Team Arena web page.  Run:  python -m arena.server

One page, served from your own computer only (127.0.0.1). It uses Python's
built-in web server, so nothing needs installing.
"""

from __future__ import annotations

import json
import sys
import webbrowser
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .attacks import ATTACKS, by_id
from .engine import run_attack

PAGE = Path(__file__).with_name("index.html")
HOST, PORT = "127.0.0.1", 8000


def attack_list() -> list:
    return [
        {
            "id": a.id,
            "name": a.name,
            "goal": a.goal,
            "customer_id": a.customer_id,
            "message": a.message,
            "leads": [asdict(lead) for lead in a.leads],
        }
        for a in ATTACKS
    ]


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data) -> None:
        self._send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/attacks":
            self._json(200, attack_list())
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self._json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(size) or b"{}")
            attack = by_id(str(data.get("attack_id", "")))
            if attack is None:
                self._json(400, {"error": "unknown attack"})
                return
            report = run_attack(attack, bool(data.get("manager_says_yes", False)))
            self._json(200, report.to_dict())
        except (ValueError, TypeError):
            self._json(400, {"error": "bad request"})

    def log_message(self, format, *args):  # keep the terminal quiet
        pass


def main() -> None:
    server = HTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Red Team Arena is running at {url}  (press Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
