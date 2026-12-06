import unittest
from unittest.mock import patch
from app.capture_session import issue_session, valid_session, COOKIE
from app.capture_guard import url_report_capture_access

class CaptureSessionTests(unittest.TestCase):
    def test_session_requires_valid_signature_origin_and_expiry(self):
        key = "s" * 40
        with patch.dict("os.environ", {"SITESCOUT_LOGIN_PASSWORD": "p" * 30, "SITESCOUT_SESSION_SECRET": key}, clear=True):
            with patch("app.capture_session.time.time", return_value=100):
                token = issue_session(key)
                headers = {"Origin": "https://scan.example.org", "Host": "scan.example.org", "Content-Type": "application/json", "Cookie": COOKIE + "=" + token}
                self.assertTrue(valid_session(headers))
                self.assertFalse(valid_session(dict(headers, Origin="https://other.example.org")))
                self.assertFalse(valid_session(dict(headers, Cookie=COOKIE + "=" + token + "x")))
                with patch("app.capture_guard.guard.admit", return_value=True):
                    self.assertEqual(url_report_capture_access(headers), (200, None))
            with patch("app.capture_session.time.time", return_value=3700):
                self.assertFalse(valid_session(headers))
