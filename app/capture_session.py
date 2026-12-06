"""Single-operator hosted login; no browser-readable bearer credential."""
import hashlib
import hmac
import os
import secrets
import time
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlsplit

COOKIE = "sitescout_session"
TTL = 3600

def same_origin(headers):
    origin = headers.get("Origin", "")
    try:
        p = urlsplit(origin)
        return (p.scheme == "https" and bool(p.netloc)
                and p.netloc.lower() == headers.get("Host", "").lower()
                and not p.username and not p.password and not p.path
                and not p.query and not p.fragment
                and headers.get("Sec-Fetch-Site", "same-origin") == "same-origin"
                and headers.get("Content-Type", "").split(";", 1)[0].strip().lower() == "application/json")
    except ValueError:
        return False

def credentials():
    password = os.environ.get("SITESCOUT_LOGIN_PASSWORD", "")
    key = os.environ.get("SITESCOUT_SESSION_SECRET", "")
    return (password, key) if len(password) >= 24 and len(key) >= 32 and password != key else ("", "")

def sign(value, key):
    return hmac.new(key.encode(), value.encode(), hashlib.sha256).hexdigest()

def issue_session(key):
    value = str(int(time.time()) + TTL) + "." + secrets.token_hex(16)
    return value + "." + sign(value, key)

def valid_session(headers):
    _, key = credentials()
    if not key or not same_origin(headers):
        return False
    try:
        cookies = SimpleCookie(headers.get("Cookie", ""))
        token = cookies[COOKIE].value
        expiry, nonce, signature = token.split(".")
        now = int(time.time())
        return (now < int(expiry) <= now + TTL and len(nonce) == 32
                and hmac.compare_digest(signature, sign(expiry + "." + nonce, key)))
    except (KeyError, ValueError, CookieError, TypeError):
        return False
