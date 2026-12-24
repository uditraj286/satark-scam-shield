"""Is the retrained candidate better than the live v3? Whole app, same rules, on tests neither model trained on.

The rule, written before any v4 result was seen. v4 goes live only if ALL hold:
 1. Locked web test: fewer dangerous mistakes (scam called Safe + genuine called Scam) than v3.
 2. Old holdout, India test and locked real test: neither dangerous mistake grows by more than 1 on any
    of them, and the total over the three does not grow.
 3. The user's 100 and the 200-item file: total dangerous mistakes do not grow.
Use: python scripts/compare_v4.py NAME=releasefolder NAME=releasefolder
"""
import json
import sys

import pandas as pd
from joblib import Parallel, delayed

from add_real_data import ROOT, lock_of
from add_web_data import LOCK
from satark import checker

ORDER = ["scam", "suspicious", "safe"]


def sets():
    df = pd.read_csv(ROOT / "data/processed/messages_v4.csv", keep_default_na=False)
    if lock_of(df[df.split == "web_test"]) != LOCK.read_text().strip():
        raise SystemExit("The locked web test changed.")
    parts = [df[df.split == s].assign(test=s) for s in ("web_test", "holdout", "india_test", "real_test")]
    parts += [pd.read_csv(ROOT / f"data/test/{f}.csv").assign(test=f) for f in ("user_100", "file_200")]
    return pd.concat(parts, ignore_index=True)[["test", "text", "label"]]


def verdicts(folder, texts):
    from pathlib import Path
    checker.active = lambda: Path(folder)
    app = checker.Checker()
    return [app.check(t).verdict for t in texts]


def main():
    df, out = sets(), {}
    names = dict(a.split("=") for a in sys.argv[1:])
    chunks = [(n, f, df.text[i::2]) for n, f in names.items() for i in range(2)]
    for (n, _, part), v in zip(chunks, Parallel(4)(delayed(verdicts)(f, t.tolist()) for _, f, t in chunks)):
        df.loc[part.index, n] = v
    for t, g in df.groupby("test", sort=False):
        for n in names:
            tab = pd.crosstab(g.label, g[n]).reindex(columns=ORDER, fill_value=0)
            out.setdefault(t, {})[n] = {k: tab.loc[k].astype(int).tolist() for k in tab.index}
            print(f"{t:11} {n:3}", {k: v for k, v in out[t][n].items()}, "(Scam, Suspicious, Safe)")
    (ROOT / "reports/compare_v4.json").write_text(json.dumps(out, indent=1))
    df.to_csv(ROOT / "data/processed/compare_v4.csv", index=False)


if __name__ == "__main__":
    main()
