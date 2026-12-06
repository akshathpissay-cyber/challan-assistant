"""Runs the full message pipeline with a scripted fake Claude, so it needs no network or API key."""
from types import SimpleNamespace

from bot import brain, memory, privacy


class FakeClaude:
    """First call asks for a tool, second call answers with the given text."""

    def __init__(self, tool=None, tool_input=None, answer="ok"):
        self.calls = []
        self.tool, self.tool_input, self.answer = tool, tool_input or {}, answer

    def create(self, **kw):
        self.calls.append(kw)
        if self.tool and len(self.calls) == 1:
            block = {"type": "tool_use", "id": "t1", "name": self.tool, "input": self.tool_input}
            return SimpleNamespace(stop_reason="tool_use", content=[block])
        return SimpleNamespace(stop_reason="end_turn", content=[{"type": "text", "text": self.answer}])


def test_first_message_gets_label_and_tool_result_reaches_model():
    fake = FakeClaude("lookup_challan", {"vehicle_no": "MH-00-DEMO-0001"}, "Found 1 challan. Reply 1 to pay.")
    r = brain.handle_message("whatsapp:+910000000001", "MH-00-DEMO-0001", client=fake)
    assert "Prototype: demo data only." in r.text and r.tools_used == ["lookup_challan"]
    tool_result = fake.calls[1]["messages"][-1]["content"][0]["content"]
    assert "DEMO-CH-1001" in tool_result
    # cached static prompt + dynamic state
    assert fake.calls[0]["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "<user_state>" in fake.calls[0]["system"][1]["text"]


def test_second_message_no_label_unless_ticket():
    addr = "whatsapp:+910000000002"
    brain.handle_message(addr, "hi", client=FakeClaude(answer="Hello!"))
    r = brain.handle_message(addr, "thanks", client=FakeClaude(answer="Welcome."))
    assert "Prototype" not in r.text
    fake = FakeClaude("start_dispute", {"challan_id": "DEMO-CH-1002", "problem_type": "wrong_vehicle",
                                        "reason": "not my car"}, "Ticket created.")
    r = brain.handle_message(addr, "yes raise it", client=fake)
    assert "Prototype: demo data only." in r.text


def test_emergency_and_secret_handling():
    fake = FakeClaude(answer="Let's look at the challan later.")
    r = brain.handle_message("whatsapp:+910000000003", "accident ho gaya, otp 123456 aaya hai", client=fake)
    assert "112" in r.text
    sent = fake.calls[0]["messages"][-1]["content"]
    assert "123456" not in sent
    stored = memory.history(privacy.sender_key("whatsapp:+910000000003"))
    assert all("123456" not in m["content"] for m in stored)
    assert "emergency_detected: YES" in fake.calls[0]["system"][1]["text"]


def test_model_link_is_stripped():
    fake = FakeClaude(answer="Pay here: https://echallan-pay.co/abc . Or type echallan.parivahan.gov.in")
    r = brain.handle_message("whatsapp:+910000000004", "send link", client=fake)
    assert "echallan-pay.co" not in r.text and "echallan.parivahan.gov.in" in r.text


def test_commands_bypass_claude():
    class Boom:
        def create(self, **kw):
            raise AssertionError("should not call Claude")

    r = brain.handle_message("whatsapp:+910000000005", "ALERTS", client=Boom())
    assert "subscribed" in r.text and memory.subscribers()
    r = brain.handle_message("whatsapp:+910000000005", "STOP", client=Boom())
    assert not memory.subscribers()


def test_fallback_when_claude_fails():
    class Down:
        def create(self, **kw):
            raise ConnectionError("down")

    r = brain.handle_message("whatsapp:+910000000006", "mera challan", client=Down())
    assert "echallan.parivahan.gov.in" in r.text and "error fallback" in r.fixes


def test_command_reply_uses_last_language():
    addr = "whatsapp:+910000000007"
    brain.handle_message(addr, "मला नियम बदलांचे अलर्ट हवे आहेत", client=FakeClaude(answer="ठीक आहे. STOP पाठवा."))
    r = brain.handle_message(addr, "STOP", client=FakeClaude())
    assert r.lang == "mr" and "ALERTS" in r.text
