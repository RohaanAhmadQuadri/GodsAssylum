from __future__ import annotations

import base64
import io

import pyotp
import qrcode

APP_NAME = "God's Asylum"


def generate_totp_secret() -> str:
    """Generate a base32-encoded TOTP secret (20 bytes → 32 chars)."""
    return pyotp.random_base32()


def get_totp_uri(secret: str, username: str) -> str:
    """Build the otpauth:// URI for QR code generation."""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=username, issuer_name=APP_NAME)


def generate_qr_base64(uri: str) -> str:
    """
    Generate a QR code for the TOTP URI and return it as a base64-encoded PNG string.
    The frontend can render it directly as: <img src="data:image/png;base64,{result}">
    """
    img = qrcode.make(uri)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def verify_totp(secret: str, code: str) -> bool:
    """
    Verify a TOTP code against the secret.
    Allows a 30-second window (valid=1) on each side for clock skew.
    """
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)
