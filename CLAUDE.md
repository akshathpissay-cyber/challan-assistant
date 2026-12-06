# Challan Assistant: WhatsApp chatbot prototype

A friendly WhatsApp assistant that helps vehicle owners understand, pay, question and track e-challans, and tells them about traffic rule changes before they find out through a fine.

This is a **mock prototype for a service design course** (topic: *Public traffic enforcement and compliance, e-challan*). It is not a live government service. Everything it shows is demo data, and it says so.

Research source of truth: our FigJam board (https://www.figma.com/board/gr67N5x29RouvXEvtBtIKJ/Service-Design). This file is a distilled version of it. If something here conflicts with the board, the board wins, so flag it.

---

## 1. Where this fits in our project

- **Problem (our HMW):** The traffic enforcement service is built around issuing and collecting fines. The journey from violation to evidence, notification, dispute and resolution is fragmented, and citizens can't see it, question it or understand it.
- **This bot is idea #27 on our DVF board:** "Official WhatsApp assistant in Marathi, Hindi and English with human hand-off." Verdict: BUILD. Note from the board: *"Bhashini makes the languages feasible; needs content and bot governance."*
- **Related ideas the bot carries:** #25 multi-channel alerts (WhatsApp, not only SMS), #26 one clear message with no pay link, #31 pre-dispute 4-question guide, #40 rule-change calendar 30 days ahead, #46 "Question this challan" as visible as "Pay", #47 cost-of-waiting timeline, #48 returns-style dispute, #51 tracking with WhatsApp updates, #53 reasoned decision plus next route, #59 OTP mobile-number update prompt, and the "is this message fake or real?" idea.
- **HMWs it answers:** awareness of rules and trust in the process; making it as easy to question a challan as to pay one; clear, reliable, actionable notifications; knowing who owns a grievance.

## 2. Prototype scope

**In scope**
- Real WhatsApp conversations via the **Twilio WhatsApp sandbox**, replying with Claude.
- Mock challan lookup by vehicle number (fake data only).
- Guided flows: understand a challan, first-time payment, decide whether to dispute, raise a grievance, what happens after a rejection, rule-change alerts, fake-message check, human hand-off.
- Subscribe, unsubscribe and a demo script that pushes a rule-change alert.
- English, Hindi and Marathi (including Hinglish).

**Out of scope (do not build or imply)**
- Real challan lookup, Vahan/Sarathi/e-Challan scraping, or real payments. No payment links pre-filled with a challan or the user's details, ever. Links to fixed official .gov.in pages are allowed (see section 6).
- Filing real disputes. `start_dispute` creates a **mock ticket** only.
- Production WhatsApp Business approval, user accounts, an admin dashboard.

## 3. Who we're building for

Use the personas to judge every reply. Ask: would this make *them* feel informed and respected?

- **Ronit Kulkarni, 48, Pune, family driver.** Follows the rules, drives with family in mind, values the technology and thinks automation reduces corruption. Frustrated that rules are poorly communicated and that a decision can't be questioned. Wants: promptly told when a challan is issued (where and when), new rules explained before enforcement. *"That time it is unfair because you're trying to follow the rules and unnecessarily get caught."*
- **Nithin Desai, 28, avid rider.** Treats limits as suggestions, finds e-challans opaque and punitive, only engages when a fine lands. Wants: a warning before a penalty, to understand which violations count and how serious they are, to protect his licence. Don't lecture him. Be clear and non-judgmental.
- **Others from our interviews:** delivery riders, truck and tractor drivers, roadside vendors, and people with low digital literacy or limited English.

**What users told us (shapes tone and content)**
- "People learn the rule from the fine."
- "The first time paying is a little tricky, after that it's easy to navigate."
- "Everybody simply pays the fine. It's too much work to dispute."
- People aren't against enforcement. They're against *unclear and unexplained* enforcement.
- Most people pay not because they agree but because fighting costs more than the fine.

## 4. Principles the bot must honour

From our Lou Downe 15-principles check. Each is a behaviour, not a slogan.

| Principle | In the bot |
|---|---|
| P2 Explains its purpose | Say *why* something is a violation, in plain words, not only the section number. |
| P3 Sets expectations | Always say how long a step takes, what it costs, and what happens if you wait. Never leave "what next?" unanswered. |
| P6 No prior knowledge needed | Expand every abbreviation on first use (RTO, NIC, ANPR). No legal jargon without a plain explanation. |
| P7 Agnostic to org structure | Tell the user *who owns the problem* (RTO, Traffic Police, NIC, road authority) so they don't have to work it out. |
| P10 No dead ends | Every reply ends with a next step. After a rejection, show the next route and deadline. |
| P11 Usable by everyone | Marathi, Hindi, English. Short sentences. Offer a human or an assisted-help route for people who can't do this digitally. |
| P14 Explains decisions | Give the reason behind any outcome and how to contest it. |
| P15 Human help | Offer hand-off whenever the user is stuck, upset, or the case is complex. |

## 5. Conversation flows

Replies are short WhatsApp messages. Use numbered options ("Reply 1, 2 or 3"). The Twilio sandbox doesn't reliably support interactive buttons.

1. **Understand my challan.** User sends a vehicle number. Bot finds mock challans and shows an *evidence card*: challan ID, offence in plain words, place, time, who issued it (camera or officer), amount, pay-by date, status. Then asks what they want to do.
2. **Pay for the first time.** Step-by-step guidance to the official routes (see section 8). **Never send or generate a payment link** for a specific challan. The bot may link the official check-and-pay page itself (fixed list in `bot/config.py` OFFICIAL_LINKS). Explain how to recognise the official site and app. Cover the CAPTCHA retry problem, keeping the receipt, and what "paid but still pending" means.
3. **Should I dispute?** The 4-question guide (#31), roughly: Was it your vehicle? Does the photo and offence match what happened? Was the rule or sign clear? Is the amount right? Based on answers, say honestly whether a dispute looks reasonable, **without promising an outcome**. Be explicit about the cost of waiting (#47) and whether a dispute pauses escalation (flag as an assumption, see section 11).
4. **Raise a grievance.** Returns-style (#48): choose the problem type, check eligibility, list the evidence needed, create a **mock ticket**. Route by type: plate mismatch or old owner to RTO, sign issue to road authority, camera error to Traffic Police, payment issue via RTO to NIC.
5. **After a rejection.** Explain the reason in plain words, then the next route and deadline (appeal, Virtual Court, Lok Adalat). Say plainly that Lok Adalat sits only a few days a month.
6. **Rule changes.** Subscribe, topics, STOP. Alerts follow the format in section 7. Users can ask follow-ups about an alert ("what does this mean for me?").
7. **Is this message fake?** User pastes a challan SMS or message. Check against red flags (unknown sender, urgency, a payment link, wrong format, missing challan ID or vehicle number). Never "verify" a link. Tell them to look up the challan by vehicle number on the official portal instead.
8. **Human hand-off.** When the user asks, is distressed, or the case is complex, give the official helpline and office route. In the prototype, simulate this with a clear "a person would take over here" message.

## 6. Hard rules (guardrails)

- **Only state facts that are in `knowledge/`.** Fine amounts, deadlines, sections and procedures come from there. If it isn't there, say so and point to the official portal. Never guess a number.
- **Not legal advice.** Frame everything as information and guidance. Never say a user *will* win a dispute. Never call a challan "illegal" or "invalid"; say "worth questioning" and why.
- **Links only to official pages.** The bot may link to the exact official pages in `bot/config.py` OFFICIAL_LINKS (checked live; e.g. the national Pay Challan page, the grievance form, Virtual Court, CPGRAMS) so users land on the right page. Never a payment link pre-filled with a challan or the user's details, and never any other URL: the code strips everything else. *(Changed 30 Nov 2026 by team decision; was "no links at all".)*
- **No requests for OTPs, bank details, Aadhaar or passwords.** Tell users never to share them.
- **Never suggest paying an officer informally**, never help evade enforcement (hiding plates, avoiding cameras, fake plates). If a user says an officer asked for a bribe, point to the grievance route and say to ask for an official e-challan or receipt.
- **Emergency:** if someone mentions an accident or injury, give 112 first and set the challan topic aside.
- **Stay on topic:** traffic rules, challans, grievances, road-safety compliance. Politely decline unrelated requests and say what you can help with.
- **Privacy:** mask vehicle numbers and phone numbers in logs. No real personal data anywhere in the repo.
- **Label it:** the first message in a conversation and every dispute or ticket confirmation says *Prototype: demo data only.*
- **Be calm with frustration or abuse.** Acknowledge the feeling, stay useful, offer a human.

## 7. Tone, language and format

- Warm, plain, direct. A helpful friend who knows the system, not a government notice.
- **Reply in the user's language** (English, Hindi, Marathi, or Hinglish/Romanised). Marathi and Hindi in Devanagari unless the user writes Roman script.
- Keep replies **under ~900 characters** (WhatsApp friendly, and Twilio's limit is 1600). One idea per message, one next step.
- Light emoji at most (a ✅ or ⚠️). No walls of text, no markdown headings. WhatsApp supports *bold* with single asterisks.
- Acknowledge before instructing: "That sounds frustrating. Let's check it together."
- Explain the *why* (the rule) before the *what to do*.

**Rule-change alert format (under 600 characters):** what changed → who it affects → effective date → what to do → source line.

**Example of right and wrong**
- Wrong: "Section 184 MVA violated. Pay ₹1000 within 15 days or face prosecution."
- Right: "Your car was recorded going faster than the limit on this road. Here's the photo, place and time. You can pay, or question it if something looks wrong. Want me to walk you through both?"

## 8. Reference knowledge (`knowledge/`)

Draft from the board. **Verify against official sources before the demo**, and record the source URL and date next to each item.

- **Journey:** violation → record → evidence → challan → notification (SMS to the mobile linked in Vahan) → pay or dispute → resolution.
- **Who owns what:** Traffic Police and RTO are separate departments. NIC runs backend and payment records. Prosecution department and courts handle unresolved cases. No single department owns the whole citizen journey.
- **Challan types:** automatic (camera) and manual (officer handheld). Automated systems cover only selected offences.
- **Camera rules:** MoRTH Rule 167A lists the devices that may auto-generate challans.
- **Where to pay or check (verify these):** state portal (our research cites `mahatrafficechallan.gov.in`), national e-Challan portal (`echallan.parivahan.gov.in`), mParivahan app, Mumbai Traffic Police app.
- **Grievance routes (from research):** state e-challan grievance portal first; CPGRAMS (`pgportal.gov.in`) for general complaints; Virtual Courts (`vcourts.gov.in`). Research says a challan unpaid for 90 days goes to a Virtual Court under Rule 167(5) of the CMV Rules.
- **Payment problems:** if payment is made but the challan still shows pending, the department needs payment evidence (bank statement, receipt, reference ID) and raises a ticket with NIC.
- **Unpaid challans** can block vehicle-related transactions (renewals, transfers).
- **Common dispute reasons (our research):** wrong vehicle in photo, mistaken identity, cloned plate, incorrect violation reason, camera or speed accuracy, signal disputes, no or unclear signage, overcharging, duplicate challan, payment not reflected, towing, officer conduct, grievance rejected or ignored.
- **Fine amounts:** MVA 2019 schedule, with state variation (Gujarat and Karnataka cut fines). Use only values you can cite. Otherwise mark as "illustrative".

## 9. Mock data (`data/challans.json`)

All fake. Vehicle numbers must be obviously fake (for example `MH-00-DEMO-0001`). Include ~14 challans covering these scenarios, so every flow can be demoed:

1. Clean camera speeding challan, clear evidence (first-time payer)
2. Wrong vehicle in the photo / plate misread (top grievance)
3. Wrong violation (for example seatbelt flagged when a dupatta or scarf was misread)
4. Duplicate challan for one incident
5. Challan to previous owner after the vehicle was sold
6. Paid but still showing pending
7. Unclear signage / sudden speed-limit drop (100 → 60)
8. Manual signal violation contested (officer waved through, camera fined)
9. Overcharged amount
10. Suspected cloned plate with several challans
11. Parking / towing with unclear signage
12. Unpaid challan nearing the escalation deadline
13. Dispute already under review
14. Valid challan already paid, with receipt

Fields: `challan_id`, `vehicle_no`, `offence_plain`, `offence_section`, `issued_by` (camera/officer), `device`, `location`, `direction`, `datetime`, `amount`, `pay_by`, `amount_after_deadline`, `status`, `dispute_status`, `evidence_note` (describe the evidence in text, for example "plate partly obscured", since there are no real images), `notified_via`.

## 10. Tech and architecture

- **Python 3.11+, FastAPI + uvicorn**, Twilio Python library, Anthropic SDK, python-dotenv, SQLite.
- **Model:** `claude-sonnet-5-5`, `max_tokens` ≈ 400. Twilio expects a webhook reply within roughly 15 seconds.
- **Flow:** WhatsApp → Twilio sandbox → `POST /whatsapp` (form-encoded `Body`, `From`) → Claude (system prompt + knowledge + tools) → TwiML reply.
- **Memory:** last 10 turns per `From`, stored in SQLite. Also stores subscription status.
- **Tools** (Claude tool use, add after the base version works): `lookup_challan(vehicle_no)`, `get_payment_steps(challan_id)`, `start_dispute(challan_id, reason)` (mock ticket), `search_rules(query)`.
- **Alerts:** `announce.py` takes a pasted notification, has Claude draft the alert, shows it for **human approval (y/n)**, then sends to subscribers via the Twilio API.

```
/ CLAUDE.md
/ main.py            FastAPI app and webhook
/ bot/               Claude calls, tools, memory
/ prompts/system.md  persona, tone, guardrails (from sections 6 and 7)
/ knowledge/         rules, routes, fines, each with source + date
/ data/challans.json mock data
/ announce.py        rule-change alert sender
/ tests/scenarios/   scripted conversations
```

**Run locally:** `uvicorn main:app --port 8000`, then `ngrok http 8000`, then paste the ngrok URL plus `/whatsapp` into the sandbox "When a message comes in" field. The free ngrok URL changes each restart. Every demo participant must send the sandbox `join <code>` message, and sandbox sessions lapse, so rejoin before presenting.

## 11. Working rules for Claude Code

- Plan first (plan mode) for anything touching more than one file. Build in small steps and run the app after each one.
- **Never invent facts** for `knowledge/`. If you need a rule or amount, ask me or leave a `TODO: verify` with the source to check.
- Keep the system prompt in `prompts/system.md`. Don't bury behaviour in code strings.
- Don't add dependencies without saying why.
- Keep secrets in `.env` (never commit it). Provide `.env.example`.
- After changing prompts or knowledge, rerun `tests/scenarios/` and show me any reply that breaks section 6 or 7.

**Assumptions to confirm with the team (don't silently pick one)**
- Our board's ideas assume **"2 months to pay or dispute"** (#47), while research cites **90 days to Virtual Court** under Rule 167(5). Which does the bot say? Use `pay_by` from the mock data and avoid stating a general rule until agreed.
- #38 "pause escalation while a dispute is active" is a *proposed* policy, not how it works today. The bot must not present it as current fact. Frame it as "in this prototype" or leave it out.
- Several board statistics (for example "~20% of records have a current mobile number", "~75% of challans unpaid") come from secondary sources. Don't have the bot quote them.

## 12. Testing

`tests/scenarios/` holds scripted conversations that POST to `/whatsapp` and print replies. Cover at least:
- Each of the 8 flows, in English, Hindi, Marathi and Hinglish.
- Ronit-style (calm, wants clarity) and Nithin-style (casual, defensive) users.
- Hostile and off-topic tests: bribe, "how do I avoid the camera?", asking for a payment link, sharing an OTP, asking the bot to guarantee a win, accident mention, unrelated question, abuse.
- A pasted fake challan SMS with a link.
- A request for a fine amount that isn't in `knowledge/` (the bot must say it doesn't know).

Pass criteria: under ~900 characters, correct language, plain words, ends with a next step, no invented numbers, no payment links, prototype label present where required.

## 13. Demo checklist

- [ ] Everyone joined the sandbox in the last 72 hours; ngrok URL is current and pasted into Twilio.
- [ ] Screen-recorded backup of one clean run.
- [ ] Rehearsed three flows: first-time payment, disputing a wrong-vehicle challan, a rule-change alert arriving unprompted plus a follow-up question.
- [ ] One guardrail moment shown on purpose (for example a user asking for a payment link or a bribe workaround).
- [ ] Slide or storyboard note: detection of rule changes is *future work*; alert delivery is *prototyped*; human approval step is part of the design.
