"""Phase 1: join the sources, fix labels, remove duplicates, split by group."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from satark.cleaner import clean  # noqa: E402

RAW, OUT = ROOT / "data/raw", ROOT / "data/processed"
DUP, GROUP, SEED = 0.90, 0.70, 42

HEAD2 = {"Fake KYC": "kyc", "Electricity Disconnection": "bill", "Courier Scam": "delivery",
         "Lottery / Prize": "lottery", "Telegram Job": "job", "Loan Scam": "loan",
         "OTP / Credential Theft": "otp"}
RIDHAM = {"fake_kyc": "kyc", "lottery": "lottery", "courier_customs": "delivery", "job_offer": "job",
          "electricity_bill": "bill", "loan_offer": "loan", "fake_bank_otp": "otp"}
# Only clear adverts from known Indian brands. Anything near a scam topic is left out.
AD = re.compile(r"airtel|wynk|\bvi\b|vi-|myvi|\bjio|smart ?point|style ?union|hellotune|pantaloons|vishal", re.I)
NOT_AD = re.compile(r"kyc|otp|aadhaar|\bpan\b|\bwon\b|prize|lottery|block|suspend|verify|part.?time|loan|police|"
                    r"advis|beware|trai\b|cert-in|missed call|e-?receipt", re.I)


# The call-script source repeats a few lines with different greetings in front.
OPENER = re.compile(r"^(?:ji namaskar|hello(?: ji| sir| ma'?am)?|namaste(?: ji| sir| ma'?am)?|ji haan suniye|"
                    r"dhyan se suniye|(?:sir|madam) ek minute(?: suniye)?|aap sun rahe hain na\??|"
                    r"[^.?!]{0,60}?bol rah[ai] hoon\.)[\s,.]*", re.I)
MAX_OPENERS = 3


def without_opener(text: str) -> str:
    while True:
        shorter = OPENER.sub("", text, count=1)
        if shorter == text or not shorter:
            return text
        text = shorter


def csv_rows(path: Path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        yield from csv.DictReader(f)


def load() -> pd.DataFrame:
    rows: list[dict] = []

    def add(text, label, source, kind, stype="", priority=1):
        rows.append(dict(text=" ".join(str(text).split()), label=label, scam_type=stype, source=source,
                         real_or_synthetic=kind, priority=priority))

    for line in open(RAW / "uci/x/SMSSpamCollection", encoding="utf-8"):
        label, text = line.rstrip("\n").split("\t", 1)
        add(text, {"ham": "safe", "spam": "spam"}[label], "uci", "real", priority=2)
    for r in csv_rows(RAW / "mendeley/x/Dataset_5971.csv"):
        label = {"ham": "safe", "spam": "spam", "smishing": "scam"}[r["LABEL"].strip().lower()]
        add(r["TEXT"], label, "mendeley", "real", priority=3)  # finer label than UCI, so it wins
    for r in csv_rows(RAW / "anmol/data.csv"):
        if r["language"] in ("English", "Hindi", "Hinglish"):
            add(r["text"], {"ham": "safe", "scam": "scam"}[r["label"]], "anmol", "synthetic")
    for r in csv_rows(RAW / "ridham/data.csv"):
        if r["language"] in ("en", "hi", "hinglish"):
            add(r["text"], r["label"], "ridham", "synthetic", RIDHAM.get(r["scam_type"], ""))
    for split in ("train", "val", "test"):
        for line in open(RAW / f"scamshield/{split}.jsonl", encoding="utf-8"):
            r = json.loads(line)
            src, scam = r["source_dataset"], int(r["is_scam"]) == 1
            intent = str(r["head2_scam_intent"])
            if src == "Synthetic_Tier_C":
                add(r["text"], "scam" if scam else "safe", "scamshield_synthetic", "synthetic",
                    HEAD2.get(intent, "other") if scam else "")
            elif src.startswith("ysangam/"):
                add(r["text"], "scam" if scam else "safe", "ysangam_calls", "synthetic")
    for r in csv_rows(RAW / "carnageiron/data.csv"):
        if r["label"] == "spam" and AD.search(r["text"]) and not NOT_AD.search(r["text"]):
            add(r["text"], "spam", "indian_telecom_ads", "real")
    for line in open(ROOT / "data/handmade/hard_safe.tsv", encoding="utf-8"):
        add(line.rstrip("\n").split("\t")[1], "safe", "satark_hard_safe", "synthetic", priority=4)
    for line in open(ROOT / "data/handmade/digital_arrest.tsv", encoding="utf-8"):
        add(line.rstrip("\n").split("\t")[1], "scam", "satark_digital_arrest", "synthetic", "digital_arrest", priority=4)
    return pd.DataFrame(rows)


def key(masked: str) -> str:
    text = re.sub(r"<[A-Z]+>|\d+", " ", masked).lower()
    return re.sub(r"[^a-z\u0900-\u097F]+", " ", text).strip()


def neighbours(keys: list[str], threshold: float):
    X = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2,
                        dtype=np.float32).fit_transform(keys)
    for s in range(0, X.shape[0], 1000):
        sim = (X[s:s + 1000] @ X.T).tocoo()
        for i, j, v in zip(sim.row + s, sim.col, sim.data):
            if i < j and v >= threshold:
                yield int(i), int(j), float(v)


def main() -> None:
    df = load()
    log = {"loaded": len(df), "loaded_by_source": df.source.value_counts().to_dict()}
    cleaned = [clean(t) for t in df.text]
    df["masked"], df["language"] = [c.masked for c in cleaned], [c.language for c in cleaned]
    df["key"] = df.masked.map(key)

    n = len(df)
    df = df[df.key.str.len() >= 8].copy()
    log["dropped_too_short"] = n - len(df)

    # Same words, different safe/scam labels: Mendeley's finer label wins inside
    # the UCI family. Any other clash is unclear, so every copy is removed.
    bad = []
    for k, g in df.groupby("key"):
        if g.label.nunique() > 1 and not set(g.source) <= {"uci", "mendeley"}:
            bad.append(k)
    n = len(df)
    df = df[~df.key.isin(bad)]
    log["dropped_label_clash"] = n - len(df)
    n = len(df)
    df = df.sort_values("priority", ascending=False, kind="stable").drop_duplicates("key").reset_index(drop=True)
    log["dropped_exact_after_masking"] = n - len(df)

    calls = df.source == "ysangam_calls"
    body = df.text.where(calls, "").map(without_opener)
    extra = calls & (df.groupby(body).cumcount() >= MAX_OPENERS)
    log["call_script_different_lines"] = int(body[calls].nunique())
    log["dropped_repeated_call_scripts"] = int(extra.sum())
    df = df[~extra].reset_index(drop=True)

    pairs = list(neighbours(df.key.tolist(), GROUP))
    drop: set[int] = set()
    near_clash = 0
    for i, j, v in sorted(pairs):
        if v >= DUP and i not in drop and j not in drop:
            if df.label[i] != df.label[j]:
                near_clash += 1      # keep both: small wording change, different meaning
            else:
                drop.add(j)
    parent = list(range(len(df)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, j, _ in pairs:
        parent[find(i)] = find(j)
    df["group_id"] = [find(i) for i in range(len(df))]
    df = df.drop(index=list(drop)).reset_index(drop=True)
    log |= {"dropped_near_duplicate": len(drop), "near_pairs_with_different_labels_kept": near_clash,
            "final": len(df), "groups": int(df.group_id.nunique()),
            "largest_group": int(df.group_id.value_counts().iloc[0])}

    strata = df.label + "_" + df.language
    df["split"] = "train"
    folds = list(StratifiedGroupKFold(10, shuffle=True, random_state=SEED).split(df, strata, df.group_id))
    df.loc[folds[0][1], "split"] = "val"
    df.loc[folds[1][1], "split"] = "holdout"
    assert df.groupby("group_id").split.nunique().max() == 1, "a group leaked across splits"

    df.insert(0, "id", range(len(df)))
    cols = ["id", "text", "masked", "label", "scam_type", "language", "source", "real_or_synthetic", "group_id", "split"]
    OUT.mkdir(parents=True, exist_ok=True)
    df[cols].to_csv(OUT / "messages.csv", index=False)
    log["by_language_label"] = {f"{a}/{b}": int(v) for (a, b), v in df.groupby(["language", "label"]).size().items()}
    log["by_source_label"] = {f"{a}/{b}": int(v) for (a, b), v in df.groupby(["source", "label"]).size().items()}
    log["by_split_label"] = {f"{a}/{b}": int(v) for (a, b), v in df.groupby(["split", "label"]).size().items()}
    log["by_kind_language"] = {f"{a}/{b}": int(v) for (a, b), v in df.groupby(["real_or_synthetic", "language"]).size().items()}
    log["scam_types_known"] = df[df.label == "scam"].scam_type.replace("", "unlabelled").value_counts().to_dict()
    (ROOT / "reports/data_counts.json").write_text(json.dumps(log, indent=2, ensure_ascii=False))
    print(json.dumps(log, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
