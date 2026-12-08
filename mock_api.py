"""只提供自製模擬訂單：py mock_api.py；GET /orders?batch=afternoon。"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from app.demo import demo_rows


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/orders":
            self.send_error(404)
            return
        batch = parse_qs(url.query).get("batch", ["morning"])[0]
        data = json.dumps({"simulated": True, "orders": demo_rows(batch)}, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
