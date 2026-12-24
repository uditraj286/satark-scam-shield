import json
import re
import logging
from pathlib import Path

import pytest

from satark.release import RELEASES

if not (RELEASES / "ACTIVE").exists():
    pytest.skip("model not trained", allow_module_level=True)

from fastapi.testclient import TestClient

from satark import api

client = TestClient(api.app, base_url="http://127.0.0.1")
WEB = Path(api.WEB)
JS = (WEB / "app.js").read_text(encoding="utf-8")
EXAMPLES = dict(re.findall(r'^  (kyc|arrest|bank): ("(?:Dear|नमस्ते|Rs).*"),$', JS, re.M))


def check(text):
    r = client.post("/check", json={"text": text})
    assert r.status_code == 200
    return r.json()


@pytest.mark.parametrize("name,verdict,kind", [
    ("kyc", "scam", "kyc"), ("arrest", "scam", "digital_arrest"), ("bank", "safe", None)])
def test_demo_examples(name, verdict, kind):
    out = check(json.loads(EXAMPLES[name]))
    assert (out["verdict"], out["scam_type"]) == (verdict, kind)


def test_output_format():
    out = check("Share your OTP now")
    assert set(out) == {"verdict", "score", "language", "scam_type", "scam_type_label", "flags", "reason",
                        "next_step", "help", "explained_by"}
    assert 0 <= out["score"] <= 100 and set(out["reason"]) == {"en", "hi"}


@pytest.mark.parametrize("text", ["ok mummy", "👍", "உங்கள் கணக்கு முடக்கப்படும் உடனே அழைக்கவும்"])
def test_unsure_is_suspicious_never_safe(text):
    out = check(text)
    assert out["verdict"] == "suspicious" and out["score"] >= api.checker.settings.suspicious_from


def test_crash_inside_gives_careful_answer(monkeypatch):
    monkeypatch.setattr(api.checker.classifier, "predict", lambda m: 1 / 0)
    assert check("hello how are you")["verdict"] == "suspicious"


@pytest.mark.parametrize("body", [{"text": "   "}, {"text": ""}, {"text": "secret-xyz " * 1000}, {"wrong": "secret-xyz"}])
def test_bad_input_does_not_repeat_the_message(body):
    r = client.post("/check", json=body)
    assert r.status_code == 422 and "secret-xyz" not in r.text


def test_message_is_not_in_answer_or_logs(caplog, capsys):
    caplog.set_level(logging.DEBUG)
    out = client.post("/check", json={"text": "Zebra-7731 share your OTP now"})
    printed = capsys.readouterr()
    assert "Zebra-7731" not in out.text + caplog.text + printed.out + printed.err


def test_other_hosts_are_refused():
    assert client.get("/", headers={"host": "evil.example"}).status_code == 400


def test_page_loads_nothing_from_the_internet():
    assert client.get("/").status_code == 200
    page = (WEB / "index.html").read_text() + (WEB / "style.css").read_text()
    assert "http" not in page and "default-src 'self'" in client.get("/").headers["content-security-policy"]


def test_long_odd_text_is_fast():
    import time
    for text in ("send " * 1000, "account " * 620, "police " * 700, "a" * 5000, "भेज " * 1200, "1" * 5000, "www." * 1200):
        t = time.perf_counter()
        check(text[:5000])
        assert time.perf_counter() - t < 1.5, text[:10]


EMI = "Your SBI loan EMI of Rs 137 is overdue and remains unpaid. Pay immediately using the link below: {} Ignore if already paid."


@pytest.mark.skipif(not (RELEASES / "ACTIVE").exists(), reason="model not trained")
@pytest.mark.parametrize("text,scam", [
    (EMI.format("https://www.sbiepay.sbi/secure/pay?m=0"), False),
    (EMI.format("https://sbiepay-sbi.com/secure/pay?m=0"), True),
    (EMI.format("https://www.sbiepay.sbi/pay") + " Or share your OTP and card PIN with our officer.", True),
])
def test_official_link_stops_scam_only_without_strong_flags(text, scam):
    from satark.checker import Checker
    card = Checker().check(text)
    assert (card.verdict == "scam") == scam and card.verdict != "safe"
