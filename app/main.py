# app/main.py
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import base64, json, time, jwt

from app.db import init_db, ensure_seed_keys, select_key, get_all_valid_keys
from app.jwks import private_pem_to_public_jwk

HOST = "localhost"
PORT = 8080

# ------------------ small helpers ------------------
def parse_basic_auth(header_val: str):
    """
    Returns (username, password) if Authorization: Basic ... is present; else (None, None).
    """
    try:
        if not header_val or not header_val.startswith("Basic "):
            return None, None
        raw = header_val.split(" ", 1)[1]
        dec = base64.b64decode(raw).decode("utf-8")
        if ":" in dec:
            u, p = dec.split(":", 1)
            return u, p
    except Exception:
        pass
    return None, None

class MyServer(BaseHTTPRequestHandler):
    # ---- common JSON writer ----
    def _write_json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ---- allowed methods ----
    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/auth":
            self.handle_auth(parsed)
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/.well-known/jwks.json":
            self.handle_jwks()
            return
        if parsed.path == "/":
            self._write_json(200, {"ok": True})
            return
        self.send_response(404)
        self.end_headers()

    # ---- block the others (per your original) ----
    def do_PUT(self):    self.send_error(405)
    def do_PATCH(self):  self.send_error(405)
    def do_DELETE(self): self.send_error(405)
    def do_HEAD(self):   self.send_error(405)

    # ------------------ /auth ------------------
    def handle_auth(self, parsed):
        qs = parse_qs(parsed.query or "")
        use_expired = "expired" in qs  # presence of the flag selects an expired DB key

        # (Optional) accept Basic Auth or JSON body; but we don't truly authenticate.
        username = "userABC"
        ba_user, _ = parse_basic_auth(self.headers.get("Authorization"))
        if ba_user:
            username = ba_user
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 0 and "application/json" in (self.headers.get("Content-Type") or ""):
                raw = self.rfile.read(length)
                body = json.loads(raw.decode("utf-8"))
                username = body.get("username", username)
        except Exception:
            pass

        row = select_key(expired=use_expired)
        if not row:
            self._write_json(500, {"error": "No appropriate key found in DB"})
            return

        kid = row["kid"]
        pem = bytes(row["key"])  # BLOB → bytes

        now = int(time.time())
        # Token lifetime is independent of key expiry (spec requires using an expired *key* when flag is present)
        claims = {
            "sub": username,
            "iat": now,
            "exp": now + 15 * 60,  # 15 minutes
        }
        headers = {"kid": str(kid), "alg": "RS256"}

        try:
            token = jwt.encode(claims, pem, algorithm="RS256", headers=headers)
            if isinstance(token, bytes):  # PyJWT <=2.0 safety
                token = token.decode("utf-8")
        except Exception as e:
            self._write_json(500, {"error": f"JWT signing failed: {type(e).__name__}"})
            return

        # Return JSON so graders/clients can easily parse it
        self._write_json(200, {"token": token})

    # --------------- /.well-known/jwks.json ---------------
    def handle_jwks(self):
        rows = get_all_valid_keys()
        keys = []
        for r in rows:
            pem = bytes(r["key"])
            kid = r["kid"]
            keys.append(private_pem_to_public_jwk(pem, kid))
        self._write_json(200, {"keys": keys})


if __name__ == "__main__":
    # On "server startup": create the DB/table and make sure we have
    # at least one expired key and one valid key.
    init_db()
    ensure_seed_keys()

    server = HTTPServer((HOST, PORT), MyServer)
    print(f"Server running on http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
