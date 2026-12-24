"""Vercel Python function for GET /api/search."""

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from src.api.search import search_campaigns


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        try:
            payload = search_campaigns(
                params.get("q", [""])[0],
                status=params.get("status", [None])[0],
                limit=int(params.get("limit", [20])[0]),
                offset=int(params.get("offset", [0])[0]),
            )
            code = 200
        except (ValueError, TypeError) as error:
            payload, code = {"error": str(error)}, 400
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "public, max-age=60")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

