import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_test_set import COLUMNS, check  # noqa: E402

WORDS = "apple river stone cloud tiger lamp chair window garden pencil bottle rocket".split()


def good():
    rows, n = [], 0
    for lang in ("en", "hi", "hinglish"):
        for label in ("safe", "scam"):
            for _ in range(17):
                a, b, c = WORDS[n % 12], WORDS[n // 12 % 12], WORDS[(n * 5 + 3) % 12]
                rows.append([f"{a} {b} near {c} {lang} {label}", label, lang, "kyc" if label == "scam" else "", "AB"])
                n += 1
    return pd.DataFrame(rows, columns=COLUMNS)


def test_good_file_passes():
    assert check(good(), []) == []


def test_copy_of_training_message_is_caught():
    df = good()
    assert any("training message" in e for e in check(df, ["your parcel is held", "apple apple near pencil en safe"]))


def test_wrong_label_and_small_file_are_caught():
    df = good().head(5)
    df.loc[0, "label"] = "spam"
    text = " ".join(check(df, []))
    assert "Row 2: label" in text and "need at least 100" in text
