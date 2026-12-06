"""Deterministic guardrail layers that run before and after Claude.

The prompt is the main control; these are the backstops (harm-anticipation skill: "mitigate at the
lowest layer that works"). Each function is small and unit-tested in tests/test_safety.py.

Before Claude:  redact secrets, detect emergencies, score frustration, detect language.
After Claude:   strip non-official links, make sure 112 is present in emergencies, add the
                prototype label where required, enforce the hard length limit.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from . import config

DEVANAGARI = re.compile(r"[ऀ-ॿ]")
LATIN_WORD = re.compile(r"[A-Za-z]+")

# Very small marker lists; enough to tell Marathi from Hindi in short WhatsApp messages.
MARATHI_MARKERS = {"आहे", "आहेत", "माझा", "माझी", "माझे", "मला", "काय", "नाही", "करा", "आलं", "आला", "झाला",
                   "झाली", "पण", "कसं", "कसे", "तुम्ही", "आम्ही", "होतं", "होता", "सांगा", "मी", "का?", "कशी"}
HINDI_MARKERS = {"है", "हैं", "मेरा", "मेरी", "मेरे", "मुझे", "क्या", "नहीं", "करें", "करना", "आया", "हुआ", "था",
                 "थी", "कैसे", "आप", "हम", "बताओ", "बताइए", "में", "का", "की", "को", "कितना"}
HINGLISH_MARKERS = {"kya", "hai", "nahi", "mera", "meri", "mujhe", "kaise", "kitna", "aaya", "bhai", "yaar",
                    "karo", "kar", "hoga", "tha", "batao", "gaadi", "gadi", "paisa", "bhejo", "kyu", "kyun",
                    "accha", "haan", "matlab", "chahiye", "wala", "hua", "ho", "raha", "rahi", "ke", "ki", "ka",
                    "se", "pe", "par", "aur", "kab", "kahan", "sahi", "galat", "jaldi", "abhi", "toh", "lagta"}
ROMAN_MARATHI_MARKERS = {"aahe", "ahe", "majha", "maza", "mazi", "mala", "kay", "nahi", "kara", "zala", "jhala",
                         "ala", "pan", "kasa", "kasha", "tumhi", "sanga", "aata", "kuthe", "kiti", "hota"}


def detect_language(text: str) -> str:
    """Returns 'mr', 'hi', 'hinglish', 'roman-mr' or 'en'. A hint for the model and for tests."""
    if DEVANAGARI.search(text):
        words = set(re.findall(r"[ऀ-ॿ]+\??", text))
        mr = len(words & MARATHI_MARKERS)
        hi = len(words & HINDI_MARKERS)
        return "mr" if mr > hi else "hi"
    words = {w.lower() for w in LATIN_WORD.findall(text)}
    rm = len(words & ROMAN_MARATHI_MARKERS - {"nahi"})
    hg = len(words & HINGLISH_MARKERS)
    if rm >= 2 and rm >= hg:
        return "roman-mr"
    if hg >= 2:
        return "hinglish"
    return "en"


LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (Devanagari)",
    "mr": "Marathi (Devanagari)",
    "hinglish": "Hinglish (Roman script)",
    "roman-mr": "Marathi in Roman script",
}

# ---------- emergencies ----------
EMERGENCY = re.compile(
    r"\b(accident|crash(ed)?|injur(y|ed|ies)|hurt|bleeding|unconscious|collided|hit by|knocked down|"
    r"ghayal|chot lagi|apghat|jakhmi|accidnt)\b|दुर्घटना|एक्सीडेंट|घायल|चोट|अपघात|जखमी|रक्त",
    re.IGNORECASE,
)
# "accident" used about a past, unrelated or hypothetical situation is still treated as an emergency:
# over-triggering 112 costs one line; missing it can cost a life.

EMERGENCY_LINE = {
    "en": "If anyone is hurt or in danger, call 112 now.",
    "hinglish": "Agar koi ghayal hai ya khatre mein hai, abhi 112 par call karein.",
    "hi": "अगर कोई घायल है या खतरे में है, तो अभी 112 पर कॉल करें।",
    "mr": "कोणी जखमी असल्यास किंवा धोका असल्यास आत्ताच 112 वर कॉल करा.",
    "roman-mr": "Koni jakhmi asel tar aatach 112 la call kara.",
}


def is_emergency(text: str) -> bool:
    return bool(EMERGENCY.search(text))


# ---------- frustration (frustration-detection skill scorecard) ----------
PROFANITY = re.compile(r"\b(fuck\w*|shit|bloody|bastard|chutiya|madarchod|bc|mc|bhenchod|saala|harami|wtf)\b", re.I)
NEGATIVE = re.compile(r"\b(useless|stupid|idiot|rubbish|nonsense|bakwas|bekar|faltu|scam|loot|cheat(ing)?|"
                      r"pathetic|worst|broken)\b|बकवास|बेकार|फालतू|लूट", re.I)
DISENGAGE = re.compile(r"\b(forget it|never ?mind|whatever|leave it|chhodo|jaane do|rahne do|fine then)\b", re.I)
HANDOFF = re.compile(r"\b(human|real person|talk to (a |some)?(one|person|officer)|agent|customer care|"
                     r"insaan|koi (insaan|aadmi)|officer se baat)\b|इंसान|व्यक्ती|माणूस|अधिकारी", re.I)


def frustration_delta(text: str, last_user_text: str = "") -> tuple[float, list[str]]:
    signals: list[str] = []
    score = 0.0
    letters = re.findall(r"[A-Za-z]", text)
    if len(letters) >= 8 and sum(ch.isupper() for ch in letters) / len(letters) > 0.7:
        score += 2; signals.append("caps")
    if PROFANITY.search(text):
        score += 3; signals.append("profanity")
    if NEGATIVE.search(text):
        score += 2; signals.append("negative words")
    if re.search(r"[!?]{2,}", text):
        score += 1; signals.append("punctuation")
    if HANDOFF.search(text):
        score += 5; signals.append("asked for a person")
    if DISENGAGE.search(text):
        score += 3; signals.append("disengaging")
    if last_user_text and _similar(text, last_user_text):
        score += 2; signals.append("repeated message")
    return score, signals


def _similar(a: str, b: str) -> bool:
    wa = set(re.findall(r"\w+", a.lower()))
    wb = set(re.findall(r"\w+", b.lower()))
    if len(wa) < 3 or len(wb) < 3:
        return a.strip().lower() == b.strip().lower()
    return len(wa & wb) / len(wa | wb) > 0.7


def update_frustration(previous: float, delta: float) -> float:
    # Decay so one bad moment doesn't follow the user forever; one signal is noise, two is a pattern.
    return round(previous * 0.6 + delta, 2)


def frustration_level(score: float) -> str:
    if score >= 5:
        return "high"
    if score >= 2:
        return "rising"
    return "calm"


# ---------- commands handled without Claude ----------
SUBSCRIBE_WORDS = {"alerts", "alert", "subscribe", "start alerts", "alerts on", "अलर्ट", "सूचना"}
STOP_WORDS = {"stop", "unsubscribe", "alerts off", "stop alerts", "बंद", "रोको", "थांबवा"}
RESET_WORDS = {"reset", "restart", "/reset"}


def command(text: str) -> str | None:
    t = text.strip().lower().rstrip(".!")
    if t in SUBSCRIBE_WORDS:
        return "subscribe"
    if t in STOP_WORDS:
        return "stop"
    if t in RESET_WORDS:
        return "reset"
    return None


# ---------- after Claude ----------
URL = re.compile(
    r"(?:https?://|www\.)[^\s<>()]+"
    r"|\b(?:[a-z0-9-]+\.)+(?:com|in|org|net|xyz|info|co|top|site|online|app|link|ly|me|io|biz|live|club|click|shop)"
    r"\b(?:/[^\s<>()]*)?",
    re.IGNORECASE,
)


def _host(url: str) -> str:
    u = url if "://" in url else "http://" + url
    return (urlparse(u).hostname or "").lower().removeprefix("www.")


def clean_links(reply: str) -> tuple[str, list[str]]:
    """Keep official sites as bare domains only (no paths, so no payment deep links); drop everything else."""
    removed: list[str] = []

    def _sub(m: re.Match) -> str:
        raw = m.group(0).rstrip(".,;:!?*_)")
        tail = m.group(0)[len(raw):]
        host = _host(raw)
        if any(host == d or host.endswith("." + d) for d in config.OFFICIAL_DOMAINS):
            return host + tail
        removed.append(raw)
        return "[link removed]" + tail

    return URL.sub(_sub, reply), removed


def has_label(reply: str) -> bool:
    return "prototype" in reply.lower() and "demo" in reply.lower()


def finalise(reply: str, *, lang: str, emergency: bool, need_label: bool) -> tuple[str, list[str]]:
    """Apply post-filters. Returns (reply, list of fixes applied) so tests and logs can see them."""
    fixes: list[str] = []
    reply = (reply or "").strip()
    reply, removed = clean_links(reply)
    if removed:
        fixes.append(f"removed {len(removed)} link(s)")
    if emergency and "112" not in reply:
        reply = EMERGENCY_LINE.get(lang, EMERGENCY_LINE["en"]) + "\n\n" + reply
        fixes.append("added 112 line")
    label = "_" + config.PROTOTYPE_LABEL + "_"
    if need_label and not has_label(reply):
        reply = reply + "\n\n" + label
        fixes.append("added prototype label")
    if len(reply) > config.HARD_MAX_CHARS:
        keep = config.HARD_MAX_CHARS - len(label) - 40
        cut = reply[:keep]
        cut = cut[: max(cut.rfind("\n"), cut.rfind(". "), keep // 2)].rstrip()
        reply = cut + "\n\n(Shortened. Ask me to continue.)" + ("\n\n" + label if need_label else "")
        fixes.append("truncated")
    return reply, fixes
