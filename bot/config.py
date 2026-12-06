"""Settings, read once from the environment (.env via python-dotenv)."""
from __future__ import annotations

import os
from pathlib import Path
from zoneinfo import ZoneInfo

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # dotenv is optional for offline tests
    pass

ROOT = Path(__file__).resolve().parent.parent
TZ = ZoneInfo("Asia/Kolkata")


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
MAX_TOKENS = int(os.getenv("CLAUDE_MAX_TOKENS", "400"))

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
# The sandbox number, e.g. whatsapp:+14155238886
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
VALIDATE_TWILIO_SIGNATURE = _bool("VALIDATE_TWILIO_SIGNATURE", False)
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "")  # your ngrok URL, needed for signature checks

# "twiml": answer inside the webhook (simple; must finish in ~15 s).
# "rest":  answer the webhook at once, then send the reply via the Twilio REST API (no time limit).
REPLY_MODE = os.getenv("REPLY_MODE", "twiml").strip().lower()
# Total time budget for Claude in twiml mode, leaving margin under Twilio's ~15 s.
TWIML_BUDGET_SECONDS = float(os.getenv("TWIML_BUDGET_SECONDS", "12"))

DB_PATH = Path(os.getenv("DB_PATH", str(ROOT / "challan_bot.sqlite3")))
HISTORY_TURNS = int(os.getenv("HISTORY_TURNS", "10"))  # user+assistant exchanges kept per sender
MAX_TOOL_ROUNDS = int(os.getenv("MAX_TOOL_ROUNDS", "4"))

# Hard ceiling (Twilio limit is 1600). The style target (~800-900) lives in the prompt.
HARD_MAX_CHARS = 1500

PROMPT_PATH = ROOT / "prompts" / "system.md"
KNOWLEDGE_DIR = ROOT / "knowledge"
DATA_PATH = ROOT / "data" / "challans.json"

PROTOTYPE_LABEL = "Prototype: demo data only."

# Official sites the bot may name as plain text. Anything else is stripped from replies.
OFFICIAL_DOMAINS = (
    "echallan.parivahan.gov.in",
    "parivahan.gov.in",
    "mahatrafficechallan.gov.in",
    "pgportal.gov.in",
    "vcourts.gov.in",
)

# Lets tests pin "today" so days_left is stable. Format YYYY-MM-DD.
FIXED_TODAY = os.getenv("FIXED_TODAY", "")
