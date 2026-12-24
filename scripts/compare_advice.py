"""Every message we have: verdict without and with the safety-advice step. Usage: compare_advice.py"""
import pandas as pd
from joblib import Parallel, delayed

from compare_v4 import ROOT, sets
from satark.checker import Checker


def both(texts):
    app = Checker()
    new = [app.check(t) for t in texts]
    app._points_without_advice = lambda msg: 100
    old = [app.check(t) for t in texts]
    return [(o.verdict, o.score, n.verdict, n.score) for o, n in zip(old, new)]


if __name__ == "__main__":
    m = pd.read_csv(ROOT / "data/processed/messages_v4.csv", keep_default_na=False)
    m = m[m.split.isin(["train", "val"])]
    parts = [sets(), m.assign(test="train+val"), pd.read_csv(ROOT / "data/test/file_50.csv").assign(test="file_50")]
    d = pd.concat(parts, ignore_index=True)[["test", "text", "label"]]
    d[["old", "old_score", "new", "new_score"]] = sum(Parallel(4)(delayed(both)(d.text[i:i + 700].tolist()) for i in range(0, len(d), 700)), [])
    print(d.groupby(["test", "label"], sort=False).apply(lambda g: pd.Series(
        {f"{w}_{v}": (g[w] == v).sum() for w in ("old", "new") for v in ("scam", "suspicious", "safe")}), include_groups=False).to_string())
    print("score went up:", (d.new_score > d.old_score).sum())
    c = d[d.old != d.new]
    print("changed verdicts", len(c))
    for r in c.sort_values("label").itertuples():
        print(f"{r.test} {r.label}: {r.old} {r.old_score} -> {r.new} {r.new_score} | {r.text[:200]!r}")
