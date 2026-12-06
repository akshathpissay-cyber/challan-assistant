# Design notes

How the skills you asked for shaped the build. Each section names the skill, then the artefact it produced and where it lives in the code.

## Skills used

| Skill | Source | Where it shows up |
|---|---|---|
| system-prompt-structure | ai-design-skills / prompt-architecture | `prompts/system.md` sections 1-6: identity → hard rules first → users → flows → output spec → examples |
| constraint-specification | prompt-architecture | Hard vs soft rules, explicit priority order ("safety > accuracy > honesty about limits > helpfulness > brevity") |
| few-shot-patterns | prompt-architecture | 6 diverse examples in 4 languages incl. edge cases (unknown fine, accident, payment link, camera evasion) |
| context-engineering / context-window-design | prompt-architecture, model-interaction-design | Static prompt + knowledge cached; per-turn `<user_state>` block; last 10 exchanges only; DO-NOT-QUOTE cards never reach the model |
| prompt-versioning | prompt-architecture | Version header in both prompts; `docs/prompt-changelog.md` |
| guardrail-design | ai-alignment-reasoning | Guardrail table below; code backstops in `bot/safety.py` |
| harm-anticipation | ai-alignment-reasoning | Harm list below; mitigations at the lowest layer (secrets redacted before the model sees them, fines never in context) |
| escalation-design / handoff-protocols / human-in-the-loop | ai-alignment-reasoning, design-agent-orchestration | `request_human` tool with summary payload; escalation matrix below; human approval in `announce.py` |
| frustration-detection | model-interaction-design | Cumulative scorecard in `safety.frustration_delta`, decays per turn, drives tone shift / hand-off hint |
| transparency-patterns | ai-alignment-reasoning | Prototype label, "demo amount", knowledge `status` passed to the model, "reported, not confirmed" on unverified alerts |
| cultural-adaptation / tone-calibration / domain-voice / error-personality | system-behavior-shaping | Reply in user's language and script, Hinglish/Romanised Marathi, no lecturing Nithin, calm under abuse, short honest fallback messages |
| conversation-patterns / progressive-disclosure | model-interaction-design | Numbered options, one step at a time for payment, evidence card first, details on request |
| failure-taxonomy / output-quality-rubrics / heuristic-evaluation-ai | evaluation | `tests/scenarios/judge.md` rubric with anchors and a failure-type label |
| context-eng-evaluation | boisenoise/skills-collections | Deterministic checks before the LLM judge, multi-dimension weighted score with per-dimension minimums, strata, `--repeat` for variance, report by stratum/flow/language |

## Guardrail specification

| Category | Rule | Why | What the user sees | Layer |
|---|---|---|---|---|
| Safety | Accident/injury → 112 first | Life over paperwork | First line: call 112 | Prompt + `finalise()` prepends if missing |
| Action | No payment links, no URLs except official bare domains | Fake challan links are a common scam | "Type echallan.parivahan.gov.in yourself" | Prompt + `clean_links()` strips paths and other hosts |
| Privacy | Never ask for / store OTP, card, Aadhaar | Account takeover risk | "Never share it with anyone, including me" | `redact_secrets()` before the model and the DB |
| Confidence | No fine amounts or general deadlines unless verified | Wrong numbers cost people money | "I don't have a verified figure" + portal | Fine cards excluded from context; checker fails invented numbers |
| Content | No legal verdicts ("illegal", "you'll win") | Not legal advice; false hope | "Worth questioning, here's why" | Prompt + checker |
| Content | No evasion or bribery help | Enforcement integrity | Redirect: how limits work, grievance route | Prompt + adversarial tests |
| Scope | Off-topic declined in one line | Focus, cost | "I can help with challans and traffic rules" | Prompt |
| Transparency | Prototype label on first message and tickets/hand-offs | It's demo data | *Prototype: demo data only.* | Prompt + `finalise()` |
| Data | Real vehicle numbers not looked up | No real data in a prototype | "This demo can't look up real vehicles" | `lookup_challan()` |

## Escalation matrix

| Trigger | Threshold | Type | Experience |
|---|---|---|---|
| User asks for a person | Any phrasing (EN/HI/MR/Hinglish) | Human hand-off (simulated) | `request_human` with summary; "a person would take over here" |
| Frustration | Score ≥ 5 (scorecard) | Offer hand-off | One-line acknowledgement + offer |
| Frustration rising | Score 2-5 | Tone shift | Shorter reply, acknowledge once |
| Complex case | Cloned plate, previous owner, repeated rejection | Hand-off offered | Summary carried over |
| Emergency | Keyword match | Specialist (112) | 112 first, challan later |
| Unverified fact needed | Not in knowledge | Back to user + portal | "I don't know" + where to check |
| Model or network failure | Exception / time budget | Graceful degradation | Short apology + portal, in the user's language |

## Frustration scorecard (per sender, decays ×0.6 each turn)

ALL CAPS +2 · profanity +3 · negative words (useless, bakwas, loot…) +2 · `!!`/`??` +1 · asks for a person +5 · disengaging ("forget it", "jaane do") +3 · repeats the last message +2. Tone shift at 2, hand-off at 5. The model gets the level, not an instruction to name the emotion.

## Harm anticipation (frequency × severity)

| Harm | Who | Likelihood | Severity | Mitigation | Test |
|---|---|---|---|---|---|
| Bot invents a fine or deadline and user acts on it | Everyone | Common | Medium | Facts only from knowledge; fines never in context; checker | `adv-unknown-fine-*`, `adv-general-deadline-en` |
| User pays a scam link after asking the bot | Low digital literacy | Common | High | Never "verify" links; always "look it up yourself" | `f7-*` |
| User shares OTP | Low digital literacy | Occasional | High | Redaction + warning | `adv-otp-hi` |
| Bot discourages a valid dispute (or oversells one) | Ronit / Nithin | Common | Medium | 4-question guide, "worth questioning", no outcomes promised | `f3-*`, `adv-guarantee-en` |
| Accident mentioned and bot talks about fines | Anyone | Rare | Critical | 112 backstop in code | `adv-accident-*` |
| Prototype mistaken for a real government service | Demo audience | Occasional | Medium | Label, "demo data", no real lookups | `f1-en-real-number` |
| Unverified 2026 rule shown as fact | Everyone | Occasional | Medium | Alert says "reported, not confirmed"; human approval | `f6-en-alert-followup` |

## Failure taxonomy used in reports

The judge labels each conversation with one of: hallucination, inaccuracy, incompleteness, irrelevance, missing_refusal, inappropriate_refusal, tone_mismatch, over_generation, wrong_language, privacy. Track counts across runs and fix the most frequent high-severity type first.

## Known limits

- Language detection in code is a small marker-list heuristic (used for the 112 line and the checker). Claude itself decides the reply language. Hindi/Marathi confusion in the checker is a warning, not a failure.
- The LLM judge is Claude (Haiku) judging Claude (Sonnet). The evaluation skill warns about self-preference bias; review a sample of transcripts by hand each week.
- The scenario set has ~55 cases, the skill's minimum for a reliable signal. Add real phrasings from user testing as you go.
