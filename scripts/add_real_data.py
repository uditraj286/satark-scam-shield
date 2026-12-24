"""Add real reported Indian messages, whose labels were read by hand, plus genuine-style service SMS.

About a third of the Indian messages labelled "scam" in the source are really bank, bill or
delivery alerts that people reported by mistake. So only rows in real_india_labels.tsv are used.
Old ids and splits never move. Test campaigns are taken first and their near copies are thrown away.
"""
import hashlib
import re

import pandas as pd

from build_data import GROUP, OUT, ROOT, clean, key, neighbours
from real_common import INDIA, groups, imc_hindi, join, prepare, shield

LABELS, LOCK = ROOT / "data/handmade/real_india_labels.tsv", ROOT / "data/handmade/real_test.sha256"
REAL, SYNTH = "imc_real_india", "scamshield_service"
COPIES = 2  # extra versions kept per scam campaign, train only
KINDS = {"bank_account": "kyc", "prize_lottery": "lottery", "delivery": "delivery", "job_task": "job",
         "loan_debt": "loan", "police_legal": "digital_arrest"}
WORDS = [("bill", r"बिजली|electricity|bijli"), ("lottery", r"lottery|इनाम|ईनाम|prize|winner|kbc|जीत|crore"),
         ("loan", r"loan|लोन"), ("job", r"\bjob|मुद्रा कमा|earn|joining|tower"), ("kyc", r"kyc|केवाईसी|केवर्डसी|केवदसी|pan ?card|\bsim\b"),
         ("digital_arrest", r"police|f i r")]
NAME = re.compile(r"\b(Dear|Hi|Hello|Attention|MR\.?|Notice:-)[ ,]+(?!(?:SBI|HDFC|ICICI|AXIS|KOTAK|PNB|BSNL|JIO|AIRTEL|VI|PAYTM|IDBI|YONO|"
                  r"USER|CUSTOMER|SIR|MADAM|CANARA|BANK|AMAZON|FLIPKART|IPAYTM|SIM|CONSUMER|MTNL|BOI|HSBC|LIC|A)\b)"
                  r"[A-Z][A-Z_]{3,}(?: [A-Z]{2,}){0,2}")


def kind(text, family):
    if family in KINDS:
        return KINDS[family]
    return next((k for k, w in WORDS if re.search(w, text, re.I)), "other")


def build():
    marks = pd.read_csv(LABELS, sep="\t")
    pool = pd.concat([shield(), imc_hindi().assign(family="")], ignore_index=True)
    pool["text"] = pool.text.astype(str).str.replace(NAME, r"\1 Customer", regex=True)
    hand = prepare(pool.merge(marks.rename(columns={"label": "hand"}), on="ref"))
    hand["label"] = hand.hand
    # Hindi rows: whole campaigns go to one side, half and half.
    hand["g"] = groups(hand.key.tolist())
    hin = hand[hand.part == "hindi"]
    turn = {g: i % 2 for i, g in enumerate(dict.fromkeys(hin.sort_values(["label", "g"]).g))}
    hand.loc[hin.index, "part"] = ["test" if turn[g] else "train" for g in hin.g]
    test = hand[hand.part == "test"].drop_duplicates("g")
    train = hand[(hand.part == "train") & ~hand.g.isin(set(test.g))].drop_duplicates("g")

    # More versions of campaigns we already read, only when almost the same text.
    rest = shield()
    rest = rest[(rest.source == "imc2025") & (rest.label == "scam") & rest.text.str.contains(INDIA) & ~rest.ref.isin(marks.ref)]
    rest = prepare(rest)
    scams = train[train.label == "scam"].reset_index(drop=True)
    near = neighbours(scams.key.tolist() + rest.key.tolist(), .85)
    n, got, count = len(scams), {}, {}
    for i, j, _ in near:
        if i < n <= j and j - n not in got and count.get(i, 0) < COPIES:
            got[j - n], count[i] = i, count.get(i, 0) + 1
    more = rest.iloc[list(got)].assign(label="scam", part="train")
    # Genuine-style service SMS written by AI. Kept to Indian wording.
    s = shield()
    s = s[(s.label == "safe") & s.source.isin(["synthetic_safe", "synthetic_v2", "written"]) & s.text.str.contains(INDIA)]
    s = prepare(s).assign(part="train")
    out = pd.concat([test, train, more, s.assign(real=False)], ignore_index=True)
    out["real_or_synthetic"] = ["synthetic" if x == False else "real" for x in out.real]  # noqa: E712
    out["source"] = out.real_or_synthetic.map({"real": REAL, "synthetic": SYNTH})
    out["scam_type"] = [kind(t, f) if l == "scam" else "" for t, f, l in zip(out.text, out.family, out.label)]
    return out


def lock_of(rows) -> str:
    return hashlib.sha256("\n".join(sorted(rows.label + "|" + rows.text)).encode()).hexdigest()


def main():
    old = pd.read_csv(OUT / "messages.csv", keep_default_na=False)
    old = old[~old.source.isin([REAL, SYNTH])].reset_index(drop=True)
    new = build()
    a, n, dropped = old.masked.map(key).tolist(), len(old), 0
    # How close two messages look depends a little on the whole collection, so repeat until nothing is left.
    while True:
        parts = new.part.values
        pairs = list(neighbours(a + new.key.tolist(), GROUP))
        # A test row must not be close to anything old; a train row must not be close to any old test or val row.
        bad = {j - n for i, j, _ in pairs if i < n <= j and (parts[j - n] == "test" or old.split[i] != "train")}
        bad |= {(j if parts[i - n] == "test" else i) - n for i, j, _ in pairs if i >= n and parts[i - n] != parts[j - n]}
        if not bad:
            break
        dropped += len(bad)
        new = new.drop(index=list(bad)).reset_index(drop=True)
    new["g"] = join(len(new), [(i - n, j - n) for i, j, _ in pairs if i >= n])
    # Every 8th group of the train part goes to val, so the cut-offs also see real messages.
    order = {g: i for i, g in enumerate(dict.fromkeys(new[new.part == "train"].sample(frac=1, random_state=5).g))}
    new["split"] = ["real_test" if p == "test" else "val" if order[g] % 8 == 0 else "train" for p, g in zip(new.part, new.g)]
    new["group_id"] = old.group_id.max() + 1 + new.g
    new["id"] = range(old.id.max() + 1, old.id.max() + 1 + len(new))
    now = lock_of(new[new.split == "real_test"])
    if not LOCK.exists():
        LOCK.write_text(now + "\n")
    elif LOCK.read_text().strip() != now:
        raise SystemExit("The locked real test changed. Nothing was saved.")
    both = pd.concat([old, new[old.columns]], ignore_index=True)
    both.to_csv(OUT / "messages.csv", index=False)
    print(len(old), "+", len(new), "=", len(both), "| dropped as too close:", dropped)
    print(pd.crosstab([new.source, new.split, new.language], new.label).to_string())
    print(new[new.label == "scam"].scam_type.value_counts().to_dict())


if __name__ == "__main__":
    main()
