"""Masking for logs and for anything sensitive a user pastes into chat."""
from __future__ import annotations

import hashlib
import re

VEHICLE = re.compile(r"\b([A-Z]{2})[\s-]?(\d{1,2})[\s-]?([A-Z]{0,4})[\s-]?(\d{3,4})\b", re.IGNORECASE)
PHONE = re.compile(r"(\+?\d[\d\s-]{8,}\d)")
OTP_CONTEXT = re.compile(r"\b(otp|one[\s-]?time|pin|cvv|password|passcode)\b", re.IGNORECASE)
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
AADHAAR = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b")
# 4-8 digit codes that are not part of a vehicle number or ID like MH-00-DEMO-0001 / DEMO-CH-1001
SHORT_CODE = re.compile(r"(?<![-\w])\d{4,8}(?![-\w])")


def sender_key(from_number: str) -> str:
    """Stable, non-reversible key for a WhatsApp sender, used as the DB id."""
    return hashlib.sha256(from_number.encode("utf-8")).hexdigest()[:16]


def mask_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 6:
        return "***"
    return f"{value.split(':')[0] + ':' if ':' in value else ''}+{digits[:2]}******{digits[-2:]}"


def mask_vehicle(text: str) -> str:
    return VEHICLE.sub(lambda m: f"{m.group(1).upper()}-{m.group(2)}-**-{m.group(4)[-2:].rjust(4, '*')}", text)


def for_log(text: str) -> str:
    """Mask vehicle numbers, phone numbers and secrets before anything is printed or logged."""
    text = redact_secrets(text)[0]
    text = mask_vehicle(text)
    text = PHONE.sub(lambda m: mask_phone(m.group(1)), text)
    return text


def redact_secrets(text: str) -> tuple[str, list[str]]:
    """Remove OTPs, card numbers and Aadhaar-like numbers from a user's message.

    Returns (redacted_text, kinds_found). The redacted text is what gets stored and sent to Claude,
    so a secret never sits in memory or in the model context.
    """
    found: list[str] = []

    def _card(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19:
            found.append("card number")
            return "[card number removed]"
        return m.group(0)

    out = CARD.sub(_card, text)  # cards first, so a 16-digit card isn't half-matched as Aadhaar
    out = AADHAAR.sub(lambda m: (found.append("Aadhaar-like number"), "[12-digit number removed]")[1], out)
    if OTP_CONTEXT.search(out):
        new = SHORT_CODE.sub("[code removed]", out)
        if new != out:
            found.append("OTP/PIN")
            out = new
    return out, sorted(set(found))
