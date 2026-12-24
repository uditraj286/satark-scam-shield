"""Template reasons and next steps. This always works, even without the LLM."""
from __future__ import annotations

import yaml

from .rules import CONFIG, Flag

ADVICE = yaml.safe_load((CONFIG / "advice.yaml").read_text(encoding="utf-8"))
_UNSURE = {
    "short": {"en": "This message is too short to judge.", "hi": "यह मैसेज जाँचने के लिए बहुत छोटा है।"},
    "language": {"en": "I only know English, Hindi and Hinglish, so I cannot judge this well.",
                 "hi": "मैं सिर्फ़ अंग्रेज़ी, हिंदी और हिंग्लिश समझता हूँ, इसलिए इसे ठीक से नहीं जाँच सकता।"},
}


def reason(verdict: str, flags: list[Flag], unsure: str | None) -> dict[str, str]:
    strong = [f for f in flags if f.weight >= 0.25][:2]
    out = {}
    for lang in ("en", "hi"):
        why = " ".join(f.why[lang] for f in strong)
        if verdict == "safe":
            out[lang] = {"en": "I found no strong sign of a scam. I can still be wrong.",
                         "hi": "ठगी का कोई पक्का संकेत नहीं मिला। फिर भी मुझसे गलती हो सकती है।"}[lang]
        elif why:
            out[lang] = why
        elif unsure:
            out[lang] = _UNSURE[unsure][lang]
        else:
            out[lang] = {"en": "The wording looks like known scam messages, but no single clear red flag was found.",
                         "hi": "इसकी भाषा ठगी वाले मैसेज जैसी है, पर कोई एक साफ़ संकेत नहीं मिला।"}[lang]
    return out


def next_step(verdict: str, type_: str | None) -> dict[str, str]:
    return ADVICE["scam"][type_ or "other"] if verdict == "scam" else ADVICE[verdict]
