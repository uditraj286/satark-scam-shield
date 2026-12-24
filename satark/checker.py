"""The whole path: cleaner -> rules + classifier -> combiner -> reasons -> guard."""
from __future__ import annotations

import sys

from .classifier import Classifier
from .cleaner import clean
from .combiner import Settings, score, scam_type, unsure_reason, verdict
from .explain import ADVICE, next_step, reason
from .guard import Card, fallback, guard
from .release import active, usable
from .rules import Rules, level


class Checker:
    def __init__(self, llm=None):
        self.llm = llm  # optional, may only reword the reason
        self.rules = Rules()
        folder = active()  # read once, so the model and its settings are always from one release
        try:
            self._load(folder)
        except Exception as problem:
            print(f"Release {folder.name} could not be loaded ({type(problem).__name__}). Trying an older one.", file=sys.stderr)
            for other in (d for d in usable() if d != folder):
                try:
                    self._load(other)
                    break
                except Exception:
                    continue
            else:
                raise

    def _load(self, folder):
        classifier, settings = Classifier(folder), Settings.load(folder)
        self.classifier, self.settings, self.release = classifier, settings, folder.name

    def check(self, message: str) -> Card:
        try:
            return self._check(message)
        except Exception:  # the user must always get a careful answer, never a crash
            return fallback()

    def _points_without_advice(self, msg) -> int:
        """Safety advice must not raise the score. What is left is scored alone, so adding advice hides nothing."""
        rest = self.rules.without_advice(msg)
        if rest is None:
            return 100
        if not rest.strip():
            return 0  # nothing but advice
        left = clean(rest)
        if unsure_reason(left.text):
            return 100  # too little left to judge, so keep the first score
        return score(self.classifier.predict(left.masked).probability, self.rules.check(left), self.settings.classifier_share)

    def _check(self, message: str) -> Card:
        msg = clean(message)
        flags = self.rules.check(msg)                     # sees links, stays in memory
        guess = self.classifier.predict(msg.masked)       # sees masked text only
        unsure = unsure_reason(msg.text)
        points = score(guess.probability, flags, self.settings.classifier_share)
        points = min(points, self._points_without_advice(msg))
        risky = points >= self.settings.suspicious_from
        if self.rules.only_wording(msg, flags):  # wording alone is not enough to call an official link a scam
            points = min(points, self.settings.scam_from - 1)
        elif not unsure:  # a password, or bank number + identity: no honest sender asks for these
            points = max(points, self.rules.least_score(msg))
        if unsure or self.rules.never_safe(flags):  # we cannot call this Safe, so the number must not look safe either
            points = max(points, self.settings.suspicious_from)
        v = verdict(points, unsure, self.settings)        # locked from here on
        # No type when we only said "Suspicious" because the text was too short or unknown.
        kind = scam_type(guess.scam_type, flags) if risky or v == "scam" else None
        card = guard(dict(
            verdict=v, score=points, language=msg.language, scam_type=kind,
            scam_type_label=ADVICE["types"][kind] if kind else None,
            flags=[dict(id=f.id, level=level(f.weight), label=f.label, why=f.why, spans=f.spans) for f in flags],
            reason=reason(v, flags, unsure), next_step=next_step(v, kind),
            help=None if v == "safe" else ADVICE["help"], explained_by="template"))
        words = self.llm.reasons(msg.masked, v, [f.label for f in flags]) if self.llm else None
        if not words:
            return card
        better = guard(card.model_dump() | dict(reason=words, explained_by="llm"))
        # The guard swaps a bad card for a fallback. Then the template card is the right one to keep.
        return better if better.explained_by == "llm" else card
