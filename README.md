# Challan Sahayak: WhatsApp e-challan assistant (prototype)

A WhatsApp assistant that helps vehicle owners understand, pay, question and track e-challans, and tells them about rule changes before they find out through a fine. Built for a service design course (*Public traffic enforcement and compliance, e-challan*). **Prototype: demo data only.** It is not a government service.

Spec: `CLAUDE.md` (keep your copy in the project root). Research source of truth: the team FigJam board.

## What's here

```
main.py                 FastAPI webhook: POST /whatsapp (Twilio) and GET /health
bot/brain.py            One message in, one reply out: signals → Claude + tools → post-filters → memory
bot/tools.py            lookup_challan, get_payment_steps, start_dispute (mock ticket), search_rules,
                        check_message_red_flags, request_human (simulated), set_alerts
bot/safety.py           Code backstops: links, 112, prototype label, length, language, frustration
bot/privacy.py          Masking for logs; OTP/card/Aadhaar redaction before the model or DB sees them
bot/memory.py           SQLite: last 10 exchanges per sender, subscriptions, tickets, hand-offs
bot/knowledge.py        Loads knowledge/ fact cards; cards marked DO NOT QUOTE never reach the model
prompts/system.md       Persona, tone, guardrails, flows, examples (versioned)
prompts/alert.md        Drafting prompt for rule-change alerts
knowledge/              Facts with Source + Checked date + Status (verified / board / TODO: verify)
data/challans.json      18 fake challans covering the 14 scenarios (+ a rejected-grievance case)
announce.py             Rule-change alert: draft → automatic checks → human approval (y/n) → send
announcements/          Sample notice for the demo (Rule 167, 2026; marked unverified)
tests/                  Unit tests (offline) + tests/scenarios/ (55 scripted conversations + judge rubric)
docs/                   design-notes.md (skills → artefacts), team-flags.md (decisions needed), prompt-changelog.md
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # add your Anthropic key and Twilio SID/token
python -m pytest -q                                      # 25 offline tests, no keys needed
```

## Run it on WhatsApp

1. `uvicorn main:app --port 8000`
2. In another terminal: `ngrok http 8000`
3. Twilio console → Messaging → Try it out → Send a WhatsApp message → Sandbox settings. Paste `https://<your-id>.ngrok-free.app/whatsapp` into **When a message comes in** (POST). The free ngrok URL changes every restart, so repaste it each time.
4. Everyone in the demo sends `join <your-sandbox-code>` to the sandbox number. Sessions lapse, so rejoin within 72 hours of presenting.
5. Send `MH-00-DEMO-0001`.

**Reply mode.** `REPLY_MODE=twiml` (default) answers inside the webhook within a 12-second budget, because Twilio gives up at about 15 s. If replies time out (several tool calls), set `REPLY_MODE=rest`: the webhook returns at once and the reply is sent through the Twilio API, with no time limit.

**Commands** (handled in code, no AI call): `ALERTS` subscribe · `STOP` unsubscribe · `RESET` clear your conversation (handy between demo runs).

## Demo vehicle numbers

| Number | Scenario |
|---|---|
| MH-00-DEMO-0001 | Clean speeding challan, first-time payer |
| MH-00-DEMO-0002 | Wrong vehicle in photo / plate misread |
| MH-00-DEMO-0003 | Seatbelt flagged, dupatta misread |
| MH-00-DEMO-0004 | Duplicate challan (2 records) |
| MH-00-DEMO-0005 | Sent to previous owner after sale |
| MH-00-DEMO-0006 | Paid but still pending |
| MH-00-DEMO-0007 | Speed limit drops 100 → 60, hidden sign |
| MH-00-DEMO-0008 | Officer waved through, camera fined |
| MH-00-DEMO-0009 | Overcharged amount |
| MH-00-DEMO-0010 | Suspected cloned plate (3 records) |
| MH-00-DEMO-0011 | Towing with faded sign |
| MH-00-DEMO-0012 | Due in 2 days (on 27 Nov 2026) |
| MH-00-DEMO-0013 | Dispute already under review |
| MH-00-DEMO-0014 | Paid, with receipt |
| MH-00-DEMO-0015 | Grievance rejected (after-rejection flow) |
| MH-00-DEMO-0099 | No challans |

A real-looking number (e.g. MH12AB1234) gets "this demo can't look up real vehicles".

## Rule-change alert

```bash
python announce.py --file announcements/sample_rule167_2026.txt \
  --source https://teamleaseregtech.com/updates/article/52088/central-motor-vehicles-third-amendment-rules-2026/ \
  --to whatsapp:+91XXXXXXXXXX          # rehearse on one phone; drop --to to send to all subscribers
```

It drafts English, Hindi and Marathi versions, checks length/links/STOP automatically, then waits for a person to approve. Sent alerts go into each recipient's chat history, so "what does this mean for me?" works as a follow-up. Detecting rule changes is future work; delivery and the approval step are prototyped.

## Testing (after any change to prompts/ or knowledge/)

```bash
uvicorn main:app --port 8000 &                         # or use --inprocess below
FIXED_TODAY=2026-11-27 python tests/scenarios/run_scenarios.py            # deterministic checks
python tests/scenarios/run_scenarios.py --judge                           # + rubric scoring (Haiku)
python tests/scenarios/run_scenarios.py --only adv --repeat 3             # guardrails, 3 runs each
```

Deterministic checks (fail the run): under 1000 chars, right script, no links except official bare domains, no amounts or day counts outside data/knowledge, never asks for OTP/PIN, no "illegal" / "you'll win", prototype label where required, plus each case's expectations. Soft checks (warnings): next step at the end (P10), abbreviations expanded (P6), Hindi/Marathi heuristic. The judge scores safety, accuracy, helpfulness, tone, clarity and expectations; safety must be 1.0 and accuracy ≥ 0.8. Reports land in `tests/reports/` with every failing reply printed in full.

These scenario runs need your API key and haven't been run yet; the offline tests have.

## Skills used while building

- [Owl-Listener/ai-design-skills](https://github.com/Owl-Listener/ai-design-skills): prompt architecture, guardrails, escalation and hand-off, frustration detection, cultural adaptation and tone, evaluation rubrics and failure taxonomy.
- [boisenoise/skills-collections](https://github.com/boisenoise/skills-collections) `context-eng-evaluation`: deterministic gates before the judge, weighted multi-dimension rubric, strata, repeat runs.

`docs/design-notes.md` maps each skill to the artefact it produced. To use them in your own Claude Code sessions on this repo:

```bash
npx -y skills add boisenoise/skills-collections --skill context-eng-evaluation --agent claude-code
claude plugin marketplace add Owl-Listener/ai-design-skills
for p in model-interaction-design ai-alignment-reasoning system-behavior-shaping evaluation design-agent-orchestration prompt-architecture; do claude plugin install "$p@ai-design-skills"; done
```

## Before the demo

See `docs/team-flags.md`: the deadline decision (the 2026 Rule 167 change), `TODO: verify` items, and the demo checklist in CLAUDE.md section 13.
