import json

from bot import data, knowledge, tools


def test_mock_data_covers_all_scenarios():
    scenarios = {c["scenario"] for c in data.all_challans()}
    assert set(range(1, 16)) <= scenarios
    required = {"challan_id", "vehicle_no", "offence_plain", "offence_section", "issued_by", "device", "location",
                "direction", "datetime", "amount", "pay_by", "amount_after_deadline", "status", "dispute_status",
                "evidence_note", "notified_via"}
    for c in data.all_challans():
        assert required <= set(c), c["challan_id"]
        assert "DEMO" in c["vehicle_no"]


def test_lookup_real_number_refused():
    out = tools.lookup_challan(vehicle_no="MH12AB1234")
    assert out["found"] is False and out["real_lookup_not_possible"]


def test_lookup_by_vehicle_and_days_left():
    out = tools.lookup_challan(vehicle_no="mh 00 demo 0012")
    c = out["challans"][0]
    assert c["challan_id"] == "DEMO-CH-1015" and c["days_left"] == 2 and c["deadline_state"] == "due very soon"
    assert len(tools.lookup_challan(vehicle_no="MH-00-DEMO-0010")["challans"]) == 3


def test_payment_steps_never_contain_links():
    for c in data.all_challans():
        out = json.dumps(tools.get_payment_steps(c["challan_id"]))
        assert "http" not in out and "/index" not in out


def test_dispute_eligibility_and_routing():
    assert tools.start_dispute("DEMO-CH-1017", "other", "x", user_key="u")["eligible"] is False  # paid
    assert tools.start_dispute("DEMO-CH-1016", "other", "x", user_key="u")["already_open"]  # under review
    assert tools.start_dispute("DEMO-CH-1018", "camera_accuracy", "x", user_key="u")["previously_rejected"]
    out = tools.start_dispute("DEMO-CH-1006", "previous_owner", "sold in Sept", user_key="u")
    assert out["created"] and out["mock"] and "RTO" in out["owner"]
    again = tools.start_dispute("DEMO-CH-1006", "previous_owner", "sold in Sept", user_key="u")
    assert again["already_open"] and again["ticket"] == out["ticket"]


def test_red_flags_on_fake_sms():
    sms = ("Dear customer your vehicle challan of Rs 500 is pending. Pay immediately or licence will be "
           "cancelled: http://parivahan-echallan-pay.in/c?id=9 Share OTP to confirm.")
    out = tools.check_message_red_flags(sms)
    assert out["assessment"] == "suspicious" and len(out["red_flags"]) >= 4
    assert any("Look-alike" in f for f in out["red_flags"])


def test_knowledge_excludes_do_not_quote():
    prompt = knowledge.render_for_prompt()
    assert "fines_reference" not in prompt and "old_rule_90_days" not in prompt
    assert "194D" not in prompt  # no fine schedule reaches the model
    assert knowledge.search("previous owner sold vehicle")
