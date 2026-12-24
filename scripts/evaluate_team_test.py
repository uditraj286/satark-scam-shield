"""Score the classifier alone and the full system on the frozen, hand-written team test set."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from satark.checker import Checker  # noqa: E402
from satark.cleaner import clean  # noqa: E402
from train import report  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", type=Path, default=ROOT / "data/test/team_test.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "reports/team_test.json")
    a = ap.parse_args()
    lock = a.file.with_suffix(".lock.json")
    if not lock.exists():
        print("The team test set is not frozen yet. Run scripts/check_test_set.py --freeze first.")
        return 1
    if json.loads(lock.read_text())["sha256"] != hashlib.sha256(a.file.read_bytes()).hexdigest():
        print("ERROR: the test set changed after it was frozen.")
        return 1
    df = pd.read_csv(a.file, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    app = Checker()
    clf = app.classifier
    pred = [clf.predict(clean(t).masked) for t in df.text]
    p, y = pd.Series([x.probability for x in pred]), (df.label == "scam").astype(int)
    out = {"all": report(y, p, clf.cutoff)}
    for k, g in df.groupby("language"):
        out[k] = report(y[g.index], p[g.index], clf.cutoff)
    print("Classifier alone\n", pd.DataFrame(out).T.to_string())
    verdicts = pd.Series([app.check(t).verdict for t in df.text])
    full = {}
    for k, g in [("all", df)] + list(df.groupby("language")):
        t = pd.crosstab(g.label, verdicts[g.index]).reindex(columns=["scam", "suspicious", "safe"], fill_value=0)
        full[k] = {label: {c: int(n) for c, n in row.items()} for label, row in t.iterrows()}
        print("\nFull system,", k, "\n", t.to_string())
    out["full_system"] = full
    a.out.write_text(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
