"""只提供自製模擬訂單：py mock_api.py；GET /orders?batch=afternoon。"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from app.demo import demo_rows
from app.common import now


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path not in ["/orders", "/demo/orders"]:
            self.send_error(404)
            return
        batch = parse_qs(url.query).get("batch", ["morning"])[0]
        anchor = getattr(self.server, "demo_at", None)
        if anchor is None or anchor.date() != now().date():
            anchor = self.server.demo_at = now()
        if url.path == "/demo/orders":
            from app.demo_operations import sample_orders
            rows = sample_orders(anchor, updated=batch == "afternoon")
        else:
            rows = demo_rows(batch, anchor)
        data = json.dumps({"simulated": True, "orders": rows}, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
