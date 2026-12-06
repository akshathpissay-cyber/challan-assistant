# Official routes (check, pay, complain)

The bot only ever names these as **bare domains** typed by the user themselves. It never sends a clickable payment link. The code strips any other URL from replies.

## portal_national: National e-Challan portal
echallan.parivahan.gov.in is the national e-Challan site run under the Ministry of Road Transport and Highways. You can check a challan by vehicle number, driving licence number or challan number (there is a CAPTCHA step), see details and pay. It also has a complaint/grievance option.
- Source: https://echallan.parivahan.gov.in (site); https://www.business-standard.com/amp/about/how-to-e-challan (complaint section)
- Checked: 2026-11-27
- Status: verified-secondary. TODO: open the site before the demo and confirm menu names

## portal_maharashtra: Maharashtra state e-challan portal
Our research cites mahatrafficechallan.gov.in as the Maharashtra Traffic Police e-challan portal.
- Source: our FigJam research board; also listed at https://www.zurichkotak.com/blog/motor-insurance/here-everything-you-need-to-now-about-traffic-fines-in-maharashtra
- Checked: 2026-11-27
- Status: verified-secondary. TODO: open the site before the demo

## app_mparivahan: mParivahan app
mParivahan is the government's mobile app for vehicle and licence services, including challans. Install it only from the official Play Store or App Store listing published by the Ministry of Road Transport and Highways / NIC.
- Source: our FigJam research board
- Checked: 2026-11-27
- Status: board. TODO: verify the publisher name shown on the store listing

## app_mumbai: Mumbai Traffic Police app
Our research lists the Mumbai Traffic Police app as a route for Mumbai challans.
- Source: our FigJam research board
- Checked: 2026-11-27
- Status: board. TODO: verify exact app name and publisher

## grievance_order: Where to complain, in order
1. The e-challan portal's own grievance/complaint option (state portal, or echallan.parivahan.gov.in).
2. CPGRAMS at pgportal.gov.in (the Centralised Public Grievance Redress and Monitoring System) for general complaints about a department.
3. Virtual Courts at vcourts.gov.in, where traffic challans that go to court can be seen and settled online.
- Source: our FigJam research board; https://informatics.nic.in/files/websites/april-2025/echallan.php (Virtual Court)
- Checked: 2026-11-27
- Status: board + verified-primary (Virtual Court)

## lok_adalat: Lok Adalat
Lok Adalat is a settlement forum where pending challans can sometimes be settled. It sits only on a few set days, so you have to check the next date for your district.
- Source: our FigJam research board ("sits only a few days a month")
- Checked: 2026-11-27
- Status: board. TODO: verify. A secondary source lists National Lok Adalat on a few dates a year (e.g. 12 Dec 2026), which may differ from the board's "few days a month"

## regular_court: Regular court
Under the earlier rule, people could also choose to contest a case in a regular court instead of the Virtual Court.
- Source: https://informatics.nic.in/uploads/pdfs/74735140_echallan.pdf
- Checked: 2026-11-27
- Status: verified-primary for the pre-2026 rule. See timelines.md for the 2026 change

## helpline: Human help
TODO: verify the official e-Challan / Parivahan helpline number and the Maharashtra Traffic Police helpline before the demo. Until then the bot must NOT give a phone number. It says: "In the real service, a person from the traffic helpdesk would take over here" and points to the portal's grievance option or the nearest traffic police office / RTO.
- Source: none yet
- Checked: 2026-11-27
- Status: TODO: verify
