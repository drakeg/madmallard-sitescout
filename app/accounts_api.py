"""Shared account API for hosted and self-hosted deployments."""
import json
from http.cookies import SimpleCookie, CookieError
from app import accounts as a
from app.capture_session import same_origin, COOKIE
from app.http_api import send_json

def token(headers):
    try:
        return SimpleCookie(headers.get("Cookie",""))[COOKIE].value
    except (KeyError, CookieError, ValueError):
        return ""

def respond(handler):
    if not same_origin(handler.headers):
        return send_json(handler,403,{"error":"Same-origin HTTPS required"})
    try:
        size=int(handler.headers.get("Content-Length","0"))
        if not 0<size<=8192:
            raise ValueError()
        data=json.loads(handler.rfile.read(size))
        if not isinstance(data,dict):
            raise ValueError()
    except (ValueError,TypeError):
        return send_json(handler,400,{"error":"Invalid request"})
    if not a.configured():
        return send_json(handler,503,{"error":"Account database is not configured"})
    cookie=None
    status=200
    try:
        with a.database() as db:
            a.migrate(db)
            action=data.get("action")
            actor=a.identity(db,token(handler.headers))
            if action=="status":
                result={"setup_required":a.settings(db)["setup"]=="pending","user":actor}
            elif action=="setup":
                a.setup(db,data.get("username"),data.get("password"),data.get("setup_token"))
                result={"ok":True}
            elif action=="login":
                session,error=a.login(db,data.get("username"),data.get("password"))
                if error:
                    status=429 if error.startswith("Too many") else 401
                    result={"error":error}
                else:
                    cookie=session+"; Max-Age=3600"
                    result={"ok":True,"user":a.identity(db,session)}
            elif action=="change_password":
                error=a.change_password(db,token(handler.headers),data.get("current_password"),data.get("new_password"))
                if error:
                    status=429 if error.startswith("Too many") else 400
                    result={"error":error}
                else:
                    cookie="; Max-Age=0"
                    result={"ok":True}
            elif action=="logout":
                a.logout(db,token(handler.headers))
                cookie="; Max-Age=0"
                result={"ok":True}
            elif not actor:
                status,result=401,{"error":"Sign in first"}
            else:
                result=a.administer(db,actor,data)
    except PermissionError as exc:
        return send_json(handler,403,{"error":str(exc)})
    except a.AccountError as exc:
        return send_json(handler,400,{"error":str(exc)})
    except Exception:
        return send_json(handler,503,{"error":"Account database operation failed"})
    if cookie is None:
        return send_json(handler,status,result)
    body=json.dumps(result).encode()
    handler.send_response(status)
    handler.send_header("Set-Cookie",COOKIE+"="+cookie+"; Path=/api; HttpOnly; Secure; SameSite=Strict")
    handler.send_header("Content-Type","application/json")
    handler.send_header("Cache-Control","no-store")
    handler.send_header("Content-Length",str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)

def capture_admission(headers):
    if not same_origin(headers):
        return 403,"Same-origin HTTPS required"
    try:
        with a.database() as db:
            a.migrate(db)
            a.lock(db)
            actor=a.identity(db,token(headers))
            if not actor:
                return 401,"Sign in to scan websites"
            settings=a.settings(db)
            if settings["capture_enabled"]!="true":
                return 403,"Scanning is disabled in Administration"
            if not a.throttle(db,actor["username"],"scan_admitted",int(settings["scan_limit"]),60):
                return 429,"Account scan limit reached; retry later"
            if not a.throttle(db,"system","scan_global",30,60):
                return 429,"Deployment scan limit reached; retry later"
            return 200,None
    except Exception:
        return 503,"Account database operation failed"
