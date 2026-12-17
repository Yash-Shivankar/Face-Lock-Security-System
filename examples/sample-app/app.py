"""A tiny, neutral web app protected by "Sign in with FaceLock" (OpenID Connect + PKCE).

It stands in for ANY application: nothing here is FaceLock-specific except three settings.
Standard library only, plus PyJWT/cryptography to verify the signed ID token.

    set FACELOCK_ISSUER=http://127.0.0.1:8000
    set CLIENT_ID=...  CLIENT_SECRET=...      (from FaceLock > Applications)
    python app.py                              -> http://127.0.0.1:4000

Redirect URL to register in FaceLock: http://127.0.0.1:4000/callback
"""
import base64
import hashlib
import html
import json
import os
import secrets
import urllib.parse
import urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import jwt

ISSUER = os.getenv("FACELOCK_ISSUER", "http://127.0.0.1:8000").rstrip("/")
CLIENT_ID = os.getenv("CLIENT_ID", "")
CLIENT_SECRET = os.getenv("CLIENT_SECRET", "")
PORT = int(os.getenv("PORT", "4000"))
REDIRECT_URI = f"http://127.0.0.1:{PORT}/callback"

SESSIONS: dict[str, dict] = {}  # demo only: in-memory sessions
PENDING: dict[str, dict] = {}   # state -> {verifier, nonce, purpose}


def _get_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


_DISCOVERY = None


def discovery():
    global _DISCOVERY
    if _DISCOVERY is None:
        _DISCOVERY = _get_json(f"{ISSUER}/.well-known/openid-configuration")
    return _DISCOVERY


def login_url(purpose="login", acr=None):
    verifier = secrets.token_urlsafe(48)
    state, nonce = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
    PENDING[state] = {"verifier": verifier, "nonce": nonce, "purpose": purpose}
    q = {
        "client_id": CLIENT_ID, "redirect_uri": REDIRECT_URI, "response_type": "code", "scope": "openid profile email",
        "state": state, "nonce": nonce, "code_challenge_method": "S256",
        "code_challenge": base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("="),
    }
    if acr:
        q["acr_values"] = acr  # step-up: ask for a stronger check than the app's default
    return f"{discovery()['authorization_endpoint']}?{urllib.parse.urlencode(q)}"


def exchange(code, verifier):
    body = urllib.parse.urlencode({
        "grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT_URI, "code_verifier": verifier,
    }).encode()
    auth = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    return _get_json(discovery()["token_endpoint"], body, {
        "Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded",
    })


def verify_id_token(token, nonce):
    jwks = jwt.PyJWKClient(discovery()["jwks_uri"])
    key = jwks.get_signing_key_from_jwt(token).key
    claims = jwt.decode(token, key, algorithms=["RS256"], audience=CLIENT_ID, issuer=discovery()["issuer"])
    if claims.get("nonce") != nonce:
        raise ValueError("nonce mismatch")
    return claims


PAGE = """<!doctype html><meta charset=utf-8><title>Sample App</title>
<style>body{{font-family:system-ui;max-width:640px;margin:3rem auto;padding:0 1rem;color:#1e293b}}
a.btn{{display:inline-block;background:#4f46e5;color:#fff;padding:.6rem 1rem;border-radius:8px;text-decoration:none;margin:.3rem 0}}
.box{{border:1px solid #e2e8f0;border-radius:10px;padding:1rem;margin:1rem 0}} .ok{{color:#15803d}} .err{{color:#b91c1c}}
code{{background:#f1f5f9;padding:.1rem .3rem;border-radius:4px}}</style>
<h1>Sample App</h1><p style="color:#64748b">Any application can use FaceLock as its login. This one has no passwords at all.</p>
{body}"""


class Handler(BaseHTTPRequestHandler):
    def _session(self):
        sid = SimpleCookie(self.headers.get("Cookie", "")).get("sid")
        return SESSIONS.get(sid.value) if sid else None

    def _send(self, body, status=200, headers=None):
        data = PAGE.format(body=body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, url, cookie=None):
        self.send_response(302)
        self.send_header("Location", url)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def do_GET(self):
        path, _, query = self.path.partition("?")
        q = dict(urllib.parse.parse_qsl(query))
        if not CLIENT_ID:
            return self._send("<p class=err>Set CLIENT_ID and CLIENT_SECRET (FaceLock &gt; Applications) and restart.</p>")
        s = self._session()
        if path == "/":
            if not s:
                return self._send('<div class=box><p>You are signed out.</p><a class=btn href="/login">Sign in with FaceLock</a></div>')
            u = s["user"]
            extra = f"<p class=ok>Sensitive action approved at trust level <b>{html.escape(s['step_up'])}</b>.</p>" if s.get("step_up") else ""
            return self._send(
                f"<div class=box><p>Signed in as <b>{html.escape(u['name'])}</b> (#{html.escape(u.get('member_no', ''))}) "
                f"from <b>{html.escape(u.get('org_name', ''))}</b>.</p><p>Verified by: <code>{', '.join(u.get('amr', []))}</code> · "
                f"trust <code>{html.escape(u.get('acr', ''))}</code></p></div>"
                '<div class=box><p>Sensitive action (for example: export records, approve a payment). Needs a fresh ID card + face check.</p>'
                f'<a class=btn href="/sensitive">Do sensitive action</a></div>{extra}<a href="/logout">Sign out</a>'
            )
        if path == "/login":
            return self._redirect(login_url())
        if path == "/sensitive":
            if not s:
                return self._redirect("/")
            return self._redirect(login_url("step_up", acr="high"))
        if path == "/callback":
            pending = PENDING.pop(q.get("state", ""), None)
            if not pending or "code" not in q:
                return self._send(f"<p class=err>Sign-in failed: {html.escape(q.get('error', 'bad state'))}</p><a href='/'>Back</a>", 400)
            tokens = exchange(q["code"], pending["verifier"])
            if "id_token" not in tokens:
                return self._send(f"<p class=err>Token exchange failed: {html.escape(str(tokens))}</p>", 400)
            claims = verify_id_token(tokens["id_token"], pending["nonce"])
            if pending["purpose"] == "step_up":
                if not s or claims["sub"] != s["user"]["sub"]:
                    return self._send("<p class=err>Step-up must be done by the same person.</p><a href='/'>Back</a>", 403)
                s["step_up"] = claims["acr"]
                return self._redirect("/")
            sid = secrets.token_urlsafe(24)
            SESSIONS[sid] = {"user": claims}
            return self._redirect("/", f"sid={sid}; HttpOnly; SameSite=Lax; Path=/")
        if path == "/logout":
            return self._redirect("/", "sid=; Max-Age=0; Path=/")
        self._send("Not found", 404)


if __name__ == "__main__":
    print(f"Sample app on http://127.0.0.1:{PORT}  (FaceLock issuer {ISSUER})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
