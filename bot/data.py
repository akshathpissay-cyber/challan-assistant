"""Mock challan data access. Everything here is fake (see data/challans.json _meta)."""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from functools import lru_cache

from . import config


def today() -> date:
    if config.FIXED_TODAY:
        return date.fromisoformat(config.FIXED_TODAY)
    return datetime.now(config.TZ).date()


def normalise_vehicle(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


@lru_cache(maxsize=1)
def _load() -> dict:
    return json.loads(config.DATA_PATH.read_text(encoding="utf-8"))


def all_challans() -> list[dict]:
    return _load()["challans"]


def by_vehicle(vehicle_no: str) -> list[dict]:
    key = normalise_vehicle(vehicle_no)
    return [c for c in all_challans() if normalise_vehicle(c["vehicle_no"]) == key]


def by_id(challan_id: str) -> dict | None:
    key = normalise_vehicle(challan_id)
    for c in all_challans():
        if normalise_vehicle(c["challan_id"]) == key:
            return c
    return None


def known_vehicle(vehicle_no: str) -> bool:
    key = normalise_vehicle(vehicle_no)
    clean = normalise_vehicle(_load()["_meta"]["clean_vehicle_with_no_challans"])
    return key == clean or bool(by_vehicle(vehicle_no))


def looks_like_demo(value: str) -> bool:
    return "DEMO" in value.upper()


def pretty_date(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return d.strftime("%-d %b %Y")


def pretty_datetime(iso: str) -> str:
    dt = datetime.fromisoformat(iso)
    return dt.strftime("%-d %b %Y, %-I:%M %p")


def for_user(c: dict) -> dict:
    """The challan as the model should see it: plain fields plus computed days_left."""
    pay_by = date.fromisoformat(c["pay_by"])
    days_left = (pay_by - today()).days
    out = {
        "challan_id": c["challan_id"],
        "vehicle_no": c["vehicle_no"],
        "offence_plain": c["offence_plain"],
        "offence_section": c["offence_section"],
        "issued_by": c["issued_by"],
        "device": c["device"],
        "location": c["location"],
        "direction": c["direction"],
        "when": pretty_datetime(c["datetime"]),
        "amount_rupees": c["amount"],
        "amount_note": "illustrative demo amount, not an official fine",
        "pay_by": pretty_date(c["pay_by"]),
        "days_left": days_left,
        "deadline_state": "passed" if days_left < 0 else ("due very soon" if days_left <= 3 else "open"),
        "status": c["status"],
        "dispute_status": c["dispute_status"],
        "evidence_note": c["evidence_note"],
        "notified_via": c["notified_via"],
    }
    for extra in ("after_deadline_note", "dispute_ticket", "dispute_filed_on", "dispute_owner",
                  "dispute_note", "rejection_reason", "paid_on", "receipt_ref"):
        if extra in c:
            out[extra] = c[extra]
    return out
