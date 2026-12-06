# Fine amounts

> **The bot never quotes a fine amount from this file.** It only quotes the `amount` on the user's own (mock) challan, and says it is demo data.
> Secondary sources disagree on Maharashtra amounts (for example helmet: ₹500 on one site, ₹1,000 on others), and states can notify their own rates. Until someone checks the MVA 2019 gazette and the Maharashtra notification, every amount here is reference only.

## fines_policy: What the bot says when asked for a fine amount
"I don't have a verified amount for that offence. Fines are set in the Motor Vehicles Act and states can change them, so check the official portal or your state traffic police site for the current figure."
- Source: CLAUDE.md section 6 ("never guess a number")
- Checked: 2026-11-27
- Status: policy

## fines_reference: Central schedule figures seen in secondary sources (DO NOT QUOTE)
Over-speeding, light motor vehicle (Section 183): ₹1,000–2,000. Helmet (Section 194D): ₹1,000 + 3-month licence disqualification. Seatbelt (Section 194B): ₹1,000. General offence (Section 177): ₹500.
- Source: https://www.autocarindia.com/e-challan/maharashtra ; https://www.zurichkotak.com/blog/motor-insurance/here-everything-you-need-to-now-about-traffic-fines-in-maharashtra
- Checked: 2026-11-27
- Status: TODO: verify against the gazette (MVA 2019 and Maharashtra notification)

## mock_amounts: Amounts in the demo data
All amounts in data/challans.json are illustrative and made up for the prototype.
- Source: data/challans.json
- Checked: 2026-11-27
- Status: illustrative
