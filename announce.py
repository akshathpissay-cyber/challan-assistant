"""Rule-change alert sender (idea #40), with a human approval step.

    python announce.py --file announcements/sample_rule167_2026.txt --source https://example.gov.in/notice
    python announce.py --file notice.txt --source <url> --to whatsapp:+91XXXXXXXXXX   # send to one test number
    python announce.py --file notice.txt --source <url> --dry-run                      # draft only

Flow: paste notification -> Claude drafts EN/HI/MR alerts -> a person reads and approves (y/n)
      -> sent to subscribers in their last-used language via the Twilio API -> added to their chat
      history so follow-up questions ("what does this mean for me?") have context.

Detecting rule changes automatically is future work. Delivery and the approval step are prototyped.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date

from bot import config, memory, privacy

ALERT_PROMPT = (config.ROOT / "prompts" / "alert.md").read_text(encoding="utf-8")


def draft(notice: str, source: str) -> dict:
    import anthropic

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    resp = client.messages.create(
        model=config.MODEL,
        max_tokens=1500,
        system=ALERT_PROMPT,
        messages=[{"role": "user", "content": f"Source: {source}\n\nNotification:\n{notice}"}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise SystemExit("Could not parse the draft. Raw output:\n" + text)
    return json.loads(match.group(0))


def check(alerts: dict) -> list[str]:
    """Deterministic gate before a human even sees it (evaluation skill: deterministic checks first)."""
    problems = []
    for lang in ("en", "hi", "mr"):
        a = alerts.get(lang, "")
        if not a:
            problems.append(f"{lang}: missing")
            continue
        if len(a) > 600:
            problems.append(f"{lang}: {len(a)} characters (limit 600)")
        if re.search(r"https?://", a):
            problems.append(f"{lang}: contains a clickable link")
        if "STOP" not in a:
            problems.append(f"{lang}: no STOP instruction")
    return problems


def save_card(alerts: dict, source: str, approver: str) -> None:
    path = config.KNOWLEDGE_DIR / "rule_changes.md"
    slug = f"alert_{date.today().strftime('%Y%m%d')}_{abs(hash(alerts['en'])) % 10000}"
    card = (f"\n## {slug}: Approved alert ({date.today().isoformat()})\n{alerts['en']}\n"
            f"- Source: {source}\n- Checked: {date.today().isoformat()}\n"
            f"- Status: approved alert (approved by {approver}). TODO: verify against the gazette if the source is not primary\n")
    with path.open("a", encoding="utf-8") as f:
        f.write(card)
    print(f"Saved to knowledge/rule_changes.md as [{slug}]. Restart the server so the bot can answer follow-ups.")


def send(alerts: dict, topic: str, only_to: str | None) -> int:
    from twilio.rest import Client

    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    if only_to:
        key = privacy.sender_key(only_to)
        memory.ensure_user(key, only_to)
        lang = memory.get_user(key).get("lang", "en")
        targets = [{"key": key, "address": only_to, "lang": lang}]
    else:
        targets = memory.subscribers(topic)
    sent = 0
    for t in targets:
        lang = t["lang"] if t["lang"] in ("en", "hi", "mr") else ("hi" if t["lang"] == "hinglish" else
                                                                ("mr" if t["lang"] == "roman-mr" else "en"))
        body = alerts[lang]
        try:
            client.messages.create(from_=config.TWILIO_WHATSAPP_FROM, to=t["address"], body=body)
            memory.add_message(t["key"], "user", "(no message: the assistant sent an alert)")
            memory.add_message(t["key"], "assistant", body)
            sent += 1
            print(f"  sent to {privacy.mask_phone(t['address'])} ({lang})")
        except Exception as e:
            print(f"  FAILED {privacy.mask_phone(t['address'])}: {type(e).__name__}")
    memory.log_alert(alerts["en"], sent)
    return sent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", help="Text file with the notification (default: read stdin)")
    ap.add_argument("--source", required=True, help="Source URL of the notification")
    ap.add_argument("--to", help="Send only to this whatsapp:+... address (for rehearsals)")
    ap.add_argument("--dry-run", action="store_true", help="Draft and check only, don't send")
    ap.add_argument("--no-save", action="store_true", help="Don't add the approved alert to knowledge/")
    args = ap.parse_args()

    notice = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    alerts = draft(notice, args.source)
    print("\n" + "=" * 60)
    for lang in ("en", "hi", "mr"):
        print(f"\n[{lang}] ({len(alerts.get(lang, ''))} chars)\n{alerts.get(lang, '')}")
    print("\n" + "=" * 60)
    problems = check(alerts)
    if problems:
        print("Automatic checks failed:\n  - " + "\n  - ".join(problems))
        print("Fix the notice or rerun. Nothing was sent.")
        return
    topic = alerts.get("topic", "all")
    n = len(memory.subscribers(topic)) if not args.to else 1
    print(f"Topic: {topic}. Would send to {n} recipient(s).")
    if args.dry_run:
        print("Dry run: nothing sent.")
        return
    approver = input("Your name (approver): ").strip() or "unknown"
    if input("Read all three versions. Send? (y/n): ").strip().lower() != "y":
        print("Not sent.")
        return
    sent = send(alerts, topic, args.to)
    print(f"Sent {sent} alert(s).")
    if not args.no_save:
        save_card(alerts, args.source, approver)


if __name__ == "__main__":
    main()
