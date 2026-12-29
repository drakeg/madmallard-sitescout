"""First-visit GUI administrator creation and self-service password change."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app import accounts
from app.accounts_api import respond
from scripts.create_first_owner import main


class OwnerBootstrapTests(unittest.TestCase):
    def test_maintenance_command_creates_only_one_owner(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
            'SITESCOUT_DATABASE_URL': '', 'SITESCOUT_ACCOUNTS_DB': str(Path(temp) / 'accounts.db')
        }):
            with patch('getpass.getpass', side_effect=['sample-password-4567', 'sample-password-4567']):
                main(['--username', 'firstadmin'])
            with accounts.database() as db:
                self.assertEqual(accounts.settings(db)['setup'], 'complete')
                self.assertEqual(accounts.execute(db, 'SELECT role FROM ss_users').fetchone()['role'], 'owner')
            with patch('getpass.getpass', side_effect=['another-password-5678', 'another-password-5678']):
                with self.assertRaises(SystemExit):
                    main(['--username', 'secondadmin'])
            with accounts.database() as db:
                self.assertEqual(accounts.execute(db, 'SELECT COUNT(*) AS n FROM ss_users').fetchone()['n'], 1)

    def test_first_visit_setup_api_creates_chosen_owner_and_closes(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
            'SITESCOUT_DATABASE_URL': '', 'SITESCOUT_ACCOUNTS_DB': str(Path(temp) / 'accounts.db')
        }):
            req=Mock()
            raw=json.dumps({'action':'setup','username':'unknown','password':'an-example-password-1234'}).encode()
            req.headers={'Origin':'https://local.test','Host':'local.test','Content-Length':str(len(raw)),'Content-Type':'application/json'}
            req.rfile=io.BytesIO(raw)
            req.wfile=io.BytesIO()
            respond(req)
            self.assertEqual(req.send_response.call_args.args[0],200)
            result=json.loads(req.wfile.getvalue())
            self.assertEqual(result['user'],{'username':'unknown','role':'owner'})
            self.assertTrue(any(call.args[0]=='Set-Cookie' for call in req.send_header.call_args_list))
            with accounts.database() as db:
                self.assertEqual(accounts.execute(db,'SELECT COUNT(*) AS n FROM ss_users').fetchone()['n'],1)
                self.assertEqual(accounts.settings(db)['setup'],'complete')
                self.assertEqual(accounts.login(db,'unknown','an-example-password-1234')[1],None)
            req2=Mock()
            req2.headers=req.headers
            req2.rfile=io.BytesIO(raw)
            req2.wfile=io.BytesIO()
            respond(req2)
            self.assertEqual(req2.send_response.call_args.args[0],400)
            self.assertIn('already complete',req2.wfile.getvalue().decode())

    def test_change_password_invalidates_sessions(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
            'SITESCOUT_DATABASE_URL':'','SITESCOUT_ACCOUNTS_DB':str(Path(temp)/'accounts.db')
        }):
            with accounts.database() as db:
                accounts.migrate(db)
                accounts.setup(db,'firstadmin','first-password-1234')
                session,error=accounts.login(db,'firstadmin','first-password-1234')
                self.assertIsNone(error)
                actor=accounts.identity(db,session)
                with self.assertRaises(accounts.AccountError):
                    accounts.change_password(db,actor,'wrong-password-123','replacement-password-456')
                accounts.change_password(db,actor,'first-password-1234','replacement-password-456')
                self.assertIsNone(accounts.identity(db,session))
                tok,error=accounts.login(db,'firstadmin','replacement-password-456')
                self.assertIsNone(error)
                self.assertIsNotNone(accounts.identity(db,tok))
                self.assertEqual(accounts.login(db,'firstadmin','first-password-1234')[1], 'Invalid username or password')
