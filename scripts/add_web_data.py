"""Add about 1,000 web messages (v4 try): real reported SMS read by hand, plus a few openly licensed Hinglish sets.

Real rows use only the labels in web_real_labels.tsv. The source's own labels are not trusted.
Every 6th real campaign is locked away as `web_test` before any training.
Template-made sets are capped per template. Old ids and splits never move.
Writes messages_v4.csv; messages.csv stays the data of the live v3.
"""
import json
import re

import pandas as pd

from add_real_data import NAME, kind, lock_of
from build_data import GROUP, OUT, RAW, ROOT, clean, key, neighbours
from real_common import join, prepare, shield

LABELS, LOCK = ROOT / "data/handmade/web_real_labels.tsv", ROOT / "data/handmade/web_test.sha256"
REAL, PER_TEMPLATE = "web_real_reports", 4
SOURCES = [REAL, "web_hinglish", "web_roman_urdu", "web_bank_alerts"]
FOREIGN = re.compile(r"\b(?:AED|ETB|NPR|USD|EUR|THB|GBP|Schwab|Citi Alert|Discover)\b|[฿$]")


def real():
    marks = pd.read_csv(LABELS, sep="\t")
    df = shield().merge(marks.rename(columns={"label": "hand"}), on="ref")
    df["text"] = df.text.astype(str).str.replace(NAME, r"\1 Customer", regex=True)
    df["family"] = df.family.fillna("")
    return df.assign(label=df.hand, source=REAL)[["text", "label", "source", "family"]]


def hinglish():
    d = pd.DataFrame(json.loads((RAW / "bolewara/rows.json").read_text())["rows"])
    d = d[~d.text.str.contains("phishing link|official-looking")]  # these give the answer away
    return d.assign(label=d.label.map({1: "scam", 0: "safe"}), source="web_hinglish", family="")[["text", "label", "source", "family"]]


def roman_urdu():
    d = pd.read_csv(RAW / "roman_urdu/ru.csv").dropna(subset=["Raw_text"])
    d = d.sample(frac=1, random_state=4).groupby("Source_Type").head(PER_TEMPLATE)
    return pd.DataFrame(dict(text=d.Raw_text, label=d.Labels.map({1: "scam", 0: "safe"}), source="web_roman_urdu", family=""))


def bank_alerts():
    rows = []
    for line in open(RAW / "finndot/train.jsonl"):
        d = json.loads(line)
        m = d["task"] == "sms" and re.search(r'sent by "[^"]*":\s*"(.*?)"\s*\n\s*Return ONLY', d["messages"][1]["content"], re.S)
        if m and not FOREIGN.search(m[1]) and "promo" not in d["template_id"]:
            rows.append((m[1], d["template_id"]))
    d = pd.DataFrame(rows, columns=["text", "t"]).drop_duplicates("text").sample(frac=1, random_state=4)
    d = d.groupby("t", sort=True).head(PER_TEMPLATE)
    return d.assign(label="safe", source="web_bank_alerts", family="")[["text", "label", "source", "family"]]


def main():
    old = pd.read_csv(OUT / "messages.csv", keep_default_na=False)
    old = old[~old.source.isin(SOURCES)].reset_index(drop=True)
    new = prepare(pd.concat([real(), hinglish(), roman_urdu(), bank_alerts()], ignore_index=True))
    kept = [pd.read_csv(ROOT / f"data/test/{f}.csv").text for f in ("user_100", "file_200")]
    guard = [key(clean(t).masked) for t in pd.concat(kept)]
    a = old.masked.map(key).tolist() + guard
    n, locked = len(a), (old.split != "train").tolist() + [True] * len(guard)
    # The Hinglish set also carries thousands of old UCI chats we already have. Keep only what is new.
    again = {j - n for i, j, _ in neighbours(a + new.key.tolist(), GROUP) if i < n <= j}
    new = new.drop(index=[j for j in again if new.source[j] != REAL]).reset_index(drop=True)
    first = list(neighbours(new.key.tolist(), GROUP))
    new["g"] = join(len(new), [(i, j) for i, j, _ in first])
    order = {g: i for i, g in enumerate(dict.fromkeys(new[new.source == REAL].sample(frac=1, random_state=6).g))}
    new["part"] = ["test" if order.get(g, 1) % 6 == 0 else "train" for g in new.g]
    new = pd.concat([new[new.part == "train"], new[(new.part == "test") & (new.source == REAL)].drop_duplicates("g")], ignore_index=True)
    dropped = 0
    while True:
        parts = new.part.values
        pairs = list(neighbours(a + new.key.tolist(), GROUP))
        bad = {j - n for i, j, _ in pairs if i < n <= j and (parts[j - n] == "test" or locked[i])}
        bad |= {(j if parts[i - n] == "test" else i) - n for i, j, _ in pairs if i >= n and parts[i - n] != parts[j - n]}
        if not bad:
            break
        dropped += len(bad)
        new = new.drop(index=list(bad)).reset_index(drop=True)
    new["g"] = join(len(new), [(i - n, j - n) for i, j, _ in pairs if i >= n])
    # A group that is close to an old train message must stay in train.
    near_old = {new.g[j - n] for i, j, _ in pairs if i < n <= j}
    order = {g: i for i, g in enumerate(dict.fromkeys(new[new.part == "train"].sample(frac=1, random_state=5).g))}
    new["split"] = ["web_test" if p == "test" else "val" if order[g] % 8 == 0 and g not in near_old else "train"
                    for p, g in zip(new.part, new.g)]
    new["real_or_synthetic"] = ["real" if s == REAL else "synthetic" for s in new.source]
    new["scam_type"] = [kind(t, f) if l == "scam" else "" for t, f, l in zip(new.text, new.family, new.label)]
    new["group_id"] = old.group_id.max() + 1 + new.g
    new["id"] = range(old.id.max() + 1, old.id.max() + 1 + len(new))
    now = lock_of(new[new.split == "web_test"])
    if not LOCK.exists():
        LOCK.write_text(now + "\n")
    elif LOCK.read_text().strip() != now:
        raise SystemExit("The locked web test changed. Nothing was saved.")
    both = pd.concat([old, new[old.columns]], ignore_index=True)
    both.to_csv(OUT / "messages_v4.csv", index=False)
    print(len(old), "+", len(new), "=", len(both), "| dropped as too close:", dropped)
    print(pd.crosstab([new.source, new.split], new.label).to_string())
    print(new.language.value_counts().to_dict(), new.real_or_synthetic.value_counts().to_dict())


if __name__ == "__main__":
    main()
