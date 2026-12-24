"""Load the trained models. Input is always masked text from the cleaner."""
from dataclasses import dataclass
from pathlib import Path

import joblib

from .release import active


@dataclass
class Prediction:
    probability: float   # 0 to 1, how scam-like the text is
    scam_type: str       # only meaningful when the message looks like a scam


class Classifier:
    def __init__(self, folder: Path | None = None):
        folder = folder or active()
        saved = joblib.load(folder / "scam_classifier.joblib")
        self.model, self.cutoff = saved["model"], float(saved["cutoff"])
        self.types = joblib.load(folder / "scam_type.joblib")
        self.net = None
        if (folder / "net.pt").exists():
            from .neural import Net  # torch is only needed for these releases
            self.net = Net(folder)

    def probability(self, masked: str) -> float:
        p = float(self.model.predict_proba([masked])[0, 1])
        return (p + self.net.probability(masked)) / 2 if self.net else p

    def predict(self, masked: str) -> Prediction:
        return Prediction(self.probability(masked), str(self.types.predict([masked])[0]))
