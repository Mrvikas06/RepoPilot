"""Tests for GitHub App JWT signing and installation token refresh."""

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from repopilot.github.auth import sign_app_jwt


def _generate_rsa_pem() -> tuple[str, str]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv, pub


def test_sign_app_jwt_produces_valid_rs256_claims() -> None:
    priv_pem, pub_pem = _generate_rsa_pem()
    token = sign_app_jwt("98765", priv_pem, now=1_700_000_000, ttl_seconds=540)
    decoded = jwt.decode(token, pub_pem, algorithms=["RS256"], options={"verify_exp": False})
    assert decoded["iss"] == "98765"
    assert decoded["iat"] == 1_699_999_940
    assert decoded["exp"] == 1_700_000_540
