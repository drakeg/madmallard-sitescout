"""Authenticated, explicitly authorized single-page URL report for trusted Docker hosts.

Docker and hosted deployments share the
pinned HTTPS resolver, TLS validation, nonredirecting bounded capture, shared
admission throttling, and deterministic offline report parser.
"""
import json
import os
import ssl
import http.client

from app.capture import capture, CaptureError
from app.capture_guard import url_report_capture_access
from app.http_api import send_json
from app.site_discovery import discover_report

MAX_BODY_BYTES = 4096


def respond_url_report(handler, capture_fn=capture):
    from app.accounts import configured
    managed = configured() or os.environ.get("VERCEL") == "1"
    if not managed and os.environ.get("SITESCOUT_CAPTURE_ENABLED") != "true":
        send_json(handler, 403, {
            "error": "URL analysis is disabled. Ask your administrator to enable authorized HTTPS capture."
        })
        return
    try:
        size = int(handler.headers.get("Content-Length", "0"))
        if not 0 < size <= MAX_BODY_BYTES:
            send_json(handler, 413, {"error": "Invalid URL analysis request size"})
            return
        payload = json.loads(handler.rfile.read(size))
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")
        if payload.get("authorized") is not True:
            send_json(handler, 403, {"error": "Explicit website inspection authorization is required"})
            return
        url = payload.get("url")
        # Prefer TLS even when a user enters an old HTTP link.
        if isinstance(url, str) and url.startswith("http://"):
            url = "https://" + url[7:]
        if not isinstance(url, str) or not url.startswith("https://") or len(url) > 2048:
            raise ValueError("Enter an authorized public HTTPS URL")
        if managed:
            from app.accounts_api import capture_admission
            status, error = capture_admission(handler.headers)
        else:
            status, error = url_report_capture_access(handler.headers)
        if error:
            send_json(handler, status, {"error": error})
            return
        report = discover_report(url, fetch=capture_fn)
        send_json(handler, 200, {
            "report": report,
            "capture_scope": "Up to three authorized, same-host public HTTPS pages; no JavaScript or form submissions",
        })
    except CaptureError as exc:
        send_json(handler, 400, {"error": str(exc)})
    except ssl.SSLCertVerificationError:
        send_json(handler, 502, {"error": "Target TLS certificate could not be verified"})
    except TimeoutError:
        send_json(handler, 504, {"error": "Target website timed out"})
    except http.client.HTTPException:
        send_json(handler, 502, {"error": "Target returned an invalid HTTP response"})
    except (ValueError, TypeError, UnicodeError, json.JSONDecodeError):
        send_json(handler, 400, {"error": "Invalid URL, inaccessible page, or invalid captured HTML"})
    except (OSError, TimeoutError):
        send_json(handler, 502, {"error": "Remote HTTPS page could not be retrieved"})
