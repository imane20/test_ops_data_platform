#!/usr/bin/env python3

"""
metrics_collector.py

Lightweight HTTP service exposing a health endpoint.
Designed to be run:
- directly (local dev)
- under systemd (production-style)
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import logging


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Silence default HTTP server logging
        return


def main():
    logging.basicConfig(level=logging.INFO)
    host = "0.0.0.0"
    port = 8080

    server = HTTPServer((host, port), HealthHandler)
    logging.info("Starting server on %s:%s", host, port)
    logging.info("Health endpoint available at http://%s:%s/health", host, port)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutdown signal received")
    finally:
        server.server_close()
        logging.info("Server stopped")



if __name__ == "__main__":
    main()
