"""Hosted URL inspection; uses the same authenticated, bounded capture path."""
from http.server import BaseHTTPRequestHandler
from app.http_api import send_json
from app.url_report_api import respond_url_report

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        respond_url_report(self)

    def do_GET(self):
        send_json(self, 405, {"error": "POST required"})
