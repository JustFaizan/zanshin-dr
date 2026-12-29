"""
tests/test_auth.py

Unit tests for password hashing, JWT tokens, and one-time-code password reset.
"""

import datetime as dt

import jwt
import pytest

from app.core import auth
from app.core.auth import (
    SECRET_KEY,
    authenticate_user,
    create_access_token,
    generate_otp,
    hash_password,
    reset_password_with_otp,
    user_exists,
    verify_password,
    verify_token,
)

ADMIN_PASSWORD = "test-password-123"


@pytest.fixture(autouse=True)
def _restore_state():
    """Each test starts from the bootstrapped account and no pending codes."""
    users, otps = dict(auth._USERS_DB), dict(auth._OTP_DB)
    yield
    auth._USERS_DB.clear()
    auth._USERS_DB.update(users)
    auth._OTP_DB.clear()
    auth._OTP_DB.update(otps)


def test_password_hashing():
    hashed = hash_password("securepassword123")
    assert verify_password("securepassword123", hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_admin_is_bootstrapped_from_environment():
    assert user_exists("admin")
    assert authenticate_user("admin", ADMIN_PASSWORD) is True
    assert authenticate_user("admin", "wrongpassword") is False
    assert authenticate_user("nonexistent", ADMIN_PASSWORD) is False


def test_no_default_credentials_in_source():
    assert authenticate_user("admin", "admin@123") is False


def test_jwt_token_lifecycle():
    token = create_access_token("admin")
    assert verify_token(token) == "admin"
    assert verify_token("invalid.jwt.token") is None


def test_expired_token_is_rejected():
    expired = jwt.encode(
        {"sub": "admin", "exp": dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)},
        SECRET_KEY,
        algorithm="HS256",
    )
    assert verify_token(expired) is None


def test_token_signed_with_other_key_is_rejected():
    forged = jwt.encode(
        {"sub": "admin", "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)},
        "some-other-secret-key-of-sufficient-length-1234",
        algorithm="HS256",
    )
    assert verify_token(forged) is None


def test_token_for_unknown_user_is_rejected():
    token = jwt.encode(
        {"sub": "ghost", "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)},
        SECRET_KEY,
        algorithm="HS256",
    )
    assert verify_token(token) is None


def test_otp_password_reset():
    otp = generate_otp("admin")
    assert len(otp) == 6 and otp.isdigit()

    ok, _ = reset_password_with_otp("admin", "000000" if otp != "000000" else "111111", "newpass1234")
    assert ok is False

    ok, _ = reset_password_with_otp("admin", otp, "newpass1234")
    assert ok is True
    assert authenticate_user("admin", "newpass1234") is True
    assert authenticate_user("admin", ADMIN_PASSWORD) is False


def test_otp_is_single_use():
    otp = generate_otp("admin")
    assert reset_password_with_otp("admin", otp, "newpass1234")[0] is True
    assert reset_password_with_otp("admin", otp, "another1234")[0] is False


def test_otp_rejects_short_password():
    otp = generate_otp("admin")
    ok, message = reset_password_with_otp("admin", otp, "short")
    assert ok is False and "at least" in message
    assert authenticate_user("admin", ADMIN_PASSWORD) is True


def test_otp_locks_out_after_too_many_wrong_guesses():
    otp = generate_otp("admin")
    wrong = "000000" if otp != "000000" else "111111"
    for _ in range(auth.OTP_MAX_ATTEMPTS):
        reset_password_with_otp("admin", wrong, "newpass1234")
    ok, _ = reset_password_with_otp("admin", otp, "newpass1234")
    assert ok is False


def test_otp_expires():
    otp = generate_otp("admin")
    auth._OTP_DB["admin"]["expires"] = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=1)
    ok, message = reset_password_with_otp("admin", otp, "newpass1234")
    assert ok is False and "expired" in message


def test_otp_for_unknown_user_is_empty():
    assert generate_otp("ghost") == ""
