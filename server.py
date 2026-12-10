#!/usr/bin/env python3
"""Local HTTP server for the Startup Career & Referral Radar dashboard."""

import json
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.dashboard_gen import generate_dashboard_html
from src.storage import RadarStorage

PORT = 8765


class RadarHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, obj: dict) -> None:
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html", "/dashboard.html"):
            dash = ROOT / "data" / "dashboard.html"
            if not dash.exists():
                storage = RadarStorage(ROOT / "data" / "radar.db")
                generate_dashboard_html(storage.fetch_dashboard_payload(), dash)
            raw = dash.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/data":
            storage = RadarStorage(ROOT / "data" / "radar.db")
            self._send_json(200, storage.fetch_dashboard_payload())
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            payload = {}

        if self.path == "/api/job-status":
            url = payload.get("url", "")
            status = payload.get("status", "NEW")
            if url:
                storage = RadarStorage(ROOT / "data" / "radar.db")
                storage.update_job_status(url, status)
                generate_dashboard_html(storage.fetch_dashboard_payload(), ROOT / "data" / "dashboard.html")
            self._send_json(200, {"ok": True})
        elif self.path == "/api/rescan":
            threading.Thread(
                target=lambda: subprocess.run([sys.executable, str(ROOT / "run_daily.py")], check=False),
                daemon=True,
            ).start()
            self._send_json(200, {"ok": True, "message": "Daily scan triggered in background!"})
        else:
            self._send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        return


def main():
    url = f"http://127.0.0.1:{PORT}"
    print(f"[Radar Server] Serving dashboard at {url} (Ctrl+C to stop)")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), RadarHandler).serve_forever()


if __name__ == "__main__":
    main()
