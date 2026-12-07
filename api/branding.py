from http.server import BaseHTTPRequestHandler
from app.branding import respond_brand

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        respond_brand(self, 'GET')
    def do_POST(self):
        respond_brand(self, 'POST')
