"""
app/core/auth.py

Authentication for the ZANSHIN-DR command console: bcrypt password
hashing, short-lived JWT access tokens, and a terminal-printed one-time
code for password recovery.

This is a single-operator demo-grade implementation (in-memory user
store, no persistence). It is intentionally small and has not been
security-audited; do not expose it to an untrusted network as-is.

Configuration (environment variables):
    ZDR_JWT_SECRET       Signing key for access tokens. If unset, a random
                         key is generated at startup, so tokens do not
                         survive a restart.
    ZDR_ADMIN_USER       Operator username (default: "admin").
    ZDR_ADMIN_PASSWORD   Operator password. If unset, a random password is
                         generated at startup and printed once to the
                         server terminal.
"""

from __future__ import annotations

import datetime as dt
import hmac
import os
import secrets

import bcrypt
import jwt

ALGORITHM = "HS256"
TOKEN_LIFETIME = dt.timedelta(hours=8)
OTP_LIFETIME = dt.timedelta(minutes=10)
OTP_MAX_ATTEMPTS = 5
MIN_PASSWORD_LENGTH = 8

SECRET_KEY = os.environ.get("ZDR_JWT_SECRET") or secrets.token_urlsafe(48)

# username -> bcrypt hash
_USERS_DB: dict[str, str] = {}

# username -> {"otp": str, "expires": datetime, "attempts": int}
_OTP_DB: dict[str, dict] = {}


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def _bootstrap_admin() -> None:
    """Create the operator account from the environment (or a random password)."""
    username = os.environ.get("ZDR_ADMIN_USER", "admin")
    password = os.environ.get("ZDR_ADMIN_PASSWORD")

    generated = password is None
    if generated:
        password = secrets.token_urlsafe(12)

    _USERS_DB[username] = hash_password(password)

    if generated:
        print("\n" + "=" * 64)
        print(" [ZANSHIN-DR] No ZDR_ADMIN_PASSWORD set - generated credentials:")
        print(f"   username: {username}")
        print(f"   password: {password}")
        print(" Set ZDR_ADMIN_PASSWORD to choose your own.")
        print("=" * 64 + "\n")


_bootstrap_admin()


def user_exists(username: str) -> bool:
    return username in _USERS_DB


def authenticate_user(username: str, password: str) -> bool:
    hashed = _USERS_DB.get(username)
    if not hashed:
        return False
    return verify_password(password, hashed)


def create_access_token(username: str) -> str:
    payload = {"sub": username, "exp": _now() + TOKEN_LIFETIME}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str) -> str | None:
    """Return the username a valid token was issued to, else None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    username = payload.get("sub")
    return username if username in _USERS_DB else None


def generate_otp(username: str) -> str:
    """
    Create a 6-digit one-time code for password recovery and print it to
    the server terminal. (A real deployment would deliver it by SMS or
    email; the terminal keeps the demo self-contained.) Returns "" for an
    unknown user.
    """
    if username not in _USERS_DB:
        return ""

    otp = f"{secrets.randbelow(1_000_000):06d}"
    _OTP_DB[username] = {"otp": otp, "expires": _now() + OTP_LIFETIME, "attempts": 0}

    print("\n" + "=" * 64)
    print(f" [ZANSHIN-DR] Password reset code for '{username}': {otp}")
    print("=" * 64 + "\n")
    return otp


def reset_password_with_otp(username: str, otp: str, new_password: str) -> tuple[bool, str]:
    record = _OTP_DB.get(username)
    if not record:
        return False, "No reset code requested for this user."
    if _now() > record["expires"]:
        del _OTP_DB[username]
        return False, "Reset code has expired. Request a new one."
    if record["attempts"] >= OTP_MAX_ATTEMPTS:
        del _OTP_DB[username]
        return False, "Too many attempts. Request a new reset code."
    if not hmac.compare_digest(record["otp"], otp.strip()):
        record["attempts"] += 1
        return False, "Invalid reset code."
    if len(new_password) < MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {MIN_PASSWORD_LENGTH} characters."

    _USERS_DB[username] = hash_password(new_password)
    del _OTP_DB[username]
    return True, "Password updated."
