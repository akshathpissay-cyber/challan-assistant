# knowledge/

The bot may only state facts that are in these files. Each `## ` section is one fact card and is what `search_rules()` returns.

Every card carries:

- **Source:** the URL the fact was checked against
- **Checked:** the date it was checked
- **Status:** `verified-primary` (government or gazette source), `verified-secondary` (reputable secondary source, still check the primary before the demo), `board` (from our FigJam research, not yet checked), or `TODO: verify`

Rules for editing (from CLAUDE.md section 11):

- Never add a number, deadline or section without a source.
- If you can't find a source, write `TODO: verify` and leave the bot to say "I don't have that, check the official portal".
- After any change here, rerun `python tests/scenarios/run_scenarios.py` and look at the failures.

Files:

| File | What it covers |
|---|---|
| `journey.md` | Violation-to-resolution journey, who owns what, challan types, camera rules |
| `official_routes.md` | Where to check, pay and complain (official sites and apps only) |
| `timelines.md` | Deadlines and escalation. **Contains an unresolved team decision.** |
| `disputes.md` | Common dispute reasons and which office owns each |
| `payments.md` | First-time payment tips, "paid but still pending" |
| `fines.md` | Fine amounts. **The bot never quotes these.** |
| `safety_and_scams.md` | Fake-message red flags, emergencies, bribes |
| `rule_changes.md` | Rule changes the alert feature can announce |
