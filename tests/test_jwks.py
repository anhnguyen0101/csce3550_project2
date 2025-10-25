# tests/test_jwks.py
import time
import sqlite3

REQUIRED_JWK_FIELDS = {"kty", "use", "alg", "kid", "n", "e"}

def test_jwks_only_valid_keys_and_fields(server_env):
    base = server_env["base_url"]
    db = server_env["db"]
    http_get_json = server_env["http_get_json"]

    jwks = http_get_json(base + "/.well-known/jwks.json")
    assert "keys" in jwks
    assert isinstance(jwks["keys"], list)
    assert len(jwks["keys"]) >= 1

    # All keys have required fields
    for k in jwks["keys"]:
        assert REQUIRED_JWK_FIELDS.issubset(k.keys())
        assert k["kty"] == "RSA"
        assert k["use"] == "sig"
        assert k["alg"] == "RS256"
        assert k["kid"]

    # Confirm none of the expired DB kids appear in JWKS
    now = int(time.time())
    conn = sqlite3.connect(db.DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT kid FROM keys WHERE exp <= ?", (now,))
    expired_kids = {str(row[0]) for row in cur.fetchall()}
    conn.close()

    jwks_kids = {k["kid"] for k in jwks["keys"]}
    assert expired_kids.isdisjoint(jwks_kids)
