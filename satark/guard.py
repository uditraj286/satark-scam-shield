"""Last check before anything reaches the screen.

1. The card must match one fixed format.
2. Our own words must never ask for a secret or personal data.
3. Our own words may only mention the helpline and official sites we verified.
If any check fails, we show a plain "Suspicious" card instead.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .cleaner import URL_RE, clean
from .explain import ADVICE
from .rules import Rules

ALLOWED_SITES = {"cybercrime.gov.in", "sancharsaathi.gov.in"}
ALLOWED_NUMBERS = {"1930"}
_PERSONAL = re.compile(
    r"\b(?:enter|share|send|give|tell (?:me|us)|type|provide)\b[^.!?]{0,25}\b(?:aadhaa?r|pan|account number|password|address|date of birth)\b"
    r"|(?:आधार|पैन|खाता|अकाउंट)[^.!?।]{0,20}(?:नंबर|जानकारी)[^.!?।]{0,15}(?:भेजें|बताएँ|बताएं|दें|डालें)", re.I)


class Words(BaseModel):
    model_config = ConfigDict(extra="forbid")
    en: str = Field(min_length=1, max_length=400)
    hi: str = Field(min_length=1, max_length=400)


class FlagOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    level: Literal["strong", "medium", "small"]
    label: Words
    why: Words
    spans: list[tuple[int, int]]


class Card(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verdict: Literal["scam", "suspicious", "safe"]
    score: int = Field(ge=0, le=100)
    language: Literal["en", "hi", "hinglish"]
    scam_type: Literal["kyc", "otp", "job", "lottery", "delivery", "digital_arrest", "loan", "bill", "other"] | None
    scam_type_label: Words | None
    flags: list[FlagOut]
    reason: Words
    next_step: Words
    help: Words | None
    explained_by: Literal["template", "llm"]

    @model_validator(mode="after")
    def type_only_for_risky(self):
        if (self.verdict == "safe" and self.scam_type) or (self.verdict == "scam" and not self.scam_type):
            raise ValueError("Scam needs a type, Safe must not have one")
        return self


_secret_rule = None


def problem(text: str) -> str | None:
    """Return why this sentence must not be shown, or None if it is fine."""
    global _secret_rule
    _secret_rule = _secret_rule or Rules()
    if any(f.id in ("secret_ask", "pin_to_receive") for f in _secret_rule.check(clean(text))):
        return "asks for a secret"
    m = _PERSONAL.search(text)
    if m and not re.search(r"not|never|don't|न |नहीं", text[max(0, m.start() - 20): m.end() + 5], re.I):
        return "asks for personal data"
    if any(u.group().lower().rstrip(".") not in ALLOWED_SITES for u in URL_RE.finditer(text)):
        return "unknown link"
    if any(n not in ALLOWED_NUMBERS for n in re.findall(r"\d{4,}", re.sub(r"(?<=\d)[\s-](?=\d)", "", text))):
        return "unknown number"
    return None


def fallback(language: str = "en") -> Card:
    return Card(verdict="suspicious", score=50, language=language, scam_type=None,
                scam_type_label=None, flags=[],
                reason={"en": "I could not check this properly, so treat it with care.",
                        "hi": "मैं इसे ठीक से नहीं जाँच सका, इसलिए सावधान रहें।"},
                next_step=ADVICE["suspicious"], help=ADVICE["help"], explained_by="template")


def guard(data: dict) -> Card:
    try:
        card = Card(**data)
    except ValidationError:
        return fallback()
    ours = [card.reason, card.next_step] + ([card.help] if card.help else [])
    if any(problem(t) for w in ours for t in (w.en, w.hi)):
        return fallback(card.language)
    return card
