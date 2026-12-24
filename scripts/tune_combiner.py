"""Pick the score split and cut-offs, then report the full system on `holdout`.

Half of the choice comes from `val`. The other half comes from val messages of a source
the classifier has never seen, because real messages will also be new to it.

Cost we minimise: Scam called Safe = 5, Safe called Scam = 5,
anything called Suspicious = 1, an ad called Scam = 2. Ads may be Safe or Suspicious.
"""
import json
import sys
from itertools import product
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from satark.classifier import Classifier  # noqa: E402
from satark.cleaner import clean  # noqa: E402
from satark.combiner import scam_type, unsure_reason  # noqa: E402
from satark.rules import Rules, strength  # noqa: E402
from train import fit, load  # noqa: E402


def decide(df, share, sus, scam):
    pts = np.rint(100 * (share * df.p + (1 - share) * df.r))
    pts = np.where(df.capped, np.minimum(pts, scam - 1), pts)  # same rules as the app
    pts = np.where(~df.capped & ~df.unsure, np.maximum(pts, df.least), pts)
    return np.where(pts >= scam, "scam", np.where((pts >= sus) | df.unsure | df.vague, "suspicious", "safe"))


def cost(label, v):
    label = np.asarray(label)
    return int((5 * ((label == "scam") & (v == "safe")) + 5 * ((label == "safe") & (v == "scam"))
                + ((label != "spam") & (v == "suspicious")) + 2 * ((label == "spam") & (v == "scam"))).sum())


SETTINGS = ROOT / "config/combiner.json"  # settings for the freshly trained models/*.joblib, packed by satark.release
SOURCES = ("ridham", "anmol", "mendeley", "imc_real_india")


def add_rules(df):
    """What the rules say about each message. Does not depend on the model."""
    rules, df = Rules(), df.copy()
    msgs = [clean(t) for t in df.text]
    flags = [rules.check(m) for m in msgs]
    df["r"] = [strength(f) for f in flags]
    df["capped"] = [rules.only_wording(m, f) for m, f in zip(msgs, flags)]
    df["least"] = [rules.least_score(m) for m in msgs]
    df["vague"] = [rules.never_safe(f) for f in flags]
    df["unsure"] = [unsure_reason(m.text) is not None for m in msgs]
    df["flags"] = flags
    return df


def unseen_val(full, va, fit_and_score):
    """Val rows of each source, scored by a model that never saw that source."""
    def one(src):
        part = va[va.source == src].copy()
        seen = full[(full.split == "train") & (full.source != src)]
        part["p"] = fit_and_score(seen, part)
        return part
    return pd.concat(joblib.Parallel(n_jobs=3)(joblib.delayed(one)(s) for s in SOURCES))


def choose(va, new):
    """Returns (share, suspicious_from, scam_from, cost) and the whole grid."""
    def both(a, lo, hi):
        return (cost(va.label, decide(va, a, lo, hi)) / len(va) + cost(new.label, decide(new, a, lo, hi)) / len(new)) / 2

    grid = [(round(both(a, lo, hi), 4), abs(a - 0.5), -hi, a, lo, hi)
            for a, lo, hi in product((0.3, 0.4, 0.5, 0.6, 0.7), range(15, 45, 5), range(45, 75, 5))]
    best = min(grid)
    return (*best[3:], best[0]), grid


def main():
    full = load()
    clf = Classifier(ROOT / "models")
    df = add_rules(full[full.split.isin(["val", "holdout"])])
    df["p"] = clf.model.predict_proba(df.masked)[:, 1]
    df["guess"] = clf.types.predict(df.masked)
    df["kind"] = [scam_type(g, f) for g, f in zip(df.guess, df.pop("flags"))]
    va, ho = df[df.split == "val"], df[df.split == "holdout"]
    cfg = json.loads((ROOT / "reports/classifier.json").read_text())["settings"]
    new = unseen_val(full, va, lambda seen, part: fit(seen, cfg["features"], cfg["C"], cfg["balance"]).predict_proba(part.masked)[:, 1])
    (share, sus, scam, least), grid = choose(va, new)
    SETTINGS.write_text(json.dumps(dict(classifier_share=share, suspicious_from=sus, scam_from=scam,
                                        chosen_on="val + val from unseen sources", mean_cost=least), indent=2))
    print("chosen", share, sus, scam, "cost", least)
    for a in (0.3, 0.4, 0.5, 0.6, 0.7):
        g = min(x for x in grid if x[3] == a)
        print("  share", a, "best", g[4:], "cost", g[0])
    print("unseen-source val:\n", pd.crosstab(new.label, decide(new, share, sus, scam)).to_string())

    v = pd.Series(decide(ho, share, sus, scam), index=ho.index)
    out = {"settings": dict(classifier_share=share, suspicious_from=sus, scam_from=scam)}
    order = ["scam", "suspicious", "safe"]
    for lang, g in [("all", ho)] + list(ho.groupby("language")):
        t = pd.crosstab(g.label, v[g.index]).reindex(columns=order, fill_value=0)
        out[lang] = {k: {c: int(t.loc[k, c]) for c in order} for k in t.index}
        print("\n", lang, "\n", t.to_string())
    s = df[df.scam == 1]
    out["type_correct"] = {sp: dict(model=int((g.guess == g.type).sum()), model_and_rules=int((g.kind == g.type).sum()), n=len(g))
                           for sp, g in s.groupby("split")}
    print("\ntype:", out["type_correct"])
    bad = ho[((ho.label == "scam") & (v == "safe")) | ((ho.label == "safe") & (v == "scam"))]
    for i, b in bad.iterrows():
        print(b.label, "->", v[i], round(b.p, 2), round(b.r, 2), b.masked[:110])
    (ROOT / "reports/full_system.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
