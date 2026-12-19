"""Persistent account and settings store. PostgreSQL or explicitly selected SQLite."""
import os
import re
import sqlite3
import hashlib
import hmac
import secrets
import time
from contextlib import contextmanager

class AccountError(ValueError):
    pass

def configured():
    return bool(os.environ.get("SITESCOUT_DATABASE_URL") or os.environ.get("SITESCOUT_ACCOUNTS_DB"))

@contextmanager
def database():
    url = os.environ.get("SITESCOUT_DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row
        conn = psycopg.connect(url, connect_timeout=5, row_factory=dict_row)
    else:
        path = os.environ.get("SITESCOUT_ACCOUNTS_DB")
        if not path:
            raise AccountError("Account database is not configured")
        conn = sqlite3.connect(path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
    try:
        if not url:
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def execute(db, sql, args=()):
    if not isinstance(db, sqlite3.Connection):
        sql = sql.replace("?", "%s")
    return db.execute(sql, args)

def migrate(db):
    if not isinstance(db, sqlite3.Connection):
        execute(db, "SELECT pg_advisory_xact_lock(193847120)")
    for sql in (
        "CREATE TABLE IF NOT EXISTS ss_settings (name TEXT PRIMARY KEY, value TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS ss_users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL, active INTEGER NOT NULL)",
        "CREATE TABLE IF NOT EXISTS ss_sessions (digest TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES ss_users(username), expires BIGINT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS ss_events (id TEXT PRIMARY KEY, actor TEXT NOT NULL, event TEXT NOT NULL, created BIGINT NOT NULL)",
    ):
        execute(db, sql)
    execute(db, "INSERT INTO ss_settings(name,value) VALUES ('capture_enabled','false') ON CONFLICT(name) DO NOTHING")
    execute(db, "INSERT INTO ss_settings(name,value) VALUES ('scan_limit','5') ON CONFLICT(name) DO NOTHING")
    execute(db, "INSERT INTO ss_settings(name,value) VALUES ('setup','pending') ON CONFLICT(name) DO NOTHING")

def lock(db):
    if not isinstance(db, sqlite3.Connection):
        execute(db, "SELECT value FROM ss_settings WHERE name='setup' FOR UPDATE").fetchone()

def now():
    return int(time.time())

def audit(db, actor, event):
    execute(db, "INSERT INTO ss_events VALUES (?,?,?,?)", (secrets.token_hex(16), actor, event, now()))

def username_check(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_.@-]{3,100}", name):
        raise AccountError("Enter a username of 3–100 letters, numbers or ._@-")
    if name.lower() == "system":
        raise AccountError("Username is reserved")
    return name.lower()

def password_hash(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 1024:
        raise AccountError("Password must contain 12–1024 characters")
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=32)
    return salt + ":" + digest.hex()

def verify(password, stored):
    if not isinstance(password, str) or len(password) > 1024:
        return False
    salt, digest = stored.split(":")
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=32)
    return hmac.compare_digest(actual.hex(), digest)

def settings(db):
    return {r["name"]: r["value"] for r in execute(db, "SELECT name,value FROM ss_settings")}

def setup(db, name, password, code):
    lock(db)
    if settings(db)["setup"] != "pending":
        raise AccountError("Initial setup is already complete")
    expected = os.environ.get("SITESCOUT_SETUP_TOKEN", "")
    if len(expected) < 32 or not isinstance(code, str) or not hmac.compare_digest(code.encode(), expected.encode()):
        raise AccountError("Invalid setup authorization")
    name = username_check(name)
    execute(db, "INSERT INTO ss_users VALUES (?,?,?,1)", (name, password_hash(password), "owner"))
    execute(db, "UPDATE ss_settings SET value='complete' WHERE name='setup'")
    audit(db, name, "owner_created")

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def throttle(db, actor, event, limit, window):
    lock(db)
    n = execute(db, "SELECT COUNT(*) AS n FROM ss_events WHERE actor=? AND event=? AND created>?", (actor,event,now()-window)).fetchone()["n"]
    if n >= limit:
        return False
    audit(db, actor, event)
    return True

def login(db, name, password):
    lock(db)
    if not throttle(db, "system", "login_attempt", 20, 60):
        return None, "Too many login attempts; retry later"
    try:
        name = username_check(name)
    except AccountError:
        name = ""
    row = execute(db, "SELECT * FROM ss_users WHERE username=?", (name,)).fetchone()
    # Perform comparable password work even for nonexistent users.
    stored = row["password_hash"] if row else "0"*32 + ":" + "0"*64
    if not verify(password, stored) or not row or not row["active"]:
        return None, "Invalid username or password"
    token = secrets.token_urlsafe(32)
    execute(db, "DELETE FROM ss_sessions WHERE expires<=?", (now(),))
    execute(db, "INSERT INTO ss_sessions VALUES (?,?,?)", (digest(token), name, now()+3600))
    audit(db, name, "login")
    return token, None

def identity(db, token):
    if not token or len(token) > 128:
        return None
    row = execute(db, "SELECT u.username,u.role FROM ss_users u JOIN ss_sessions s ON s.username=u.username WHERE s.digest=? AND s.expires>? AND u.active=1", (digest(token),now())).fetchone()
    return dict(row) if row else None

def logout(db, token):
    if token:
        execute(db, "DELETE FROM ss_sessions WHERE digest=?", (digest(token),))

def administer(db, actor, data):
    lock(db)
    # Recheck role inside serialized mutation transaction.
    row = execute(db, "SELECT role,active FROM ss_users WHERE username=?", (actor["username"],)).fetchone()
    if not row or not row["active"] or row["role"] not in ("owner","admin"):
        raise PermissionError("Administrator access required")
    role = row["role"]
    action = data.get("action")
    if action == "settings":
        enabled, limit = data.get("capture_enabled"), data.get("scan_limit")
        if type(enabled) is not bool or type(limit) is not int or not 1 <= limit <= 20:
            raise AccountError("Scan limit must be 1–20 per minute")
        for key,value in (("capture_enabled",str(enabled).lower()),("scan_limit",str(limit))):
            execute(db, "UPDATE ss_settings SET value=? WHERE name=?", (value,key))
        audit(db, actor["username"], "settings_updated")
    elif action in ("create_user","update_user"):
        name = username_check(data.get("username"))
        target = execute(db, "SELECT role FROM ss_users WHERE username=?", (name,)).fetchone()
        new_role = data.get("role")
        if new_role not in ("admin","operator") or (role != "owner" and new_role != "operator"):
            raise PermissionError("Only the owner may manage administrators")
        if target and (target["role"] == "owner" or (role != "owner" and target["role"] == "admin")):
            raise PermissionError("Cannot modify this account")
        if action == "create_user":
            if target:
                raise AccountError("Username already exists")
            execute(db, "INSERT INTO ss_users VALUES (?,?,?,1)", (name,password_hash(data.get("password")),new_role))
        else:
            if not target or type(data.get("active")) is not bool:
                raise AccountError("Select an existing account and active status")
            execute(db, "UPDATE ss_users SET role=?,active=? WHERE username=?", (new_role,int(data["active"]),name))
            if data.get("password"):
                execute(db, "UPDATE ss_users SET password_hash=? WHERE username=?", (password_hash(data["password"]),name))
            execute(db, "DELETE FROM ss_sessions WHERE username=?", (name,))
        audit(db, actor["username"], action+":"+name)
    elif action != "list":
        raise AccountError("Unknown administration action")
    return {"users":[dict(r) for r in execute(db,"SELECT username,role,active FROM ss_users ORDER BY username")],
            "settings":settings(db),
            "audit":[dict(r) for r in execute(db,"SELECT actor,event,created FROM ss_events ORDER BY created DESC LIMIT 50")]}


def change_password(db, token, current, replacement):
    lock(db)
    actor = identity(db, token)
    if not actor:
        return "Sign in first"
    name = actor["username"]
    if not throttle(db, name, "password_change_attempt", 5, 300):
        return "Too many password attempts; retry later"
    row = execute(db, "SELECT password_hash FROM ss_users WHERE username=?", (name,)).fetchone()
    if not verify(current, row["password_hash"]):
        return "Current password is incorrect"
    new_hash = password_hash(replacement)
    execute(db, "UPDATE ss_users SET password_hash=? WHERE username=?", (new_hash, name))
    execute(db, "DELETE FROM ss_sessions WHERE username=?", (name,))
    audit(db, name, "password_changed")
    return None
