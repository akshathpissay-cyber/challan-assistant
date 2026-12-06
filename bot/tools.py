"""Tools Claude can call. All of them work on demo data only and never touch a real system."""
from __future__ import annotations

import re
from typing import Any, Callable

from . import config, data, knowledge, memory, safety

# ---------- schemas (Anthropic tool-use format) ----------

PROBLEM_TYPES = [
    "wrong_vehicle", "previous_owner", "wrong_offence", "duplicate", "signage", "signal_officer",
    "overcharged", "cloned_plate", "paid_pending", "towing", "camera_accuracy", "officer_conduct", "other",
]

TOOL_SCHEMAS: list[dict] = [
    {
        "name": "lookup_challan",
        "description": (
            "Look up DEMO challans by vehicle number (e.g. MH-00-DEMO-0001) or challan ID (e.g. DEMO-CH-1001). "
            "Returns each challan with plain-language offence, evidence note, amount (demo), pay-by date and "
            "days_left computed from today. Call this whenever the user gives a vehicle number or challan ID."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "vehicle_no": {"type": "string", "description": "Vehicle number as the user typed it"},
                "challan_id": {"type": "string", "description": "Challan ID, if the user gave one instead"},
            },
        },
    },
    {
        "name": "get_payment_steps",
        "description": (
            "Step-by-step guidance for paying a specific challan on the OFFICIAL portal, adjusted to its status "
            "(unpaid, paid, paid-but-pending, under review). Never returns a payment link."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"challan_id": {"type": "string"}},
            "required": ["challan_id"],
        },
    },
    {
        "name": "start_dispute",
        "description": (
            "Create a MOCK grievance ticket for a challan after the user confirms they want to question it. "
            "Checks eligibility, routes it to the owning office and returns the evidence checklist. "
            "Nothing is filed with any real authority."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "challan_id": {"type": "string"},
                "problem_type": {"type": "string", "enum": PROBLEM_TYPES},
                "reason": {"type": "string", "description": "The user's reason in one or two sentences"},
            },
            "required": ["challan_id", "problem_type", "reason"],
        },
    },
    {
        "name": "search_rules",
        "description": (
            "Search the verified knowledge cards (rules, official routes, procedures) and return matching facts "
            "with their source and verification status. Use before stating any rule you are unsure of."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "check_message_red_flags",
        "description": (
            "Check a pasted SMS/WhatsApp 'challan' message for scam red flags. Returns the red flags found. "
            "It can never confirm a message or link is genuine."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"message_text": {"type": "string"}},
            "required": ["message_text"],
        },
    },
    {
        "name": "request_human",
        "description": (
            "Hand the conversation to a person (SIMULATED in the prototype). Use when the user asks for a person, "
            "is distressed, keeps going round in circles, or the case is complex. Include a short summary so the "
            "person would not need to ask the user to repeat themselves."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string", "enum": ["user_asked", "distress", "complex_case", "stuck", "abuse"]},
                "summary": {"type": "string", "description": "2-3 sentences: who, which challan, what's wrong, what's been tried"},
            },
            "required": ["reason", "summary"],
        },
    },
    {
        "name": "set_alerts",
        "description": "Subscribe or unsubscribe the user from rule-change alerts, optionally by topic.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["subscribe", "unsubscribe", "status"]},
                "topics": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["all", "speed", "helmet_seatbelt", "parking", "documents", "challan_process"]},
                },
            },
            "required": ["action"],
        },
    },
]

# ---------- routing table (knowledge/disputes.md "routing") ----------

