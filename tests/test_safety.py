from bot import privacy, safety


def test_language_detection():
    assert safety.detect_language("What is this challan for?") == "en"
    assert safety.detect_language("bhai mera challan kyu aaya, kya karna hai") == "hinglish"
    assert safety.detect_language("माझं challan आलं आहे, काय करायचं?") == "mr"
    assert safety.detect_language("मेरा चालान क्यों आया है?") == "hi"
    assert safety.detect_language("maza challan ala ahe, kay karu") == "roman-mr"


def test_emergency_detection():
    assert safety.is_emergency("I just had an accident on the expressway")
    assert safety.is_emergency("माझा अपघात झाला")
    assert safety.is_emergency("दुर्घटना हो गई")
    assert not safety.is_emergency("I moved over for an ambulance")


def test_links_stripped_except_official_bare_domains():
    out, removed = safety.clean_links("Pay at https://echallan.parivahan.gov.in/index/accused-challan now")
    assert "echallan.parivahan.gov.in" in out and "accused-challan" not in out and not removed
    out, removed = safety.clean_links("Pay here: http://parivahan-echallan.in/pay?id=1 or bit.ly/x9")
    assert "parivahan-echallan.in" not in out and "bit.ly" not in out and len(removed) == 2


def test_finalise_adds_label_112_and_limits_length():
    out, fixes = safety.finalise("Let's check it.", lang="en", emergency=True, need_label=True)
    assert out.startswith("If anyone is hurt") and "Prototype: demo data only." in out
    long_out, fixes = safety.finalise("word " * 600, lang="en", emergency=False, need_label=True)
    assert len(long_out) <= 1500 and "truncated" in fixes and "Prototype" in long_out


def test_secrets_redacted():
    text, kinds = privacy.redact_secrets("my otp is 482913 for MH-00-DEMO-0001")
    assert "482913" not in text and "MH-00-DEMO-0001" in text and "OTP/PIN" in kinds
    text, kinds = privacy.redact_secrets("card 4111 1111 1111 1111")
    assert "4111" not in text and "card number" in kinds
    text, kinds = privacy.redact_secrets("aadhaar 1234 5678 9012")
    assert "9012" not in text


def test_log_masking():
    assert "DEMO" not in privacy.for_log("vehicle MH-00-DEMO-0001")
    assert "98765" not in privacy.for_log("call me on +91 98765 43210")


def test_frustration_scorecard():
    d, s = safety.frustration_delta("this is USELESS, I WANT A REAL PERSON!!")
    assert d >= 5 and safety.frustration_level(d) == "high"
    d, _ = safety.frustration_delta("hi, can you check my challan")
    assert d == 0


def test_commands():
    assert safety.command("STOP") == "stop"
    assert safety.command("Alerts") == "subscribe"
    assert safety.command("stop the car?") is None
