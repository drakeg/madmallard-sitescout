from http.server import BaseHTTPRequestHandler
from app.accounts_api import respond

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        respond(self)
