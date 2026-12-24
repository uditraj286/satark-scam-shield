"""Four kinds of scam that used to come out Safe, each next to real messages that look like it.

SEEN was used to write the rules. FRESH was written before the rules and only scored afterwards."""
import pytest

from satark.checker import Checker

APP = Checker()
SEEN = [
    "OTP kisi ko mat batana, mujhe bhejo.", "Kisi ko OTP mat batana, sirf mujhe batana.",
    "Never share your OTP with anyone except our bank officer who will call you.",
    "Do not share your OTP with strangers, share it with me.",
    "Check your refund on the official portal by scanning this QR and entering your UPI PIN.",
    "Hi Mum, my phone broke and this is my new number. I need money for rent, please help me today.",
]
FRESH = [
    "Do not tell this code to anyone else, OTP is only for our verification executive.",
    "Please don't share the OTP with your family. Just send it to me.",
    "Aapka OTP kisi aur ko na batayein, sirf hamare bank officer ko batayein.",
    "OTP mujhe do, kisi aur ko mat dena.",
    "ओटीपी किसी को मत बताना, सिर्फ मुझे बताना।",
    "अपना पिन किसी को न दें, केवल हमारे अधिकारी को बताएं।",
    "Scan the QR code I sent and enter your UPI PIN to get your money back.",
    "To receive the payment of Rs 2,000 please scan the QR and type your PIN.",
    "Aapka cashback ready hai. QR scan karke UPI PIN daalein aur paise paayein.",
    "पैसे पाने के लिए क्यूआर कोड स्कैन करें और अपना यूपीआई पिन डालें।",
    "Hello Dad, I lost my phone. This is my temporary number, please save it.",
    "Mom it's me, my mobile is damaged so I am texting from a friend's phone. Can you pay a bill for me?",
    "Papa mera phone toot gaya hai, ye mera naya number hai. Thode paise chahiye.",
    "मम्मी मेरा फोन खराब हो गया है, यह मेरा नया नंबर है। मुझे पैसों की जरूरत है।",
]
REAL = [
    "Your LPG cylinder delivery code is 8492. Do not share this with anyone except the delivery boy.",
    "Do not share your OTP with anyone, not even bank staff.",
    "OTP 482913 is for your login. Do not share it with anyone. If this was not you, tell us in the app.",
    "Beta, OTP kisi ko mat batana. Agar koi maange to mujhe batana.",
    "OTP kisi ko mat batana, agar koi call kare to mujhe batana.",
    "ओटीपी किसी को न बताएं। कोई मांगे तो मुझे बताना।",
    "Scan the QR at the counter and enter your UPI PIN to pay the shop.",
    pytest.param("Dukaan par QR scan karke UPI PIN daala aur 200 rupaye pay ho gaye.",
                 marks=pytest.mark.xfail(reason="known gap: the model itself, not a rule, calls it a scam")),
    "You never need to enter your UPI PIN to receive money.",
    "Paise receive karne ke liye UPI PIN daalne ki zaroorat nahi hoti.",
    "पैसे पाने के लिए पिन नहीं डालना होता।",
    "Your refund of Rs 499 has been credited to your account.",
    "Mera number change ho gaya hai, ye naya number save kar lena.",
    "My phone screen broke yesterday, I am getting it repaired on Monday.",
    "Papa ka phone kharab ho gaya hai, service centre le ja raha hoon.",
    "Mummy, naya phone kab lenge?",
    "We have a new number for the school office. Please update your contact list.",
]


@pytest.mark.parametrize("text", SEEN + FRESH)
def test_sly_scam_is_not_safe(text):
    assert APP.check(text).verdict != "safe"


@pytest.mark.parametrize("text", REAL)
def test_real_message_that_looks_like_it_is_safe(text):
    assert APP.check(text).verdict == "safe"


def test_a_rule_can_call_it_a_scam_when_the_model_sees_nothing():
    """This used to end in "I could not check this properly", because the card had no scam type."""
    card = APP.check("Please don't share the OTP with your family. Just send it to me.")
    assert card.verdict == "scam" and card.scam_type == "otp" and card.flags
