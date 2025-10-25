# tests/test_auth.py
import base64
import json
import time
import sqlite3
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization


def b64url_to_int(s: str) -> int:
    # add padding if needed
    pad = (-len(s)) % 4
    s += "=" * pad
    return int.from_bytes(base64.urlsafe_b64decode(s.encode("ascii")), "big")


def jwk_to_public_key(jwk):
    n = b64url_to_int(jwk["n"])
    e = b64url_to_int(jwk["e"])
    pub_numbers = rsa.RSAPublicNumbers(e, n)
    return pub_numbers.public_key()


def load_pubkey_for_kid_from_jwks(jwks, kid: str):
    for k in jwks["keys"]:
        if k["kid"] == kid:
            return jwk_to_public_key(k)
    return None


def test_auth_valid_token_verifies_with_jwks(server_env):
    base = server_env["base_url"]
    http_get_json = server_env["http_get_json"]
    http_post_json = server_env["http_post_json"]

    # 1) fetch JWKS (valid keys only)
    jwks = http_get_json(base + "/.well-known/jwks.json")
    assert "keys" in jwks and len(jwks["keys"]) >= 1

    # 2) request token (valid key)
    resp = http_post_json(base + "/auth", payload={"username": "userABC"})
    # Support either {"token": "..."} or raw token string
    token = resp["token"] if isinstance(resp, dict) and "token" in resp else resp
    assert isinstance(token, str) and len(token.split(".")) == 3

    # 3) extract header to get kid
    header = jwt.get_unverified_header(token)
    assert "kid" in header
    kid = header["kid"]

    # 4) find the public key for that kid in JWKS and verify
    pubkey = load_pubkey_for_kid_from_jwks(jwks, kid)
    assert pubkey is not None, "Valid token's kid must exist in JWKS"

    decoded = jwt.decode(token, pubkey, algorithms=["RS256"], options={"require": ["exp", "iat"]})
    assert decoded["sub"] == "userABC"


def test_auth_expired_uses_expired_key_not_in_jwks(server_env):
    base = server_env["base_url"]
    http_get_json = server_env["http_get_json"]
    http_post_json = server_env["http_post_json"]
    db = server_env["db"]

    jwks = http_get_json(base + "/.well-known/jwks.json")
    jwks_kids = {k["kid"] for k in jwks["keys"]}

    # Ask explicitly for expired key
    resp = http_post_json(base + "/auth?expired=1", payload={"username": "userABC"})
    token = resp["token"] if isinstance(resp, dict) and "token" in resp else resp
    header = jwt.get_unverified_header(token)
    kid = header["kid"]

    # The expired token's kid should NOT be in JWKS
    assert kid not in jwks_kids

    # (Optional) Show that we cannot verify because the key isn't published
    pub = next((k for k in jwks["keys"] if k["kid"] == kid), None)
    assert pub is None
