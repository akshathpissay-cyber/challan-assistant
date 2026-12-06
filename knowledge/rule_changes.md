# Rule changes (for alerts)

Alerts are drafted by `announce.py` from a pasted official notification, then approved by a person before sending. This file holds alerts that have been approved, so the bot can answer follow-up questions ("what does this mean for me?").

Detection of rule changes is future work. Only delivery is prototyped.

## alert_demo_rule167_2026: DEMO alert, new challan timelines (Rule 167, 2026)
DEMO ALERT, NOT VERIFIED. Reported change: for challans issued from 21 Jan 2026, you have 45 days to pay a challan or contest it online with documents. If you do nothing, it counts as accepted. Who it affects: every vehicle owner. What to do: check your challans now by vehicle number on the official portal and act before the 45 days run out.
- Source: https://teamleaseregtech.com/updates/article/52088/central-motor-vehicles-third-amendment-rules-2026/ (G.S.R. 48(E))
- Checked: 2026-11-27
- Status: verified-secondary. TODO: verify against the gazette before showing this as real. In the demo, present it as a sample alert
