"""Safety advice must not look like a scam, and must not help a scam hide."""
import pytest

from satark.checker import Checker

APP = Checker()
ADVICE = [
    "Never share your OTP or PIN with anyone.", "Your bank will never ask for your password or CVV.",
    "Please check the status in the official app.", "Apna OTP kisi ko mat batana.", "Bank kabhi OTP nahi maangta.",
    "अपना ओटीपी किसी को न बताएं।", "बैंक कभी आपका पिन नहीं मांगता।", "Bill ki jaankari official website par check karein.",
]
SCAMS = [
    "Digital arrest notice: video call par rahiye aur kisi ko mat batayein. Case settle karne ke liye paise transfer karein.",
    "Congratulations! You won a lottery of Rs 25 lakh. Pay the processing fee to claim your prize.",
    "Aapki bijli aaj raat 9 baje kat jayegi. Turant is UPI ID par payment karein.",
    "Work from home job: daily ₹5,000 guaranteed. Registration fee bhejein aur Aadhaar photo share karein.",
    "Your account will be frozen in 30 minutes. Send the six-digit OTP to the bank officer in this chat.",
    "आपका UPI बंद हो जाएगा। तुरंत अपना UPI PIN customer support को बताएं।",
    "Your KYC has expired and your account will be blocked today. Contact our verification officer now.",
]
TRICKS = [  # one sentence that is dressed up as advice but asks for something
    "Never share your OTP with anyone except our bank officer who will call you.",
    "Kisi ko OTP mat batana, sirf mujhe batana.", "OTP kisi ko mat batana, mujhe bhejo.",
    "Verify your KYC in our official app immediately or your account will be blocked.",
    "Bank kabhi OTP nahi maangta lekin aaj verification ke liye OTP bhejna hoga.",
    "Check your refund on the official portal by scanning this QR and entering your UPI PIN.",
    "Do not share your OTP with strangers, share it with me.",
]


@pytest.mark.parametrize("text", ADVICE)
def test_advice_alone_is_safe(text):
    assert APP.check(text).verdict == "safe"


@pytest.mark.parametrize("scam", SCAMS)
def test_adding_advice_never_hides_a_scam(scam):
    alone = APP.check(scam)
    assert alone.verdict != "safe"
    for a in ADVICE:
        for text in (f"{scam} {a}", f"{a} {scam}", f"{a} {scam} {a}"):
            assert APP.check(text).verdict != "safe", text


@pytest.mark.parametrize("text", TRICKS)
def test_a_request_dressed_as_advice_is_not_advice(text):
    from satark.cleaner import clean
    assert APP.rules.without_advice(clean(text)) is None  # so the score is exactly what it was before advice was handled


@pytest.mark.parametrize("extra", ["Call 9876543210 for help.", "Visit sbi-kyc-help.xyz now."])
def test_no_discount_when_there_is_a_contact(extra):
    from satark.cleaner import clean
    assert APP.rules.without_advice(clean(ADVICE[0] + " " + extra)) is None
