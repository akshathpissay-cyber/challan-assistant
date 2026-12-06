# Timelines and escalation

> **UNRESOLVED TEAM DECISION (do not let the bot pick).**
> Our board's ideas assume "2 months to pay or dispute" (#47). Our research cites "90 days, then Virtual Court" under the old Rule 167(5).
> While building, we found that Rule 167 was **substituted** in 2026 (Central Motor Vehicles (Third Amendment) Rules, 2026, G.S.R. 48(E), in force for challans from 21 Jan 2026), with a **45-day** window to pay or contest. This changes the picture again.
> Until the team agrees and someone checks the gazette text, the bot uses ONLY the `pay_by` date on each mock challan and does not state a general deadline rule.

## bot_deadline_policy: What the bot says about deadlines
Use the pay-by date shown on the user's challan. If asked for the general rule, say: deadlines depend on the challan and the rules changed in 2026, so check the date on your challan on the official portal. Do not state "90 days", "45 days" or "2 months" as a general rule.
- Source: team decision pending (CLAUDE.md section 11)
- Checked: 2026-11-27
- Status: policy

## old_rule_90_days: The old rule (before 2026) (DO NOT QUOTE)
Under the earlier Rule 167, a challan was to be disposed of within 90 days; if unpaid after 90 days, it was automatically forwarded to the Virtual Court, and licence/registration applications could be held.
- Source: https://informatics.nic.in/files/websites/april-2025/echallan.php ; https://rsdebate.nic.in/bitstream/123456789/739007/1/PQ_259_05042023_U3746_p217_p217.pdf
- Checked: 2026-11-27
- Status: verified-primary (historical). Reference only, the bot does not quote it

## new_rule_2026: The 2026 substituted Rule 167, reported details (DO NOT QUOTE)
Reported details: 45 days from issue to pay or contest online with documents; doing nothing is treated as accepting the challan; an accepted challan must be paid within the next 30 days; a contest is to be decided within 30 days; moving court after a rejected contest is reported to need a 50% deposit. Delhi put its own implementation notification (14 Sep 2026) on hold on 23 Sep 2026 after objections from lawyers.
- Source: https://teamleaseregtech.com/updates/article/52088/central-motor-vehicles-third-amendment-rules-2026/ (G.S.R. 48(E), in force 21 Jan 2026); https://www.deccanherald.com/india/5-traffic-violations-in-a-year-you-may-lose-your-driving-licence-3871262 ; https://www.newkerala.com/news/a/delhi-govt-puts-new-challan-system-implementation-hold-482.htm
- Checked: 2026-11-27
- Status: verified-secondary. TODO: verify every number against the e-Gazette text of G.S.R. 48(E) and Maharashtra's own notification before the bot uses any of it

## dispute_pauses_escalation: Does a dispute pause escalation?
Board idea #38 ("pause escalation while a dispute is active") is a PROPOSED policy, not how it works today. The bot must not present it as current fact. If it comes up, say "in this prototype we're exploring pausing the clock while a dispute is open; today, check your challan's status on the portal".
- Source: our FigJam research board (#38)
- Checked: 2026-11-27
- Status: proposal

## notice_delivery_2026: How fast notices should arrive, reported (DO NOT QUOTE)
Reported for the 2026 rules: e-challans to reach the person within 3 days and physical notices within 15 days.
- Source: https://mumbailive.com/en/transport/strict-action-against-repeat-traffic-violators-92418
- Checked: 2026-11-27
- Status: verified-secondary. TODO: verify. The bot does not quote this
