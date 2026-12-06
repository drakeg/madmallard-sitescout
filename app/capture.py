"""Opt-in public HTTPS capture with DNS pinning and bounded redirects."""
import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit, urljoin

MAX_CAPTURE_BYTES = 512_000

class CaptureError(ValueError):
    """Safe, user-facing capture failure."""

def validate_target(url, resolver=socket.getaddrinfo):
    if not isinstance(url, str) or len(url) > 2048:
        raise CaptureError("A valid HTTPS URL is required")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise CaptureError("Only public HTTPS URLs on port 443 are allowed")
    host = parsed.hostname
    if host.endswith(".") or not host.isascii() or "." not in host:
        raise CaptureError("A public DNS hostname is required")
    try:
        ipaddress.ip_address(host)
        raise CaptureError("IP literal targets are not allowed")
    except ValueError as exc:
        if str(exc) == "IP literal targets are not allowed":
            raise
    try:
        addresses = resolver(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise CaptureError("DNS lookup failed") from exc
    ips = {item[4][0] for item in addresses}
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise CaptureError("Private, reserved, or non-public addresses are blocked")
    return parsed, sorted(ips)[0]

class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, ip, timeout):
        super().__init__(host, port=443, timeout=timeout, context=ssl.create_default_context())
        self.pinned_ip = ip

    def connect(self):
        raw = socket.create_connection((self.pinned_ip, 443), self.timeout)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise

def capture(url):
    return capture_with_url(url)[0]

def capture_with_url(url):
    """Follow bounded HTTPS redirects, validating and pinning every hop."""
    for hop in range(4):
        html, redirect = _capture_once(url)
        if redirect is None:
            return html, url
        target = urljoin(url, redirect)
        if (urlsplit(target).hostname or "").removeprefix("www.") != (urlsplit(url).hostname or "").removeprefix("www."):
            raise CaptureError("Redirect to a different hostname; enter its final HTTPS URL")
        url = target
    raise CaptureError("Too many website redirects")

def _capture_once(url):
    parsed, ip = validate_target(url)
    connection = PinnedHTTPSConnection(parsed.hostname, ip, timeout=8)
    try:
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        connection.request("GET", path, headers={"User-Agent": "MadMallardSiteScout/0.1 (authorized inspection)", "Accept": "text/html", "Accept-Encoding": "identity", "Connection": "close"})
        response = connection.getresponse()
        if response.status in (301, 302, 303, 307, 308):
            location = response.getheader("Location")
            if not location or len(location) > 2048:
                raise CaptureError("Invalid website redirect")
            return None, location
        if response.status != 200:
            raise CaptureError(f"Target returned HTTP {response.status}; page could not be captured")
        if "text/html" not in response.getheader("Content-Type", "").lower():
            raise CaptureError("Target did not return HTML")
        size = response.getheader("Content-Length")
        if size and int(size) > MAX_CAPTURE_BYTES:
            raise CaptureError("Target HTML exceeds 500 KiB")
        data = response.read(MAX_CAPTURE_BYTES + 1)
        if len(data) > MAX_CAPTURE_BYTES:
            raise CaptureError("Target HTML exceeds 500 KiB")
        return data.decode("utf-8", errors="replace"), None
    finally:
        connection.close()
