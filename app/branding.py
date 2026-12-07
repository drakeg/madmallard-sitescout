"""Deployment-wide branding; public reads, explicitly authorized writes."""
import base64
import binascii
import json
import os
import re
import tempfile
from pathlib import Path
from app.operator_auth import authenticate_operator
from app.http_api import send_json

DEFAULT = {"name": "SiteScout", "company": "SiteScout", "accent": "#315b47", "logo": ""}

def validate_brand(value):
    if not isinstance(value, dict) or set(value) not in (set(DEFAULT), set(DEFAULT) - {"logo"}):
        raise ValueError("Invalid branding fields")
    result = {}
    for key in ("name", "company"):
        text = value[key]
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 80 or any(ord(c) < 32 for c in text):
            raise ValueError("Invalid brand name")
        result[key] = text.strip()
    accent = value["accent"]
    if not isinstance(accent, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        raise ValueError("Invalid accent")
    result["accent"] = accent
    logo = value.get("logo", "")
    if not isinstance(logo, str) or len(logo) > 90000:
        raise ValueError("Invalid logo size")
    if logo:
        prefix = "data:image/png;base64,"
        if not logo.startswith(prefix):
            raise ValueError("PNG logo required")
        try:
            raw = base64.b64decode(logo[len(prefix):], validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Invalid logo encoding") from exc
        if len(raw) > 65536 or len(raw) < 33 or raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[12:16] != b"IHDR":
            raise ValueError("Invalid PNG header")
        width, height = int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
        if not (1 <= width <= 1024 and 1 <= height <= 1024):
            raise ValueError("Logo dimensions exceed limit")
    result["logo"] = logo
    return result

def read_brand(path):
    try:
        return validate_brand(json.loads(path.read_text(encoding="utf-8")))
    except FileNotFoundError:
        return DEFAULT.copy()

def write_brand(path, value):
    value = validate_brand(value)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(value, stream)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return value

def respond_brand(handler, method):
    from app.accounts import configured
    if configured() or os.environ.get("VERCEL") == "1":
        return respond_managed_brand(handler, method)
    path = Path(os.environ.get("SITESCOUT_BRANDING_FILE", "/data/branding.json"))
    if method == "POST":
        status, actor = authenticate_operator(handler.headers)
        if status != 200:
            return send_json(handler, status, {"error": "Operator authentication required"})
        if actor not in os.environ.get("SITESCOUT_BRANDING_ADMINS", "").split(","):
            return send_json(handler, 403, {"error": "Branding administrator required"})
        if handler.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return send_json(handler, 415, {"error": "JSON required"})
    try:
        if method == "GET":
            return send_json(handler, 200, read_brand(path))
        size = int(handler.headers.get("Content-Length", "0"))
        if not 0 < size <= 96000:
            return send_json(handler, 413, {"error": "Invalid request size"})
        return send_json(handler, 200, write_brand(path, json.loads(handler.rfile.read(size))))
    except (ValueError, UnicodeError):
        return send_json(handler, 400, {"error": "Invalid branding configuration"})
    except OSError:
        return send_json(handler, 503, {"error": "Branding storage unavailable"})


def respond_managed_brand(handler, method):
    """Use persistent account settings, never legacy tokens in managed mode."""
    from app import accounts as a
    from app.accounts_api import token
    from app.capture_session import same_origin

    if method == "POST" and not same_origin(handler.headers):
        return send_json(handler, 403, {"error": "Same-origin HTTPS required"})
    try:
        with a.database() as db:
            a.migrate(db)
            a.lock(db)
            stored = a.execute(db, "SELECT value FROM ss_settings WHERE name=?", ("branding",)).fetchone()
            if method == "GET":
                value = validate_brand(json.loads(stored["value"])) if stored else read_brand(Path(os.environ.get("SITESCOUT_BRANDING_FILE", "/data/branding.json")))
                if not stored:
                    a.execute(db, "INSERT INTO ss_settings(name,value) VALUES (?,?) ON CONFLICT(name) DO NOTHING", ("branding", json.dumps(value)))
            else:
                actor = a.identity(db, token(handler.headers))
                if not actor:
                    return send_json(handler, 401, {"error": "Sign in first"})
                if actor["role"] not in ("owner", "admin"):
                    return send_json(handler, 403, {"error": "Branding administrator required"})
                size = int(handler.headers.get("Content-Length", "0"))
                if not 0 < size <= 96000:
                    return send_json(handler, 413, {"error": "Invalid request size"})
                value = validate_brand(json.loads(handler.rfile.read(size)))
                a.execute(db, "INSERT INTO ss_settings(name,value) VALUES (?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", ("branding", json.dumps(value)))
                a.audit(db, actor["username"], "branding_updated")
        return send_json(handler, 200, value)
    except (ValueError, UnicodeError):
        return send_json(handler, 400, {"error": "Invalid branding configuration"})
    except Exception:
        return send_json(handler, 503, {"error": "Branding storage unavailable"})
