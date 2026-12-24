"""Text features shared by training and the app."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

# \w alone splits Hindi words at vowel signs, so the Devanagari block is added.
WORD = r"(?u)[\w\u0900-\u097F]+"


def prepare(masked: str) -> str:
    text = re.sub(r"<([A-Z]+)>", lambda m: f" tag{m.group(1).lower()} ", masked).lower()
    # One token per number: "2,500.00" or "21-12-26" must not look like many numbers.
    text = re.sub(r"\d(?:[\d,.:/-]*\d)?", "0", text)
    return re.sub(r"\s+", " ", text).strip()


def make_features(kind: str = "both") -> FeatureUnion:
    parts = []
    if kind in ("word", "both"):
        parts.append(("word", TfidfVectorizer(preprocessor=prepare, token_pattern=WORD, ngram_range=(1, 2),
                                              min_df=2, sublinear_tf=True)))
    if kind in ("char", "both"):
        parts.append(("char", TfidfVectorizer(preprocessor=prepare, analyzer="char_wb", ngram_range=(2, 5),
                                              min_df=3, sublinear_tf=True, max_features=120_000)))
    return FeatureUnion(parts)
