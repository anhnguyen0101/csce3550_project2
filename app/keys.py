from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

def generate_rsa_private_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)

def serialize_private_key_pem(key_obj) -> bytes:
    # PKCS#1 (TraditionalOpenSSL), unencrypted
    return key_obj.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
