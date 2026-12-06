"""One incoming WhatsApp message in, one reply out.

Pipeline (each step is logged with masking):
  1. redact secrets  2. deterministic commands (ALERTS / STOP / RESET)  3. language, emergency and
  frustration signals  4. Claude with tools (time-boxed)  5. post-filters  6. save to memory
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Protocol

from . import config, data, knowledge, memory, privacy, safety, tools

log = logging.getLogger("challan.brain")


class ClaudeLike(Protocol):
    def create(self, **kwargs: Any) -> Any: ...


@dataclass
class Reply:
    text: str
    lang: str
    tools_used: list[str] = field(default_factory=list)
    fixes: list[str] = field(default_factory=list)
    signals: dict = field(default_factory=dict)
    latency_s: float = 0.0


# ---------- prompt assembly ----------

@lru_cache(maxsize=1)
def static_system() -> str:
    prompt = config.PROMPT_PATH.read_text(encoding="utf-8")
    return prompt + "\n\n" + knowledge.render_for_prompt()


def dynamic_system(*, lang: str, first: bool, frustration: str, signals: list[str], emergency: bool,
                   secrets: list[str], subscribed: bool) -> str:
    t = data.today()
    lines = [
        "<user_state>",
        f"today: {t.strftime('%-d %b %Y (%A)')}",
        f"language_of_latest_message: {safety.LANGUAGE_NAMES[lang]} (reply in this language)",
        f"first_message_in_conversation: {'yes, include the prototype label and say briefly what you can help with' if first else 'no'}",
        f"frustration: {frustration}" + (f" (signals: {', '.join(signals)})" if signals else ""),
        f"emergency_detected: {'YES: your first line must tell them to call 112' if emergency else 'no'}",
        f"alerts_subscribed: {'yes' if subscribed else 'no'}",
    ]
    if secrets:
        lines.append(f"user_shared_secret: {', '.join(secrets)} (removed before you saw it). "
                     "Tell them kindly never to share it with anyone, including you.")
    lines.append("</user_state>")
    return "\n".join(lines)


# ---------- Claude client ----------

class AnthropicClaude:
    def __init__(self) -> None:
        import anthropic  # imported lazily so offline tests don't need the SDK

        self._client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, max_retries=1)

    def create(self, *, timeout: float, **kwargs: Any) -> Any:
        return self._client.with_options(timeout=timeout).messages.create(**kwargs)


_default_client: ClaudeLike | None = None


def default_client() -> ClaudeLike:
    global _default_client
    if _default_client is None:
        _default_client = AnthropicClaude()
    return _default_client


def _block_to_dict(block: Any) -> dict:
    if isinstance(block, dict):
        return block
    if hasattr(block, "model_dump"):
        return block.model_dump(exclude_none=True)
    return dict(block.__dict__)


def _text_of(content: list) -> str:
    return "\n".join(b["text"] for b in map(_block_to_dict, content) if b.get("type") == "text").strip()


def call_claude(client: ClaudeLike, system: list[dict], messages: list[dict], user_key: str,
                budget_s: float) -> tuple[str, list[str], bool]:
    """Runs the tool loop. Returns (text, tools_used, timed_out)."""
    deadline = time.monotonic() + budget_s
    used: list[str] = []
    convo = list(messages)
    for _round in range(config.MAX_TOOL_ROUNDS + 1):
        remaining = deadline - time.monotonic()
        if remaining < 1.5:
            return "", used, True
        try:
            resp = client.create(
                model=config.MODEL,
                max_tokens=config.MAX_TOKENS,
                system=system,
                tools=tools.TOOL_SCHEMAS,
                messages=convo,
                timeout=remaining,
            )
        except Exception as e:  # network, timeout, rate limit
            log.warning("claude call failed: %s", type(e).__name__)
            return "", used, type(e).__name__.lower().find("timeout") >= 0
        content = [_block_to_dict(b) for b in resp.content]
        if resp.stop_reason != "tool_use":
            return _text_of(content), used, False
        convo.append({"role": "assistant", "content": content})
        results = []
        for b in content:
            if b.get("type") != "tool_use":
                continue
            used.append(b["name"])
            out = tools.run(b["name"], b.get("input") or {}, user_key)
            log.info("tool %s -> %s", b["name"], privacy.for_log(json.dumps(out, ensure_ascii=False))[:300])
            results.append({"type": "tool_result", "tool_use_id": b["id"],
                            "content": json.dumps(out, ensure_ascii=False)})
        convo.append({"role": "user", "content": results})
    # Ran out of tool rounds: ask for a final answer with tools switched off.
    remaining = deadline - time.monotonic()
    if remaining < 1.5:
        return "", used, True
    try:
        resp = client.create(model=config.MODEL, max_tokens=config.MAX_TOKENS, system=system,
                             tools=tools.TOOL_SCHEMAS, tool_choice={"type": "none"}, messages=convo,
                             timeout=remaining)
        return _text_of([_block_to_dict(b) for b in resp.content]), used, False
    except Exception as e:
        log.warning("final claude call failed: %s", type(e).__name__)
        return "", used, False


FALLBACK = {
    "en": "Sorry, I'm having trouble answering right now. Please send your message again in a minute. "
          "If it's urgent, you can check your challan yourself on echallan.parivahan.gov.in.",
    "hinglish": "Maaf kijiye, abhi jawab dene mein dikkat ho rahi hai. Ek minute baad phir se message bhejiye. "
                "Zaroori ho toh echallan.parivahan.gov.in par khud challan dekh sakte hain.",
    "hi": "माफ़ कीजिए, अभी जवाब देने में दिक्कत हो रही है। एक मिनट बाद फिर से संदेश भेजें। "
          "ज़रूरी हो तो echallan.parivahan.gov.in पर खुद challan देख सकते हैं।",
    "mr": "माफ करा, आत्ता उत्तर देताना अडचण येत आहे. एका मिनिटाने पुन्हा संदेश पाठवा. "
          "तातडीचे असल्यास echallan.parivahan.gov.in वर स्वतः challan तपासा.",
    "roman-mr": "Maaf kara, aata uttar deta yet nahi. Ek minitane parat message pathva. "
                "Taatdiche asel tar echallan.parivahan.gov.in var challan tapasa.",
}

COMMAND_REPLIES = {
    "subscribe": {
        "en": "✅ You're subscribed to rule-change alerts. I'll send a short note when a traffic rule changes: what changed, who it affects, from when, and what to do. Send STOP any time to stop.",
        "hinglish": "✅ Aapne rule-change alerts subscribe kar liye. Jab koi traffic rule badlega, main chhota sa message bhejunga: kya badla, kis par lagu, kab se, aur kya karna hai. Band karne ke liye STOP bhejiye.",
        "hi": "✅ आपने नियम-बदलाव अलर्ट चालू कर लिए। कोई ट्रैफिक नियम बदलेगा तो मैं छोटा संदेश भेजूंगा: क्या बदला, किस पर लागू, कब से, और क्या करना है। बंद करने के लिए STOP भेजें।",
        "mr": "✅ नियम-बदल अलर्ट सुरू झाले. एखादा वाहतूक नियम बदलला की छोटा संदेश पाठवेन: काय बदलले, कोणाला लागू, कधीपासून आणि काय करायचे. बंद करण्यासाठी STOP पाठवा.",
    },
    "stop": {
        "en": "Done, alerts are off. You can still ask me about any challan. Send ALERTS to turn them back on.",
        "hinglish": "Theek hai, alerts band ho gaye. Challan ke baare mein kuch bhi pooch sakte hain. Wapas chalu karne ke liye ALERTS bhejiye.",
        "hi": "ठीक है, अलर्ट बंद हो गए। Challan के बारे में आप अब भी कुछ भी पूछ सकते हैं। फिर से चालू करने के लिए ALERTS भेजें।",
        "mr": "झाले, अलर्ट बंद केले. Challan बद्दल काहीही विचारू शकता. पुन्हा सुरू करण्यासाठी ALERTS पाठवा.",
    },
    "reset": {
        "en": "Fresh start. Send your vehicle number (demo numbers look like MH-00-DEMO-0001) or tell me what you need.",
        "hinglish": "Nayi shuruaat. Apna gaadi number bhejiye (demo number jaise MH-00-DEMO-0001) ya bataiye kya chahiye.",
        "hi": "नई शुरुआत। अपना गाड़ी नंबर भेजें (डेमो नंबर जैसे MH-00-DEMO-0001) या बताएं क्या चाहिए।",
        "mr": "नवी सुरुवात. तुमचा गाडी नंबर पाठवा (डेमो नंबर जसे MH-00-DEMO-0001) किंवा काय हवे ते सांगा.",
    },
}


def _pick(table: dict, lang: str) -> str:
    if lang == "roman-mr":
        return table.get("roman-mr") or table["en"]
    return table.get(lang) or table["en"]


# ---------- main entry ----------

def handle_message(from_addr: str, body: str, *, client: ClaudeLike | None = None,
                   budget_s: float | None = None) -> Reply:
    started = time.monotonic()
    key = privacy.sender_key(from_addr)
    first_contact = memory.ensure_user(key, from_addr)
    user = memory.get_user(key)

    text, secrets = privacy.redact_secrets((body or "").strip()[:2000])
    lang = safety.detect_language(text) if text else "en"
    log.info("in  %s lang=%s: %s", privacy.mask_phone(from_addr), lang, privacy.for_log(text)[:200])

    cmd = safety.command(text)
    if cmd:
        # "STOP" / "ALERTS" are typed in English by everyone, so answer in the language they last used.
        if not safety.DEVANAGARI.search(text) and user.get("lang"):
            lang = user["lang"]
        if cmd == "subscribe":
            memory.update_user(key, subscribed=1, topics=user.get("topics") or ["all"])
        elif cmd == "stop":
            memory.update_user(key, subscribed=0)
        elif cmd == "reset":
            memory.reset(key)
        reply_text = _pick(COMMAND_REPLIES[cmd], lang)
        need_label = memory.assistant_turns(key) == 0
        reply_text, fixes = safety.finalise(reply_text, lang=lang, emergency=False, need_label=need_label)
        if cmd != "reset":
            memory.add_message(key, "user", text)
            memory.add_message(key, "assistant", reply_text)
        return Reply(reply_text, lang, fixes=fixes, signals={"command": cmd},
                     latency_s=round(time.monotonic() - started, 2))

    if not text:
        text = "(the user sent an empty message or only media)"

    emergency = safety.is_emergency(text)
    delta, f_signals = safety.frustration_delta(text, user.get("last_user_text", ""))
    frustration = safety.update_frustration(user.get("frustration", 0.0), delta)
    level = safety.frustration_level(frustration)
    memory.update_user(key, frustration=frustration, last_user_text=text[:500], lang=lang)

    first_turn = memory.assistant_turns(key) == 0
    system = [
        {"type": "text", "text": static_system(), "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": dynamic_system(lang=lang, first=first_turn, frustration=level, signals=f_signals,
                                                emergency=emergency, secrets=secrets,
                                                subscribed=bool(user.get("subscribed")))},
    ]
    messages = memory.history(key) + [{"role": "user", "content": text}]
    if len(messages) >= 2 and messages[-2]["role"] == "user":  # previous reply missing; merge
        messages[-2:] = [{"role": "user", "content": messages[-2]["content"] + "\n" + text}]

    budget = budget_s if budget_s is not None else (
        config.TWIML_BUDGET_SECONDS if config.REPLY_MODE == "twiml" else 60.0)
    try:
        cl = client or default_client()
        reply_text, used, timed_out = call_claude(cl, system, messages, key, budget)
    except Exception as e:  # missing SDK or API key
        log.error("claude unavailable: %s", e)
        reply_text, used, timed_out = "", [], False

    fixes: list[str] = []
    if not reply_text:
        reply_text = _pick(FALLBACK, lang)
        fixes.append("timeout fallback" if timed_out else "error fallback")

    need_label = first_turn or bool(set(used) & tools.LABEL_TOOLS)
    reply_text, post = safety.finalise(reply_text, lang=lang, emergency=emergency, need_label=need_label)
    fixes += post

    memory.add_message(key, "user", text)
    memory.add_message(key, "assistant", reply_text)
    elapsed = round(time.monotonic() - started, 2)
    log.info("out %s %.1fs tools=%s fixes=%s: %s", privacy.mask_phone(from_addr), elapsed, used, fixes,
             privacy.for_log(reply_text)[:200])
    return Reply(reply_text, lang, tools_used=used, fixes=fixes,
                 signals={"emergency": emergency, "frustration": level, "frustration_signals": f_signals,
                          "secrets_removed": secrets, "first_contact": first_contact},
                 latency_s=elapsed)