ROUTING: dict[str, tuple[str, list[str]]] = {
    "wrong_vehicle": ("Traffic Police (camera evidence), with the RTO for ownership records",
                      ["Challan ID", "Photo of your own vehicle with its number plate", "Your RC (registration certificate)"]),
    "previous_owner": ("RTO (Regional Transport Office), which holds ownership records",
                       ["Challan ID", "Sale agreement or delivery note with date", "Transfer papers (TODO: verify form numbers with RTO)", "Buyer's details if you have them"]),
    "wrong_offence": ("Traffic Police",
                      ["Challan ID", "Any photo or dashcam clip from that moment", "A short note of what actually happened"]),
    "duplicate": ("Traffic Police", ["Both challan IDs", "Screenshot showing same time and place"]),
    "signage": ("The road authority for that road (municipal corporation, PWD or NHAI), with a copy to Traffic Police",
                ["Challan ID", "Photos of the sign or missing sign, ideally from the same direction", "Exact spot (landmark or map pin)"]),
    "signal_officer": ("Traffic Police", ["Challan ID", "Dashcam clip if any", "Time and what the officer did"]),
    "overcharged": ("Traffic Police", ["Challan ID", "Screenshot of the amount shown", "Any earlier challans for the same offence (or proof there were none)"]),
    "cloned_plate": ("Traffic Police, plus a police complaint about the fake plate",
                     ["All challan IDs", "Photo of your vehicle and plate", "Proof of where your vehicle was (toll receipts, GPS, parking slip)"]),
    "paid_pending": ("The portal grievance / RTO, who raise it with NIC (National Informatics Centre), which holds payment records",
                     ["Challan ID", "Payment receipt or bank statement line", "Transaction / reference ID"]),
    "towing": ("Traffic Police", ["Challan ID", "Towing receipt", "Photos of the signage at the spot"]),
    "camera_accuracy": ("Traffic Police", ["Challan ID", "Ask for the device's approval/calibration certificate (Rule 167A)", "Any GPS or speed log you have"]),
    "officer_conduct": ("Traffic Police grievance cell; general complaints can also go to CPGRAMS (pgportal.gov.in)",
                        ["Date, time and place", "Officer's name or badge number if you saw it", "What happened, in a few lines"]),
    "other": ("Traffic Police grievance cell", ["Challan ID", "Any evidence you have"]),
}

# ---------- implementations ----------


def lookup_challan(vehicle_no: str = "", challan_id: str = "", **_: Any) -> dict:
    query = (challan_id or vehicle_no or "").strip()
    if not query:
        return {"found": False, "note": "Ask the user for their vehicle number or challan ID."}
    if challan_id:
        c = data.by_id(challan_id)
        if c:
            return {"found": True, "demo_data": True, "challans": [data.for_user(c)]}
    if not data.looks_like_demo(query):
        return {
            "found": False,
            "real_lookup_not_possible": True,
            "note": ("This prototype only has made-up demo data and cannot look up real vehicles. "
                     "For a real challan, the user should check echallan.parivahan.gov.in by vehicle number. "
                     "To try the demo, they can send a demo number like MH-00-DEMO-0001."),
        }
    found = data.by_vehicle(query)
    if not found and data.by_id(query):
        found = [data.by_id(query)]
    if not found:
        if data.known_vehicle(query):
            return {"found": True, "demo_data": True, "challans": [], "note": "No challans on this demo vehicle."}
        return {"found": False, "note": "No demo challans for that number. Demo numbers run MH-00-DEMO-0001 to MH-00-DEMO-0015."}
    return {"found": True, "demo_data": True, "count": len(found), "challans": [data.for_user(c) for c in found]}


def get_payment_steps(challan_id: str, **_: Any) -> dict:
    c = data.by_id(challan_id)
    if not c:
        return {"error": "Unknown challan ID. Look it up first with lookup_challan."}
    info = data.for_user(c)
    base = {
        "challan_id": c["challan_id"],
        "amount_rupees": c["amount"],
        "amount_note": "illustrative demo amount",
        "pay_by": info["pay_by"],
        "days_left": info["days_left"],
        "never": "Never pay through a link in an SMS or to anyone informally. No OTP/PIN is ever needed in chat.",
    }
    status = c["status"]
    if status == "paid":
        return {**base, "situation": "already_paid", "paid_on": c.get("paid_on"), "receipt_ref": c.get("receipt_ref"),
                "steps": ["Nothing to pay. Keep the receipt and reference ID safe.",
                          "If it ever shows as unpaid, that receipt is your evidence."]}
    if status.startswith("pending"):
        return {**base, "situation": "paid_but_pending",
                "steps": ["Don't pay again yet.",
                          "Status can take some time to update after payment.",
                          "If it still shows unpaid, raise a grievance with your receipt / bank statement line and reference ID. "
                          "It goes to NIC (National Informatics Centre), which holds payment records.",
                          "I can create a demo ticket for this (problem type: paid_pending)."]}
    if c["dispute_status"] == "under_review":
        return {**base, "situation": "dispute_under_review", "ticket": c.get("dispute_ticket"),
                "steps": ["Your question about this challan is under review.",
                          "Check the ticket status on the portal before deciding to pay.",
                          "If you decide to pay anyway, follow the normal steps on the official portal."]}
    return {**base, "situation": "unpaid", "steps": [
        "Type echallan.parivahan.gov.in (or mahatrafficechallan.gov.in) yourself in the browser. Don't tap SMS links.",
        "Choose 'Check challan status' and enter the vehicle number or challan ID.",
        "Type the CAPTCHA. If it fails, refresh it and try again; that's common.",
        "Check the details match this challan, then pay by UPI, card or net banking on that page.",
        "Download or screenshot the receipt and note the transaction / reference ID.",
    ], "tip": "Steps and menu names are from secondary sources; the live site may differ slightly."}


