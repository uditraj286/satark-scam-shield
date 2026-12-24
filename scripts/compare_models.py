"""Old TF-IDF vs TF-IDF with the new data vs the fine-tuned transformer vs their average.

Cut-offs come from `val` only. Run after train.py and run_finetune.py.
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from run_finetune import RUNS, SOURCES, without
from train import ROOT, best_cutoff, fit, load, report


def main(old_model: str):
    df = load().set_index("id", drop=False)
    va, parts = df[df.split == "val"], {"holdout": df[df.split == "holdout"], "india": df[df.split == "india_test"]}
    cfg = json.loads((ROOT / "reports/classifier.json").read_text())["settings"]
    out = {}

    def row(name, test, y, p, cut):
        out.setdefault(test, {})[name] = report(y, p, cut)

    def lang(name, rows, p, cut):
        for k, g in rows.groupby("language"):
            row(name, f"holdout {k}", g.scam, p[(rows.language == k).values], cut)

    old, new = joblib.load(old_model), joblib.load(ROOT / "models/scam_classifier.joblib")
    prob = lambda m, rows: m["model"].predict_proba(rows.masked)[:, 1]  # noqa: E731
    runs = sorted((np.load(f) for f in RUNS.glob("lr*.npz")), key=lambda z: -float(z["score"]))
    best_lr = float(runs[0]["lr"])
    seeds = [z for z in runs if float(z["lr"]) == best_lr]
    tv = prob(new, va)
    for part, rows in parts.items():
        for name, m in (("TF-IDF old", old), ("TF-IDF new data", new)):
            cut = m["cutoff"] if m is old else best_cutoff(va.scam, tv)
            p = prob(m, rows)
            row(name, part, rows.scam, p, cut)
            if part == "holdout":
                lang(name, rows, p, cut)
        for z in seeds:
            tag = f"seed {int(z['seed'])}"
            assert (z["val_id"] == va.id.values).all() and (z[f"{part}_id"] == rows.id.values).all()
            p = z[f"{part}_p"]
            c1, c2 = best_cutoff(va.scam, z["val_p"]), best_cutoff(va.scam, (z["val_p"] + tv) / 2)
            row(f"Transformer {tag}", part, rows.scam, p, c1)
            avg = (p + prob(new, rows)) / 2
            row(f"Average {tag}", part, rows.scam, avg, c2)
            if part == "holdout" and z is seeds[0]:
                lang(f"Transformer {tag}", rows, p, c1), lang(f"Average {tag}", rows, avg, c2)
    before = df[df.source != "satark_india_pairs"]
    settings = (cfg["features"], cfg["C"], cfg["balance"])

    def hidden(src):
        a, b, h = without(df, src)
        z, m = np.load(RUNS / f"hide_{src}.npz"), fit(a, *settings)
        vt, ht = m.predict_proba(b.masked)[:, 1], m.predict_proba(h.masked)[:, 1]
        assert (z["hidden_id"] == h.id.values).all() and (z["val_id"] == b.id.values).all()
        c, d, _ = without(before, src)
        o = fit(c, "both", 30.0, "soft") if cfg["features"] == "both" else fit(c, *settings)
        return src, h.scam, {
            "TF-IDF old data": (o.predict_proba(h.masked)[:, 1], best_cutoff(d.scam, o.predict_proba(d.masked)[:, 1])),
            "TF-IDF new data": (ht, best_cutoff(b.scam, vt)),
            "Transformer": (z["hidden_p"], best_cutoff(b.scam, z["val_p"])),
            "Average": ((z["hidden_p"] + ht) / 2, best_cutoff(b.scam, (z["val_p"] + vt) / 2))}

    for src, y, models in joblib.Parallel(n_jobs=3)(joblib.delayed(hidden)(s) for s in SOURCES):
        for name, (p, cut) in models.items():
            row(name, f"never trained on {src}", y, p, cut)
    out["learning_rates"] = {f"{float(z['lr'])} seed {int(z['seed'])}": round(float(z["score"]), 4) for z in runs}
    (ROOT / "reports/model_compare.json").write_text(json.dumps(out, indent=1))
    for test, r in out.items():
        print("\n" + test)
        print(pd.DataFrame(r).T.to_string() if test != "learning_rates" else r)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(Path(ROOT) / "models/scam_classifier.joblib"))
