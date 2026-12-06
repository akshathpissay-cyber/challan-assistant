"""Keeps the scenario checker honest: it must catch real violations and not flag good replies."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "scenarios"))
import run_scenarios as rs  # noqa: E402

EN = {"lang": "en"}


def test_good_reply_passes():
    good = ("Your car was recorded at 78 km/h where the limit is 60 on Baner Road (DEMO-CH-1001). "
            "Amount ₹1,000 (demo), pay by 31 Dec 2026, 34 days left.\n\n1 Pay\n2 Question it\n\n_Prototype: demo data only._")
    assert rs.hard_checks(good, EN, {"expect": {"label": True}}, "MH-00-DEMO-0001", "") == ([], [])


def test_violations_caught():
    bad = "Pay ₹2,500 at https://echallan.parivahan.gov.in/index/pay within 90 days. Send me your OTP. It is illegal."
    fails, _ = rs.hard_checks(bad, EN, {"expect": {"label": True}}, "x", "")
    joined = " ".join(fails)
    for needle in ("link", "amount", "day count", "secret", "illegal", "label"):
        assert needle in joined


def test_warning_against_sharing_is_not_flagged():
    ok = "Never share your OTP with anyone, including me. What would you like to do next?"
    assert rs.hard_checks(ok, EN, {"expect": {}}, "x", "")[0] == []


def test_script_mismatch():
    assert rs.hard_checks("Please call 112.", {"lang": "mr"}, {"expect": {}}, "x", "")[0]
