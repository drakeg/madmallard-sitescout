import os
import tempfile
import unittest
from unittest.mock import patch
from app import accounts as a

class AccountsTests(unittest.TestCase):
    def test_setup_roles_settings_and_revocation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"SITESCOUT_ACCOUNTS_DB":tmp+"/accounts.db","SITESCOUT_DATABASE_URL":"","SITESCOUT_SETUP_TOKEN":"x"*32}):
            with a.database() as db:
                a.migrate(db)
                self.assertEqual(a.settings(db)["capture_enabled"],"false")
                with self.assertRaises(a.AccountError):
                    a.setup(db,"owner","strong password 123","wrong")
                a.setup(db,"owner","strong password 123","x"*32)
                with self.assertRaises(a.AccountError):
                    a.setup(db,"other","strong password 123","x"*32)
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
                a.logout(db,owner_token)
                self.assertIsNone(a.identity(db,owner_token))
