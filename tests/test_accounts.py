import os
from contextlib import contextmanager
import tempfile
import json
import io
from app.branding import respond_brand
from app.capture_session import COOKIE
import unittest
from unittest.mock import patch
from app import accounts as a

@contextmanager
def test_database(tmp):
    url = os.environ.get("SITESCOUT_TEST_POSTGRES_URL", "")
    with patch.dict(os.environ, {"SITESCOUT_ACCOUNTS_DB":tmp+"/accounts.db","SITESCOUT_DATABASE_URL":url,"SITESCOUT_SETUP_TOKEN":"test-setup-authorization-for-ci-use-only-123456"}, clear=False):
        yield

class AccountsTests(unittest.TestCase):
    def test_setup_roles_settings_and_revocation(self):
        with tempfile.TemporaryDirectory() as tmp, test_database(tmp):
            with a.database() as db:
                a.migrate(db)
                self.assertEqual(a.settings(db)["capture_enabled"],"false")
                with self.assertRaises(PermissionError):
                    a.setup(db,"owner","strong password 123")
                with self.assertRaises(PermissionError):
                    a.setup(db,"owner","strong password 123","incorrect")
                self.assertEqual(a.settings(db)["setup"],"pending")
                self.assertEqual(a.execute(db,"SELECT COUNT(*) AS n FROM ss_users").fetchone()["n"],0)
                a.setup(db,"owner","strong password 123","test-setup-authorization-for-ci-use-only-123456")
                with self.assertRaises(a.AccountError):
                    a.setup(db,"other","strong password 123","test-setup-authorization-for-ci-use-only-123456")
                owner_token,error=a.login(db,"owner","strong password 123")
                self.assertIsNone(error)
                owner=a.identity(db,owner_token)
                a.administer(db,owner,{"action":"create_user","username":"operator","password":"another password 123","role":"operator"})
                a.administer(db,owner,{"action":"settings","capture_enabled":True,"scan_limit":7})
            with a.database() as db:
                a.migrate(db)
                self.assertEqual(a.settings(db)["scan_limit"],"7")
                token,error=a.login(db,"operator","another password 123")
                self.assertIsNone(error)
                user=a.identity(db,token)
                with self.assertRaises(PermissionError):
                    a.administer(db,user,{"action":"settings","capture_enabled":False,"scan_limit":1})
                a.administer(db,a.identity(db,owner_token),{"action":"update_user","username":"operator","role":"operator","active":False})
                self.assertIsNone(a.identity(db,token))
                self.assertIsNotNone(a.identity(db,owner_token))
            # Test the real HTTP handler contract with an isolated response recorder.
            from unittest.mock import Mock
            def request(method, token, brand=None):
                handler = Mock()
                raw = json.dumps(brand or {}).encode()
                handler.headers = {"Origin":"https://scan.example.org","Host":"scan.example.org","Content-Type":"application/json","Content-Length":str(len(raw)),"Cookie":COOKIE+"="+token}
                handler.rfile = io.BytesIO(raw)
                handler.wfile = io.BytesIO()
                respond_brand(handler, method)
                return handler.send_response.call_args.args[0], json.loads(handler.wfile.getvalue())
            brand = {"name":"Customer Scout","company":"Customer","accent":"#123456","logo":""}
            self.assertEqual(request("POST", "", brand)[0], 401)
            self.assertEqual(request("POST", token, brand)[0], 401)
            self.assertEqual(request("POST", owner_token, brand), (200, brand))
            self.assertEqual(request("GET", ""), (200, brand))
            with a.database() as db:
                self.assertEqual(json.loads(a.settings(db)["branding"]), brand)
                a.logout(db,owner_token)
                self.assertIsNone(a.identity(db,owner_token))

class OwnerSetupGuardTests(unittest.TestCase):
    def test_missing_server_authorization_disables_setup(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            "SITESCOUT_DATABASE_URL":"", "SITESCOUT_ACCOUNTS_DB":folder+"/account.db",
            "SITESCOUT_SETUP_TOKEN":""},clear=False):
            with a.database() as db:
                a.migrate(db)
                with self.assertRaisesRegex(a.AccountError,"authorization token"):
                    a.setup(db,"firstowner","password longer than 12")
                self.assertEqual(a.settings(db)["setup"],"pending")
                self.assertEqual(a.execute(db,"SELECT COUNT(*) AS n FROM ss_users").fetchone()["n"],0)
