#!/usr/bin/env python3
"""Serve loto6.html locally; the page's "Update data" button POSTs /update to run update_loto6.py."""
import contextlib, http.server, io, json, threading, webbrowser
from pathlib import Path
import update_loto6

HERE = Path(__file__).resolve().parent
PORT = 8766
lock = threading.Lock()


class H(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/loto6.html"):
            self._send(200, (HERE / "loto6.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/update":
            return self._send(404, b"not found", "text/plain")
        buf = io.StringIO()
        try:
            with lock, contextlib.redirect_stdout(buf):
                update_loto6.main()
            res = {"ok": True, "log": buf.getvalue().strip().splitlines()[-1]}
        except BaseException as e:  # main() may sys.exit()
            res = {"ok": False, "log": str(e)}
        self._send(200, json.dumps(res).encode(), "application/json")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print("Loto 6 running at", url, "(Ctrl+C to stop)")
    webbrowser.open(url)
    srv.serve_forever()
