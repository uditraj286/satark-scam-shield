"""Check the hand-written test set, and lock it with --freeze."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from build_data import key  # noqa: E402
from satark.cleaner import clean  # noqa: E402

COLUMNS = ["text", "label", "language", "scam_type", "writer"]
TYPES = {"kyc", "otp", "job", "lottery", "delivery", "digital_arrest", "loan", "bill", "other"}
LANGS = ("en", "hi", "hinglish")


def check(df: pd.DataFrame, train_keys: list[str]) -> list[str]:
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        return [f"Missing columns: {', '.join(missing)}"]
    errors = []
    for n, r in enumerate(df.itertuples(index=False), start=2):
        if not r.text.strip():
            errors.append(f"Row {n}: text is empty")
        if r.label not in ("safe", "scam"):
            errors.append(f"Row {n}: label must be safe or scam")
        if r.language not in LANGS:
            errors.append(f"Row {n}: language must be en, hi or hinglish")
        if r.label == "scam" and r.scam_type not in TYPES:
            errors.append(f"Row {n}: scam_type is not one of the 9 types")
        if r.label == "safe" and r.scam_type:
            errors.append(f"Row {n}: a safe message must have an empty scam_type")
        if not r.writer.strip():
            errors.append(f"Row {n}: writer initials are missing")
    if len(df) < 100:
        errors.append(f"Only {len(df)} messages, need at least 100")
    counts = Counter(zip(df.language, df.label))
    for lang in LANGS:
        for label in ("safe", "scam"):
            if counts[lang, label] < 15:
                errors.append(f"{lang}/{label}: {counts[lang, label]} messages, need at least 15")
    if len(df) and not 0.45 <= (df.label == "scam").mean() <= 0.55:
        errors.append("Scam and safe are not close to half and half")
    keys = [key(clean(t).masked) for t in df.text]
    for k, c in Counter(keys).items():
        if k and c > 1:
            errors.append(f"Rows {[i + 2 for i, x in enumerate(keys) if x == k]} are the same message")
    if any(keys) and train_keys:
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit(train_keys + keys)
        best = (vec.transform(keys) @ vec.transform(train_keys).T).max(axis=1).toarray().ravel()
        errors += [f"Row {i + 2}: almost the same as a training message ({s:.2f})"
                   for i, s in enumerate(best) if s >= 0.80]
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, default=ROOT / "data/test/team_test.csv")
    ap.add_argument("--freeze", action="store_true")
    args = ap.parse_args()
    lock = args.file.with_suffix(".lock.json")
    digest = hashlib.sha256(args.file.read_bytes()).hexdigest()
    if lock.exists():
        same = json.loads(lock.read_text())["sha256"] == digest
        print("Frozen test set is unchanged." if same else "ERROR: the test set changed after it was frozen!")
        return 0 if same else 1
    df = pd.read_csv(args.file, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    train = pd.read_csv(ROOT / "data/processed/messages.csv", usecols=["masked"], keep_default_na=False)
    errors = check(df, train.masked.map(key).tolist())
    print(f"{len(df)} messages checked.")
    for e in errors:
        print(" -", e)
    if errors:
        return 1
    print("All checks passed.")
    if args.freeze:
        lock.write_text(json.dumps({"sha256": digest, "messages": len(df)}, indent=2))
        print("Test set is now frozen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
