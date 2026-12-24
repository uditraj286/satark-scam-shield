"""Turn the classifier and the rules into one score and one verdict.

score = 100 x (share x classifier + (1 - share) x rules)

Because each side only owns a share, one side alone rarely reaches "Scam".
When they disagree, the score lands in the middle and we say "Suspicious".
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .release import active
from .rules import Flag, strength


@dataclass
class Settings:
    classifier_share: float
    suspicious_from: int
    scam_from: int

    @classmethod
    def load(cls, folder: Path | None = None) -> "Settings":
        d = json.loads(((folder or active()) / "combiner.json").read_text())
        return cls(d["classifier_share"], d["suspicious_from"], d["scam_from"])


def score(p: float, flags: list[Flag], share: float) -> int:
    return round(100 * (share * p + (1 - share) * strength(flags)))


def unsure_reason(text: str) -> str | None:
    """Cases the system was not built for. We never call these Safe."""
    letters = re.findall(r"[^\W\d_]", text)
    known = re.findall(r"[A-Za-z\u0900-\u097F]", text)
    if len(letters) - len(known) > 0.3 * max(len(letters), 1):
        return "language"
    if len(re.findall(r"[\w\u0900-\u097F]+", text)) < 3:
        return "short"
    return None


def verdict(points: int, unsure: str | None, s: Settings) -> str:
    if points >= s.scam_from:
        return "scam"
    if points >= s.suspicious_from or unsure:
        return "suspicious"
    return "safe"


def scam_type(guess: str, flags: list[Flag]) -> str:
    """A strong rule that points to one type beats the type model."""
    for f in flags:  # already sorted, strongest first
        if f.type and f.weight >= 0.55:
            return f.type
    return guess
