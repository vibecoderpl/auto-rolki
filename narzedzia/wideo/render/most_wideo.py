"""Tymczasowy most: serwuje jeden plik wideo na 127.0.0.1 dla studio.youtube.com (CORS + Private Network Access)."""
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLIK = sys.argv[1]
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8798
ORIGIN = "https://studio.youtube.com"


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", ORIGIN)
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Expose-Headers", "Content-Length")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _naglowki(self):
        if self.path.startswith("/ping"):
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", "2")
            self.end_headers()
            return "ping"
        if self.path.startswith("/film"):
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(os.path.getsize(PLIK)))
            self.end_headers()
            return "film"
        self.send_response(404)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()
        return None

    def do_HEAD(self):
        self._naglowki()

    def do_GET(self):
        co = self._naglowki()
        if co == "ping":
            self.wfile.write(b"ok")
        elif co == "film":
            with open(PLIK, "rb") as f:
                while True:
                    b = f.read(4 * 1024 * 1024)
                    if not b:
                        break
                    self.wfile.write(b)


if __name__ == "__main__":
    print(f"most: {PLIK} na http://127.0.0.1:{PORT}/film", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
