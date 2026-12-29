"""
tests/conftest.py

Pin the auth configuration before any app module is imported, so tests
never depend on a randomly generated password or signing key.
"""

import os

os.environ["ZDR_ADMIN_USER"] = "admin"
os.environ["ZDR_ADMIN_PASSWORD"] = "test-password-123"
os.environ["ZDR_JWT_SECRET"] = "test-secret-key-that-is-at-least-32-bytes-long"
