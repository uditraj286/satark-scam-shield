import pytest
from satark.cleaner import clean


@pytest.mark.parametrize("raw,tag,secret", [
    ("Call me on 9876543210 now", "<PHONE>", "9876543210"),
    ("Call +91 98765 43210 now", "<PHONE>", "43210"),
    ("Aapka OTP 482913 hai", "<OTP>", "482913"),
    ("आपका ओटीपी 482913 है।", "<OTP>", "482913"),
    ("A/c XX4072 debited", "<ACCOUNT>", "4072"),
    ("Pay to rahul.k@okaxis today", "<UPI>", "rahul"),
    ("Write to a.b@example.com today", "<EMAIL>", "example"),
    ("Aadhaar 1234 5678 9012 linked", "<ID>", "5678"),
    ("Dear Rahul, your bill is ready", "<NAME>", "Rahul"),
    ("call09050000337 today", "<PHONE>", "09050000337"),
    ("Click http://bit.ly/abc?x=1.", "<URL>", "bit.ly"),
    ("Update at sbi-kyc.xyz/login today", "<URL>", "sbi-kyc"),
])
def test_masks_personal_details(raw, tag, secret):
    c = clean(raw)
    assert tag in c.masked and secret not in c.masked


def test_money_is_not_an_otp():
    assert "5000" in clean("OTP share karo, Rs 5000 milega").masked


def test_generic_greeting_is_not_a_name():
    assert "Customer" in clean("Dear Customer, bill due").masked


@pytest.mark.parametrize("raw,lang", [
    ("Your parcel will arrive today.", "en"),
    ("The main gate is closed, ask Ye to call", "en"),
    ("आपका पार्सल आज आएगा।", "hi"),
    ("Dear customer, aapka loan application accepted hai. Reference ID: 9B7X3P2. Install the app from https://loan.example.com/a/b/c/d", "hinglish"),
    ("Aapka parcel aaj aayega, ghar par rahein.", "hinglish"),
])
def test_language(raw, lang):
    assert clean(raw).language == lang


def test_span_maps_back_through_invisible_characters():
    raw = "Share O\u200bTP now"
    c = clean(raw)
    i = c.text.index("OTP")
    s, e = c.original_span(i, i + 3)
    assert raw[s:e] == "O\u200bTP"


def test_empty():
    assert clean("").masked == ""
