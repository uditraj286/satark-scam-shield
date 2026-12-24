"""Phase 3: train the scam classifier and the scam-type model.

Settings and the cut-off are chosen on `val`. `holdout` is only used at the end.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from satark.features import make_features  # noqa: E402


def load() -> pd.DataFrame:
    df = pd.read_csv(ROOT / "data/processed" / os.environ.get("SATARK_DATA", "messages.csv"), keep_default_na=False)
    df["scam"] = (df.label == "scam").astype(int)
    types = pd.read_csv(ROOT / "data/processed/scam_types.csv").set_index("id").final_type
    df["type"] = df.id.map(types).fillna("")
    return df


def weights(df: pd.DataFrame, balance: str) -> np.ndarray:
    """Give small groups more weight, so English chats do not drown Hindi."""
    group = df.scam.astype(str) if balance == "label" else df.scam.astype(str) + df.language
    n = group.map(group.value_counts())
    w = 1 / np.sqrt(n) if balance == "soft" else 1 / n
    return (w / w.mean()).values


def fit(df, kind="both", C=10.0, balance="language"):
    model = Pipeline([("features", make_features(kind)),
                      ("model", LogisticRegression(alpha=1 / C, max_iter=2000))])
    return model.fit(df.masked, df.scam, model__sample_weight=weights(df, balance))


def best_cutoff(y, p) -> float:
    prec, rec, cut = precision_recall_curve(y, p)
    f1 = 2 * prec * rec / np.maximum(prec + rec, 1e-9)
    return float(cut[int(np.argmax(f1[:-1]))])


def report(y, p, cut) -> dict:
    y, hit = np.asarray(y), np.asarray(p) >= cut
    tp, fp = int((hit & (y == 1)).sum()), int((hit & (y == 0)).sum())
    fn, tn = int((~hit & (y == 1)).sum()), int((~hit & (y == 0)).sum())
    return dict(scam_caught=tp, scam_missed=fn, false_alarms=fp, safe_passed=tn,
                precision=round(tp / (tp + fp), 3) if tp + fp else None,
                recall=round(tp / (tp + fn), 3) if tp + fn else None,
                false_alarm_rate=round(fp / (fp + tn), 3) if fp + tn else None)


def main():
    df = load()
    tr, va, ho = (df[df.split == s] for s in ("train", "val", "holdout"))

    def score(cfg):
        kind, C, balance = cfg
        p = fit(tr, *cfg).predict_proba(va.masked)[:, 1]
        cut = best_cutoff(va.scam, p)
        langs = [average_precision_score(g.scam, p[(va.language == k).values]) for k, g in va.groupby("language")]
        return dict(features=kind, C=C, balance=balance, cutoff=round(cut, 3),
                    val_f1=round(f1_score(va.scam, p >= cut), 4),
                    val_ap=round(average_precision_score(va.scam, p), 4), mean_language_ap=round(float(np.mean(langs)), 4))

    grid = [(k, C, b) for k in ("word", "char", "both") for C in (3.0, 30.0) for b in ("label", "soft", "language")]
    rows = joblib.Parallel(n_jobs=4)(joblib.delayed(score)(c) for c in grid)
    table = pd.DataFrame(rows).sort_values(["mean_language_ap", "val_f1"], ascending=False)
    print(table.to_string(index=False))
    best = table.iloc[0]
    cfg = (best.features, float(best.C), best.balance)
    model = fit(tr, *cfg)
    cut = best_cutoff(va.scam, model.predict_proba(va.masked)[:, 1])
    p = model.predict_proba(ho.masked)[:, 1]

    out = dict(settings=dict(features=cfg[0], C=cfg[1], balance=cfg[2], cutoff=round(cut, 4)),
               compared=rows, holdout={"all": report(ho.scam, p, cut)})
    for col in ("language", "source"):
        for k, g in ho.groupby(col):
            out["holdout"][k] = report(g.scam, p[(ho[col] == k).values], cut)
    ads = (ho.label == "spam").values
    out["ads_flagged_as_scam"] = f"{int((p[ads] >= cut).sum())}/{int(ads.sum())}"
    print("\nchosen", out["settings"])
    print(pd.DataFrame(out["holdout"]).T.to_string())
    print("ads flagged as scam:", out["ads_flagged_as_scam"])

    # Harder test: hide one whole source from training, then test on it.
    def unseen(src):
        g = df[df.source == src]
        rest = df[(df.source != src) & ~df.group_id.isin(set(g.group_id))]
        m = fit(rest[rest.split == "train"], *cfg)
        v = rest[rest.split == "val"]
        c = best_cutoff(v.scam, m.predict_proba(v.masked)[:, 1])
        q = m.predict_proba(g.masked)[:, 1]
        res = {"all": report(g.scam, q, c)}
        res |= {k: report(h.scam, q[(g.language == k).values], c) for k, h in g.groupby("language")}
        return src, res

    out["unseen_source"] = dict(joblib.Parallel(n_jobs=3)(joblib.delayed(unseen)(s) for s in ("ridham", "anmol", "mendeley", "imc_real_india")))
    for s, r in out["unseen_source"].items():
        print(f"\nnever trained on {s}:\n", pd.DataFrame(r).T.to_string())

    scams = tr[(tr.scam == 1) & (tr.type != "")]  # web messages have no checked type yet
    types = Pipeline([("features", make_features("both")),
                      ("model", LogisticRegression(alpha=0.1, max_iter=2000, class_weight="balanced"))]).fit(scams.masked, scams.type)
    hs = ho[ho.scam == 1]
    guess = types.predict(hs.masked)
    out["scam_type"] = dict(correct=int((guess == hs.type).sum()), checked=len(hs),
                            by_type={t: f"{int((guess[(hs.type == t).values] == t).sum())}/{len(g)}" for t, g in hs.groupby("type")})
    print("\nscam type:", out["scam_type"])

    joblib.dump(dict(model=model, cutoff=cut), ROOT / "models/scam_classifier.joblib", compress=3)
    joblib.dump(types, ROOT / "models/scam_type.joblib", compress=3)
    (ROOT / "reports/classifier.json").write_text(json.dumps(out, indent=2))
    ho.assign(p=p).loc[(p >= cut) != (ho.scam == 1), ["label", "language", "source", "p", "masked"]].to_csv(
        ROOT / "data/processed/holdout_mistakes.csv", index=False)


if __name__ == "__main__":
    main()
