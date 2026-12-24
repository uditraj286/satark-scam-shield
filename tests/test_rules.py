import pytest

from satark.cleaner import clean
from satark.rules import Rules, strength

R = Rules()


def ids(text):
    return {f.id for f in R.check(clean(text))}


@pytest.mark.parametrize("text", [
    "Please share your OTP with me", "OTP mujhe jaldi bhejo", "ओटीपी मुझे बताइए",
    "Kisi ko mat batana, OTP mujhe bhejo",  # the "mat" is not about the OTP
])
def test_asking_for_otp_fires(text):
    assert "secret_ask" in ids(text)


@pytest.mark.parametrize("text", [
    "Never share your OTP or PIN with anyone", "Do not share this OTP", "OTP kisi ko na batayein",
    "OTP, PIN ya password kisi ke saath share na karein", "ओटीपी किसी को न बताएं",
    "The bank will never ask you to send your PIN", "अपना पिन किसी से साझा न करें",
])
def test_warning_not_to_share_is_not_a_flag(text):
    assert not ids(text)


@pytest.mark.parametrize("text,flag", [
    ("This is CBI. There is a warrant in your name", "fake_police"),
    ("मैं सीबीआई से बोल रहा हूँ, आप पर केस दर्ज है", "fake_police"),
    ("Stay on the call and do not tell anyone", "isolation"),
    ("Your account will be blocked today", "block_threat"),
    ("Aaj raat bijli kaat di jayegi", "power_cut"),
    ("Pay the registration fee of Rs 499", "fee_first"),
    ("Enter your PIN to receive the refund", "pin_to_receive"),
    ("Aap KBC lucky draw jeet gaye", "prize"),
    ("Ghar baithe kamaye 5000 roz", "easy_income"),
    ("Install AnyDesk now", "remote_app"),
    ("Papa accident ho gaya, 20000 rupaye bhej do", "relative_trouble"),
])
def test_each_red_flag(text, flag):
    assert flag in ids(text)


@pytest.mark.parametrize("text", [
    "Police said the main road is closed tomorrow", "Police never arrest anyone on a video call",
    "Rs 500 debited from A/c XX1234. Not you? Call us immediately.", "Mummy, school ka function kal hai",
])
def test_normal_messages_have_no_flag(text):
    assert not ids(text)


@pytest.mark.parametrize("url,bad", [
    ("http://sbi-kyc-update.xyz/login", True), ("bit.ly/abc", True), ("https://hdfcbank.com.verify-user.in", True),
    ("http://192.168.4.9/bank", True), ("https://sbi.co.in@evil.com", True),
    ("https://www.hdfcbank.com/cards", False), ("https://retail.onlinesbi.sbi", False), ("https://myschool.org", False),
])
def test_links(url, bad):
    assert R.is_bad_link(url) is bad


def test_highlight_points_at_original_text_even_with_emoji_and_hidden_characters():
    raw = "🙏🙏 Please share your O\u200bTP now"
    span = next(f for f in R.check(clean(raw)) if f.id == "secret_ask").spans[0]
    assert raw[slice(*span)] == "share your O\u200bTP"


def test_highlight_does_not_cut_a_hindi_letter():
    raw = "ओटीपी मुझे बताइए"
    s, e = next(f for f in R.check(clean(raw)) if f.id == "secret_ask").spans[0]
    assert raw[s:e] == raw


def test_strength_grows_but_stays_below_one():
    one, two = R.check(clean("Share your OTP")), R.check(clean("Share your OTP. Install AnyDesk"))
    assert 0 < strength(one) < strength(two) < 1


@pytest.mark.parametrize("text,flag", [
    ("पैसे पाने के लिए यूपीआई पिन दर्ज करें", "pin_to_receive"),
    ("राशि प्राप्त करने हेतु कलेक्ट रिक्वेस्ट स्वीकारें और यूपीआई पिन दर्ज करें", "pin_to_receive"),
    ("प्रवर्तन निदेशालय से बोल रहे हैं, आपके खिलाफ शिकायत है", "fake_police"),
    ("Move your money: transfer it to the RBI safe account", "fake_police"),
    ("Your parcel is held because customs tax is unpaid", "fee_first"),
    ("Beta main papa ka dost hoon, hospital mein hoon, 5000 bhej do", "relative_trouble"),
    ("Claim here amazon-claim-90.fun/145", "bad_link"),
])
def test_gaps_found_in_phase_5(text, flag):
    assert flag in ids(text)


@pytest.mark.parametrize("text", [
    "Your parcel is out for delivery today", "Please keep your personal details private",
    "Your OTP is 482910. Do not share it with anyone.", "Exam fees last date is Friday",
    "आपका पार्सल आज डिलीवर होगा", "Papa hospital se ghar aa gaye, sab theek hai",
])
def test_new_rules_stay_quiet_on_normal_messages(text):
    assert not ids(text)


@pytest.mark.parametrize("url", ["https://www.sbiepay.sbi/secure/billpayment/checkout?m=0", "https://onlinesbi.sbi", "https://bank.sbi/x"])
def test_real_sbi_links_are_not_fake(url):
    assert "bad_link" not in ids("Pay your EMI here " + url)


@pytest.mark.parametrize("url", ["https://sbiepay.sbi.pay-now.com/x", "https://sbiepay-sbi.com", "https://www.sbiepay.sbi@evil.com/x",
                                 "https://evil-sbi.com\\.sbi/x", "https://sbi.xyz", "http://sbiepay.co/pay"])
def test_lookalike_sbi_links_are_still_caught(url):
    assert "bad_link" in ids("Pay your EMI here " + url)


@pytest.mark.parametrize("text", [
    "Our support department requires your registered email, password and one-time verification code.",
    "Our team needs your PIN to finish the review", "Please provide the verification code you received",
    "Refund ke liye aapka OTP chahiye", "हमें आपका पासवर्ड चाहिए",
])
def test_other_ways_to_ask_for_a_secret(text):
    assert "secret_ask" in ids(text)


@pytest.mark.parametrize("text", [
    "Your verification code is 482910. Do not share it.", "Your login code is 5521", "You need your PIN to use the ATM",
    "A strong password needs 8 letters", "We never ask for your password or PIN", "Your password was changed today",
    "Is app ke liye OTP nahi chahiye",
])
def test_normal_code_and_password_messages_are_not_flagged(text):
    assert "secret_ask" not in ids(text)


@pytest.mark.parametrize("text", [
    "Submit your full name, date of birth, PAN number, Aadhaar number and registered phone number for verification.",
    "Aadhaar aur PAN number bata dijiye", "इस नंबर पर आधार की फोटो भेजें",
])
def test_asking_for_personal_details_is_flagged(text):
    assert "personal_info" in ids(text)


@pytest.mark.parametrize("text", [
    "Do not share your Aadhaar number with callers", "Please submit your Aadhaar copy at the school office",
    "Your PAN is linked to your account", "आधार किसी को न भेजें", "Give me the pan, the dal is ready",
])
def test_normal_talk_about_ids_is_not_flagged(text):
    assert "personal_info" not in ids(text)


def test_personal_details_highlight_covers_the_whole_list():
    text = "Submit your full name, date of birth, PAN number, Aadhaar number and registered phone number for verification."
    f = next(f for f in Rules().check(clean(text)) if f.id == "personal_info")
    a, b = f.spans[0]
    assert text[a:b] == "Submit your full name, date of birth, PAN number, Aadhaar number"
