"""Deployment-wide branding; public reads, explicitly authorized writes."""
import json
import os
import re
import tempfile
from pathlib import Path
from app.operator_auth import authenticate_operator
from app.http_api import send_json

DEFAULT = {"name": "SiteScout", "company": "Mad Mallard Solutions", "accent": "#173a51"}

def validate_brand(value):
    if not isinstance(value, dict) or set(value) != set(DEFAULT):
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
        if not 0 < size <= 4096:
            return send_json(handler, 413, {"error": "Invalid request size"})
        return send_json(handler, 200, write_brand(path, json.loads(handler.rfile.read(size))))
    except (ValueError, UnicodeError):
        return send_json(handler, 400, {"error": "Invalid branding configuration"})
    except OSError:
        return send_json(handler, 503, {"error": "Branding storage unavailable"})
