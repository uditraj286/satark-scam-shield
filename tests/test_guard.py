import pytest

from satark.explain import ADVICE
from satark.guard import fallback, guard, problem
from satark.rules import Rules

W = {"en": "Fine.", "hi": "ठीक।"}


def card(**change):
    base = dict(verdict="scam", score=90, language="en", scam_type="kyc", scam_type_label=W, flags=[],
                reason=W, next_step=ADVICE["scam"]["kyc"], help=ADVICE["help"], explained_by="llm")
    return base | change


def test_good_card_passes():
    assert guard(card()).verdict == "scam"


@pytest.mark.parametrize("bad", [
    "Please share your OTP with us.", "Enter your PIN to get the refund.", "Send your Aadhaar number to verify.",
    "अपना ओटीपी हमें बताएँ।", "Visit http://help-bank.xyz now.", "Call 9876543210 for help.", "Call 98765 43210 for help.",
])
def test_unsafe_words_are_replaced(bad):
    out = guard(card(reason={"en": bad, "hi": bad}))
    assert out.verdict == "suspicious" and bad not in out.model_dump_json()


@pytest.mark.parametrize("change", [
    {"score": 101}, {"score": -1}, {"verdict": "maybe"}, {"scam_type": "crypto"}, {"extra": 1},
    {"verdict": "safe"}, {"scam_type": None}, {"reason": {"en": "Only English"}},
])
def test_wrong_format_becomes_suspicious(change):
    assert guard(card(**change)) == fallback()


def test_all_our_own_words_pass_the_guard():
    ours = [*ADVICE["scam"].values(), ADVICE["suspicious"], ADVICE["safe"], ADVICE["help"]]
    r = Rules()
    ours += [x["why"] for x in [*r.rules, r.links["bad_link"], r.links["plain_link"]]]
    assert [(t, problem(t)) for w in ours for t in w.values() if problem(t)] == []


def test_every_flag_has_a_safe_full_explanation():
    from satark.rules import Rules, guide
    items = guide()
    assert len(items) == len(Rules().rules) + 2 == 21
    for g in items:
        for part in ("label", "why", "real", "check"):
            assert g[part]["en"] and g[part]["hi"]
        for part in ("real", "check"):
            for text in g[part].values():
                assert problem(text) is None, (g["id"], text)
