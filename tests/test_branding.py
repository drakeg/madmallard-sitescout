import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from app.branding import DEFAULT, read_brand, write_brand, respond_brand

class BrandingTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "branding.json"
            self.assertEqual(read_brand(path), DEFAULT)
            brand = dict(DEFAULT, name="Agency")
            write_brand(path, brand)
            self.assertEqual(read_brand(path), brand)
            with self.assertRaises(ValueError):
                write_brand(path, dict(brand, accent="red;"))
            self.assertEqual(read_brand(path), brand)

    @patch("app.branding.send_json")
    @patch("app.branding.authenticate_operator", return_value=(200, "ordinary"))
    def test_non_admin_denied(self, auth, send):
        with patch.dict("os.environ", {"SITESCOUT_BRANDING_ADMINS":"admin"}):
            respond_brand(Mock(), "POST")
        self.assertEqual(send.call_args.args[1], 403)

    @patch("app.branding.send_json")
    @patch("app.branding.authenticate_operator", return_value=(401, None))
    def test_anonymous_denied(self, auth, send):
        respond_brand(Mock(), "POST")
        self.assertEqual(send.call_args.args[1], 401)

    def test_legacy_brand_and_unsafe_logo(self):
        from app.branding import validate_brand
        legacy = {key: value for key, value in DEFAULT.items() if key != "logo"}
        self.assertEqual(validate_brand(legacy), DEFAULT)
        for logo in ("https://example.org/logo.png", "data:image/svg+xml;base64,AAAA", "data:image/png;base64,AAAA"):
            with self.assertRaises(ValueError):
                validate_brand(dict(DEFAULT, logo=logo))