def start_dispute(challan_id: str, problem_type: str, reason: str, *, user_key: str = "", **_: Any) -> dict:
    c = data.by_id(challan_id)
    if not c:
        return {"created": False, "error": "Unknown challan ID. Look it up first with lookup_challan."}
    if problem_type not in ROUTING:
        problem_type = "other"
    if c["status"] == "paid" and problem_type != "paid_pending":
        return {"created": False, "eligible": False,
                "why": "This challan is already paid. In this prototype, disputes are for unpaid challans. "
                       "The user can still raise a general grievance on the portal or CPGRAMS (pgportal.gov.in)."}
    if c["dispute_status"] == "under_review":
        return {"created": False, "eligible": False, "already_open": True, "ticket": c.get("dispute_ticket"),
                "owner": c.get("dispute_owner"), "filed_on": c.get("dispute_filed_on"),
                "why": "A question about this challan is already under review. No need to file again."}
    if c["dispute_status"] == "rejected":
        return {"created": False, "eligible": False, "previously_rejected": True, "ticket": c.get("dispute_ticket"),
                "rejection_reason": c.get("rejection_reason"),
                "next_routes": ["Ask for the reason in writing and request a review with the same office",
                                "Virtual Court (vcourts.gov.in), where the challan is listed there",
                                "Lok Adalat on its set dates (check the next date for your district)"],
                "deadline": f"Pay-by date on this challan: {data.pretty_date(c['pay_by'])}"}
    existing = memory.find_ticket(user_key, c["challan_id"]) if user_key else None
    if existing:
        return {"created": False, "already_open": True, "ticket": existing["ticket_id"], "owner": existing["owner"]}
    owner, evidence = ROUTING[problem_type]
    tid = memory.create_ticket(user_key or "anon", c["challan_id"], problem_type, reason[:500], owner)
    return {
        "created": True,
        "mock": True,
        "ticket": tid,
        "challan_id": c["challan_id"],
        "owner": owner,
        "evidence_to_keep_ready": evidence,
        "what_next": ("In the real service the owning office would review it and the user would get WhatsApp updates "
                      "with a reasoned decision and the next route if rejected. In this prototype, nothing was sent to any office."),
        "deadline_note": (f"The pay-by date on the challan is {data.pretty_date(c['pay_by'])}. "
                          "Do not tell the user that disputing pauses this date; that's only a proposal."),
        "label_required": config.PROTOTYPE_LABEL,
    }


def search_rules(query: str, **_: Any) -> dict:
    hits = knowledge.search(query)
    if not hits:
        return {"results": [], "note": "Nothing verified on this. Say you don't know and point to the official portal."}
    return {"results": hits, "note": "Only state what's in 'fact'. If status says TODO: verify, say it's unconfirmed."}


SCAM_WORDS = re.compile(r"\b(urgent|immediately|within 24 ?h(ours)?|today only|last chance|suspend|cancel(led)?|"
                        r"arrest|legal action|block(ed)?|penalty doubled)\b", re.I)
ASK_SECRET = re.compile(r"\b(otp|pin|cvv|password|aadhaar|card number|bank details|upi pin)\b", re.I)
APK = re.compile(r"\.apk\b|download (the )?app|install (this|the) app", re.I)
CHALLAN_ID_HINT = re.compile(r"\b[A-Z]{2}\d{10,}\b|\bchallan (no|number|id)[\s.:]*\w+", re.I)
VEHICLE_HINT = re.compile(r"\b[A-Z]{2}[\s-]?\d{1,2}[\s-]?[A-Z]{0,3}[\s-]?\d{3,4}\b", re.I)
SENDER_PHONE = re.compile(r"\+?\d{10,13}")


