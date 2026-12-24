"""Verdict on every message we have, with an older copy of the rules and with the rules now.
Usage: compare_rules.py OLD_FOLDER   (a folder with rules.py, checker.py and rules.yaml)"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
from joblib import Parallel, delayed

from compare_v4 import ROOT, sets


def verdicts(texts, old):
    from satark import checker
    if old:
        def load(name):
            spec = importlib.util.spec_from_file_location(f"satark.old_{name}", Path(old) / f"{name}.py")
            sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m
        rules, checker = load("rules"), load("checker")
        checker.Rules = lambda: rules.Rules(Path(old) / "rules.yaml")
    app = checker.Checker()
    return [(c.verdict, c.score, " ".join(f.id for f in c.flags)) for c in map(app.check, texts)]


if __name__ == "__main__":
    m = pd.read_csv(ROOT / "data/processed/messages_v4.csv", keep_default_na=False)
    parts = [sets(), m[m.split.isin(["train", "val"])].assign(test="train+val"), pd.read_csv(ROOT / "data/test/file_50.csv").assign(test="file_50")]
    d = pd.concat(parts, ignore_index=True)[["test", "text", "label"]]
    jobs = [(d.text[i:i + 700].tolist(), o) for o in (sys.argv[1], None) for i in range(0, len(d), 700)]
    res = sum(Parallel(4)(delayed(verdicts)(*j) for j in jobs), [])
    for w, part in (("old", res[:len(d)]), ("new", res[len(d):])):
        d[[w, w + "_score", w + "_flags"]] = part
    print(d.groupby(["test", "label"], sort=False).apply(lambda g: pd.Series(
        {f"{w}_{v}": (g[w] == v).sum() for w in ("old", "new") for v in ("scam", "suspicious", "safe")}), include_groups=False).to_string())
    c = d[d.old != d.new]
    print("changed verdicts", len(c))
    for r in c.sort_values(["label", "new"]).itertuples():
        print(f"{r.test} {r.label}: {r.old} {r.old_score} -> {r.new} {r.new_score} [{r.new_flags}] | {r.text[:230]!r}")
