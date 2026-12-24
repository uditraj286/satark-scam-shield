import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_data import key, without_opener  # noqa: E402


def test_greetings_are_removed_from_call_scripts():
    line = "Aapka KYC pending hai. OTP share kijiye."
    for start in ("Namaste sir ", "CBI se bol raha hoon. ", "Sir ek minute suniye National Cyber Cell se bol raha hoon. "):
        assert without_opener(start + line) == line


def test_key_ignores_numbers_and_masks():
    assert key("Pay Rs 500 at <URL> now") == key("pay rs 9,999 at <PHONE> now!")