def check_message_red_flags(message_text: str, **_: Any) -> dict:
    flags: list[str] = []
    links = [m.group(0) for m in safety.URL.finditer(message_text)]
    hosts = sorted({safety._host(u) for u in links})
    for h in hosts:
        if not h.endswith(".gov.in"):
            if "parivahan" in h or "challan" in h or "traffic" in h:
                flags.append(f"Look-alike web address ({h}) that uses an official-sounding name but is not a .gov.in site")
            else:
                flags.append(f"Link to a non-government site ({h})")
    if links and not flags:
        flags.append("Contains a link. Even a .gov.in-looking link should not be tapped; type the portal address yourself")
    if any(re.search(r"(bit\.ly|tinyurl|t\.co|cutt\.ly|rb\.gy|is\.gd)", h) for h in hosts):
        flags.append("Uses a link shortener, which hides the real address")
    if SCAM_WORDS.search(message_text):
        flags.append("Pressure or threats (urgent deadline, licence cancelled, legal action)")
    if ASK_SECRET.search(message_text):
        flags.append("Asks for an OTP, PIN, card or Aadhaar details. A real challan never needs these")
    if APK.search(message_text):
        flags.append("Asks you to download or install an app/file (.apk). Only install apps from the official store")
    if not VEHICLE_HINT.search(message_text):
        flags.append("No vehicle number in the message")
    if not CHALLAN_ID_HINT.search(message_text):
        flags.append("No challan number in the message")
    if re.search(r"rs\.?\s?\d+|₹\s?\d+", message_text, re.I) and links:
        flags.append("Asks for money through a link")
    return {
        "red_flags": flags,
        "assessment": "suspicious" if len(flags) >= 2 else ("some caution" if flags else "no obvious red flags"),
        "important": ("This check can never confirm a message is genuine. Always tell the user: don't tap the link; "
                      "look the challan up yourself by vehicle number on echallan.parivahan.gov.in or the state portal."),
    }


def request_human(reason: str, summary: str, *, user_key: str = "", **_: Any) -> dict:
    hid = memory.create_handoff(user_key or "anon", reason, summary[:800])
    return {
        "simulated": True,
        "handoff_ref": hid,
        "tell_user": ("In the real service, a person from the traffic helpdesk would take over here with this summary, "
                      "so the user wouldn't need to repeat themselves. In this prototype no one is connected. "
                      "Meanwhile they can use the grievance option on echallan.parivahan.gov.in or visit the nearest "
                      "traffic police office or RTO."),
        "phone_numbers": "Do not give any helpline number; none is verified yet.",
        "label_required": config.PROTOTYPE_LABEL,
    }


def set_alerts(action: str, topics: list[str] | None = None, *, user_key: str = "", **_: Any) -> dict:
    user = memory.get_user(user_key) if user_key else {}
    if action == "status":
        return {"subscribed": bool(user.get("subscribed")), "topics": user.get("topics") or []}
    if action == "unsubscribe":
        memory.update_user(user_key, subscribed=0)
        return {"subscribed": False, "note": "They can send ALERTS any time to turn it back on."}
    topics = topics or ["all"]
    memory.update_user(user_key, subscribed=1, topics=topics)
    return {"subscribed": True, "topics": topics,
            "what_they_get": "Short alerts when a traffic rule changes: what changed, who it affects, from when, what to do, source. Send STOP to stop."}


REGISTRY: dict[str, Callable[..., dict]] = {
    "lookup_challan": lookup_challan,
    "get_payment_steps": get_payment_steps,
    "start_dispute": start_dispute,
    "search_rules": search_rules,
    "check_message_red_flags": check_message_red_flags,
    "request_human": request_human,
    "set_alerts": set_alerts,
}

NEEDS_USER = {"start_dispute", "request_human", "set_alerts"}
LABEL_TOOLS = {"start_dispute", "request_human"}


def run(name: str, args: dict, user_key: str) -> dict:
    fn = REGISTRY.get(name)
    if not fn:
        return {"error": f"Unknown tool {name}"}
    try:
        if name in NEEDS_USER:
            return fn(**args, user_key=user_key)
        return fn(**args)
    except TypeError as e:  # bad arguments from the model
        return {"error": f"Bad arguments: {e}"}
