"""Score whole-app releases on the locked real Indian test (reported SMS, labels read by hand).

Use: python scripts/real_test.py v1 v2 ...    Writes reports/real_test.json
"""
import json
import sys

import pandas as pd

from add_real_data import LOCK, ROOT, lock_of
from satark import checker, release

ORDER = ["scam", "suspicious", "safe"]


def rows():
    df = pd.read_csv(ROOT / "data/processed/messages.csv", keep_default_na=False)
    df = df[df.split == "real_test"].reset_index(drop=True)
    if lock_of(df) != LOCK.read_text().strip():
        raise SystemExit("The locked real test changed.")
    return df


def verdicts(name, texts):
    checker.active = lambda: release.RELEASES / name
    app = checker.Checker()
    return [app.check(t) for t in texts]


def main():
    df, out = rows(), {}
    for name in sys.argv[1:]:
        r = verdicts(name, df.text)
        df[name] = [x.verdict for x in r]
        t = pd.crosstab(df.label, df[name]).reindex(columns=ORDER, fill_value=0)
        out[name] = {k: {c: int(t.loc[k, c]) for c in ORDER} for k in t.index}
        g = df[df.language != "en"]
        t2 = pd.crosstab(g.label, g[name]).reindex(columns=ORDER, fill_value=0)
        out[name]["hindi_hinglish"] = {k: {c: int(t2.loc[k, c]) for c in ORDER} for k in t2.index}
        print(name, "\n", t.to_string(), "\n Hindi and Hinglish only\n", t2.to_string())
    (ROOT / "reports/real_test.json").write_text(json.dumps(out, indent=1))
    return df


if __name__ == "__main__":
    main()
