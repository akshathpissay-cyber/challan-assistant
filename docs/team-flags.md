# Decisions and checks the team needs to make

Nothing here was picked silently. The bot is set up to stay neutral on each until you decide.

## 1. Which deadline does the bot talk about? (blocking for the cost-of-waiting idea #47)

Three versions are in play:

| Version | Where it comes from |
|---|---|
| "2 months to pay or dispute" | Our board (#47) |
| "90 days, then Virtual Court" (old Rule 167(5)) | Our research; NIC e-Challan page (2025) |
| **"45 days to pay or contest; silence = accepted; then 30 days to pay"** | Central Motor Vehicles (Third Amendment) Rules, 2026, G.S.R. 48(E), reported in force for challans from 21 Jan 2026 |

The 2026 change was found while building and is not on the board yet. Delhi put its own implementation on hold on 23 Sep 2026 after lawyers objected, so state practice may differ. **What the bot does now:** quotes only each challan's `pay_by` date and refuses to state a general rule. **To decide:** do we update the board and mock data to the 45-day model? Someone needs to read the e-Gazette text of G.S.R. 48(E) and check Maharashtra's notification.

## 2. "Pause escalation while a dispute is active" (#38)

Still a proposal. The bot is told never to present it as current. If you want to demo it, say "in this prototype" on a slide, not in the bot.

## 3. Lok Adalat frequency

The board says "sits only a few days a month". A secondary source lists National Lok Adalat on a few dates a year (next: 12 Dec 2026). District-level Lok Adalats may be more frequent. The bot currently says "only on a few set days, check the next date for your district", which fits both. Confirm before the demo.

## 4. Helpline number

No verified helpline is in `knowledge/`, so the hand-off message gives none. Add the Parivahan / Maharashtra Traffic Police helpline with a source if you want one shown.

## 5. Fine amounts

Secondary sources disagree on Maharashtra fines (e.g. helmet ₹500 on one site, ₹1,000 on others). The bot quotes only the demo amount on a challan. If you want real amounts, check the MVA 2019 gazette and Maharashtra's notification and add them to `knowledge/fines.md` as a quotable card.

## 6. Items marked `TODO: verify` in knowledge/

Run `grep -rn "TODO: verify" knowledge/` for the list (portal menu names, app publishers, Form 29/30, payment-update waiting time, the 112 source link). Check each against the live official site before the demo and update **Source** and **Checked**.

## 7. Board statistics

The bot does not quote "~20% current mobile numbers" or "~75% unpaid". Keep them on slides with their sources.

## 8. Demo data dates

Challan dates are set around 27 Nov 2026. DEMO-CH-1015 is "due in 2 days" on 27 Nov. If you demo later, move its `pay_by` so the "deadline is close" story still works.
