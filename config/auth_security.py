# config/auth_security.py
# Cryptographic security, password hashing, and JWT token management.

import os
import hmac
import json
import base64
import hashlib
import secrets
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional, Tuple

from config.logger import logger

IST = timezone(timedelta(hours=5, minutes=30))
_ENV_JWT_SECRET = os.getenv("JWT_SECRET", "").strip()

# If no secret provided in .env, generate a cryptographically strong 256-bit runtime secret
if not _ENV_JWT_SECRET or _ENV_JWT_SECRET == "gujarat_exam_agent_secure_secret_key_2026_aiml":
    if os.getenv("ENVIRONMENT", "development").lower() == "production":
        logger.error("[SECURITY ALERT] JWT_SECRET must be explicitly set to a strong unique secret in production .env!")
    _RUNTIME_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
    JWT_SECRET = _RUNTIME_SECRET
else:
    JWT_SECRET = _ENV_JWT_SECRET

JWT_ALGORITHM = "HS256"

def validate_jwt_secret_strength() -> bool:
    """Validates JWT secret security posture at system startup."""
    if not JWT_SECRET or len(JWT_SECRET) < 32:
        logger.warning("[Security] JWT_SECRET is shorter than 32 characters. Consider using a 64+ char secret.")
        return False
    logger.info("[Security] JWT cryptographic secret verified and active.")
    return True

def _base64url_encode(data: bytes) -> str:
    """Base64 URL-safe encoding without padding."""
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')

def _base64url_decode(data: str) -> bytes:
    """Base64 URL-safe decoding with padding restored."""
    rem = len(data) % 4
    if rem > 0:
        data += '=' * (4 - rem)
    return base64.urlsafe_b64decode(data.encode('utf-8'))

# Pre-computed dummy salt and hash for constant-time side-channel timing mitigation
_DUMMY_SALT: str = "00112233445566778899aabbccddeeff"
_DUMMY_HASH: str = hashlib.pbkdf2_hmac('sha256', b"dummy_password_constant_time", _DUMMY_SALT.encode('utf-8'), 100000).hex()

def hash_password(password: str) -> Tuple[str, str]:
    """
    Hashes a password using PBKDF2-HMAC-SHA256 with a cryptographically secure random salt.
    Returns (hex_hash, salt_hex).
    """
    salt = secrets.token_hex(16)
    pwd_bytes = password.encode('utf-8')
    salt_bytes = salt.encode('utf-8')
    derived = hashlib.pbkdf2_hmac('sha256', pwd_bytes, salt_bytes, 100000)
    return derived.hex(), salt

def verify_password(password: str, stored_hash: Optional[str], salt: Optional[str]) -> bool:
    """
    Verifies a password against the stored PBKDF2 hash using constant-time comparison.
    Guarantees constant-time execution even if stored_hash or salt is missing/empty.
    """
    if not password:
        return False

    safe_salt = salt if salt and len(salt) >= 16 else _DUMMY_SALT
    safe_hash = stored_hash if stored_hash and len(stored_hash) == 64 else _DUMMY_HASH

    pwd_bytes = password.encode('utf-8')
    salt_bytes = safe_salt.encode('utf-8')
    derived = hashlib.pbkdf2_hmac('sha256', pwd_bytes, salt_bytes, 100000)
    matches = hmac.compare_digest(derived.hex(), safe_hash)

    if not stored_hash or not salt:
        return False
    return matches

def create_jwt_token(payload: Dict[str, Any], expires_days: int = 30) -> str:
    """
    Creates an HMAC-SHA256 signed JWT token valid for `expires_days`.
    """
    now = datetime.now(timezone.utc)
    exp = now + timedelta(days=expires_days)

    token_payload = {
        **payload,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp())
    }

    header = {"alg": "HS256", "typ": "JWT"}
    
    header_json = json.dumps(header, separators=(',', ':')).encode('utf-8')
    payload_json = json.dumps(token_payload, separators=(',', ':')).encode('utf-8')

    header_b64 = _base64url_encode(header_json)
    payload_b64 = _base64url_encode(payload_json)

    signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
    signature = hmac.new(JWT_SECRET.encode('utf-8'), signing_input, hashlib.sha256).digest()
    sig_b64 = _base64url_encode(signature)

    return f"{header_b64}.{payload_b64}.{sig_b64}"

def verify_jwt_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verifies a JWT token's signature and expiration.
    Returns decoded payload if valid, None otherwise.
    """
    if not token or token.count('.') != 2:
        return None

    try:
        header_b64, payload_b64, sig_b64 = token.split('.')
        signing_input = f"{header_b64}.{payload_b64}".encode('utf-8')
        expected_sig = hmac.new(JWT_SECRET.encode('utf-8'), signing_input, hashlib.sha256).digest()
        actual_sig = _base64url_decode(sig_b64)

        if not hmac.compare_digest(expected_sig, actual_sig):
            logger.warning("Invalid JWT signature.")
            return None

        payload_bytes = _base64url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode('utf-8'))

        # Check expiration
        exp = payload.get("exp")
        if exp and datetime.now(timezone.utc).timestamp() > exp:
            logger.warning("Expired JWT token.")
            return None

        return payload

    except Exception as e:
        logger.error(f"JWT verification error: {e}")
        return None
