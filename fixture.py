"""Isolated HTTP fixture. Operators switch modes via server environment only."""
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import socket
import time


MODES = {
    "normal": (200, 0),
    "failure": (500, 0),
    "slow": (200, 5),
    "timeout": (200, 40),
    "disconnect": (None, 0),
}
MODE = os.environ.get("HC_FIXTURE_MODE", "normal")
if MODE not in MODES:
    raise SystemExit("HC_FIXTURE_MODE must be normal, failure, slow, timeout or disconnect")
BODY = b"<!doctype html><html lang='en'><meta charset='utf-8'><title>HealthCheck test endpoint</title><h1>HealthCheck test endpoint</h1><p>Controlled fixture for availability and response-time checks.</p></html>"


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        with suppress(BrokenPipeError, ConnectionResetError):
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self.send_body(200, b"ok", "text/plain")
            return
        if self.path != "/probe":
            self.send_error(404)
            return
        status, delay = MODES[MODE]
        if status is None:
            with suppress(OSError):
                self.connection.shutdown(socket.SHUT_RDWR)
            self.close_connection = True
            return
        if delay:
            time.sleep(delay)
        self.send_body(status, BODY, "text/html; charset=utf-8")


if __name__ == "__main__":
    host = os.environ.get("HC_FIXTURE_HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer((host, port), Handler) as server:
        print(f"Listening on {host}:{server.server_port} in {MODE} mode", flush=True)
        server.serve_forever()

