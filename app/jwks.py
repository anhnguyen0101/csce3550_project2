from base64 import urlsafe_b64encode
from cryptography.hazmat.primitives.serialization import load_pem_private_key

def _b64url_uint(i: int) -> str:
    length = (i.bit_length() + 7) // 8
    return urlsafe_b64encode(i.to_bytes(length, "big")).rstrip(b"=").decode("ascii")

def private_pem_to_public_jwk(pem: bytes, kid: int):
    priv = load_pem_private_key(pem, password=None)
    pub_nums = priv.public_key().public_numbers()
    return {
        "kty": "RSA",
        "use": "sig",
        "alg": "RS256",
        "kid": str(kid),
        "n": _b64url_uint(pub_nums.n),
        "e": _b64url_uint(pub_nums.e),
    }
