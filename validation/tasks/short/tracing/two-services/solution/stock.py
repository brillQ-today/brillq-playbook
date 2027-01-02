"""Says how many pieces of a product are left. Used as: python stock.py [PORT]"""

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tracing import continued, span

STOCK = {"lamp": 4, "desk": 0}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with continued(self.headers.get("traceparent")), span("check stock"):
            self.answer()

    def answer(self):
        sku = self.path.rsplit("/", 1)[-1]
        time.sleep(0.2)  # the warehouse is slow
        self.send_response(200 if sku in STOCK else 404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"sku": sku, "left": STOCK.get(sku, 0)}).encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 0), Handler)
    print(f"http://127.0.0.1:{server.server_address[1]}", flush=True)
    server.serve_forever()
