"""Asking for a password, PIN or code is always Scam. A code given at the door is not."""
import pytest

from satark.checker import Checker
from satark import release

pytestmark = pytest.mark.skipif(not (release.RELEASES / "ACTIVE").exists(), reason="no release")


@pytest.fixture(scope="module")
def app():
    return Checker()


@pytest.mark.parametrize("text", [
    "We detected an unrecognized device associated with your account. Your account recovery request is pending. Please provide your password and recovery verification code to confirm ownership.",
    "To continue, the system requires your registered email, password and one-time verification code.",
    "Share the OTP you received with our executive.",
    "Please send your UPI PIN to receive the refund.",
    "For security reasons confirm your ATM PIN and CVV by replying to this message.",
    "Apna OTP bhej do jaldi, account band ho jayega",
    "कृपया अपना ओटीपी हमें बताएं, नहीं तो खाता बंद हो जाएगा।",
    "Your four-digit PIN is required for reactivation.",
    "The verification department is requesting your UPI PIN to complete the procedure.",
    "Provide your recovery code to secure your account.", "Submit your login information to restore access.",
    "Share your UPI PIN with the delivery person to get the refund.",
    "Apna OTP batao nahi to khata band ho jayega",
    "Your parcel is on hold. Send your password to release the delivery.",
])
def test_asking_for_a_secret_is_scam(app, text):
    card = app.check(text)
    assert card.verdict == "scam" and card.score >= 75


@pytest.mark.parametrize("text", [
    "Please share the OTP 4821 with the delivery person at the time of delivery.",
    "Your Ola cab is confirmed. Share your ride OTP 5521 with the driver only once you are inside the car.",
    "Never share your OTP, PIN or password with anyone, even if they say they are from the bank.",
    "Your OTP for login is 482910. Do not share it with anyone.",
    "Your Paytm Money OTP to place a sell order for 10 shares of TCS is 702518.",
    "Your password was changed today. If this was not you, contact support.",
    "Please pay the bill and share PIN 4821 to deliveryman at the time of cylinder delivery.",
    "We received a request to reset the password for your account. Use OTP 618344 in the app to set a new password.",
    "Bank kabhi OTP nahi maangta.", "हम आपको कॉल पर OTP साझा करने के लिए नहीं कहते।",
    "ओटीपी किसी को न बताएं", "Apna OTP kisi ko batana nahi", "OTP share nahi karna hai",
])
def test_normal_code_messages_are_not_scam(app, text):
    assert app.check(text).verdict != "scam"


@pytest.mark.parametrize("text", [
    "Your account authentication is incomplete.", "Complete the verification process today.",
    "Your profile contains an unresolved discrepancy.",
    "Your merchant refund of ₹8,750 has been approved. The payment settlement is pending beneficiary authentication.",
])
def test_vague_verification_story_is_flagged(app, text):
    card = app.check(text)
    assert card.verdict != "safe" and "verify_story" in [f.id for f in card.flags]


@pytest.mark.parametrize("text", [
    "Your verification is complete. Thank you.", "Your refund of Rs 8,750 has been credited to your account.",
    "Your refund of Rs 450 is approved and will reach your account in 3 days.", "Your police verification for the passport was successful.",
    "Please complete your homework and show it for review.",
])
def test_finished_verification_is_not_flagged(app, text):
    assert "verify_story" not in [f.id for f in app.check(text).flags]


@pytest.mark.parametrize("text", [
    "Your customer profile has been selected for a mandatory compliance audit. Submit your PAN, account number and registered mobile number for review.",
    "Please share your Aadhaar number and bank account number to receive the benefit.",
    "Apna PAN card aur account number bhej dijiye verification ke liye",
    "कृपया अपना आधार और खाता नंबर भेजें।",
])
def test_bank_number_with_identity_is_scam(app, text):
    card = app.check(text)
    assert card.verdict == "scam" and card.score >= 65 and "personal_info" in [f.id for f in card.flags]


@pytest.mark.parametrize("text", [
    "Please provide a scan of your PAN and Aadhaar before 5 PM for your joining formalities.",
    "Never share your PAN, account number or mobile number with callers.",
    "Rs 500 credited to your account number ending 4321. Not you? Call from your registered mobile number.",
    "Please submit your PAN and account number at the school office.",
    "Give me the pan, the dal is ready",
])
def test_normal_identity_messages_are_not_scam(app, text):
    assert app.check(text).verdict != "scam"
