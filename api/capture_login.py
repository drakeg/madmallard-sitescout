import hmac
import json
from http.server import BaseHTTPRequestHandler
from app.capture_guard import CaptureGuard
from app.capture_session import COOKIE, TTL, credentials, issue_session, same_origin
from app.http_api import send_json

login_guard = CaptureGuard()

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not same_origin(self.headers):
            return send_json(self, 403, {"error": "Same-origin HTTPS login required"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, TypeError):
            return send_json(self, 400, {"error": "Invalid login request"})
        if data.get("logout") is True:
            cookie = f"{COOKIE}=; Max-Age=0"
        else:
            password, key = credentials()
            if not key:
                return send_json(self, 503, {"error": "Hosted login is not configured"})
            if not login_guard.admit(limit=10, window=60):
                return send_json(self, 429, {"error": "Too many login attempts; retry later"})
            supplied = data.get("password")
            if not isinstance(supplied, str) or not hmac.compare_digest(supplied.encode(), password.encode()):
                return send_json(self, 401, {"error": "Incorrect password"})
            cookie = f"{COOKIE}={issue_session(key)}; Max-Age={TTL}"
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Set-Cookie", cookie + "; Path=/api; HttpOnly; Secure; SameSite=Strict")
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
