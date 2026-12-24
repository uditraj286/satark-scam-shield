"""Decide which model the website gets. The pass marks were fixed before any transformer
test result was seen (22 Dec 2026). The 40 India test messages are not used here.

A = TF-IDF on the new data, B = fine-tuned transformer, C = average of A and B.
B or C must pass every mark, or A stays.

Round 2 (written before any round 2 transformer result): the old marks are unchanged, IMC is a
fourth hidden source, and there is one more mark. Mark 4: on the locked real Indian test the new
app must call more scams Scam than live v2, with no more genuine messages called Scam and no more
scams called Safe. A itself replaces v2 only if it passes mark 4 and is not worse than v2 on
either dangerous mistake of the old test.
"""
import json

import joblib
import numpy as np
import pandas as pd

from run_finetune import RUNS, SOURCES, without
from train import ROOT, best_cutoff, fit, load
from real_test import rows as real_rows
from satark import release
from satark.classifier import Classifier
from satark.combiner import Settings
from tune_combiner import add_rules, choose, decide

MIN_GAIN, MAX_LOSS_ONE_SOURCE = 2.0, 5.0            # points of error on unseen sources
LIVE = "v2"
MAX_SECONDS, MAX_RAM_GB, MAX_START = 0.2, 1.5, 15   # on the CPU


def error(y, hit):
    """Half missed scams %, half false alarms %."""
    y, hit = np.asarray(y) == 1, np.asarray(hit)
    return 50 * ((~hit[y]).mean() + hit[~y].mean())


def main():
    full = load()
    cfg = json.loads((ROOT / "reports/classifier.json").read_text())["settings"]
    cfg = (cfg["features"], cfg["C"], cfg["balance"])
    out = {"marks": dict(min_gain=MIN_GAIN, max_loss_one_source=MAX_LOSS_ONE_SOURCE, max_seconds=MAX_SECONDS,
                         max_ram_gb=MAX_RAM_GB, max_start_seconds=MAX_START)}

    # Mark 1: a whole source is hidden from training.
    def hidden(src):
        a, b, h = without(full, src)
        z, m = np.load(RUNS / f"hide_{src}.npz"), fit(a, *cfg)
        assert (z["hidden_id"] == h.id.values).all() and (z["val_id"] == b.id.values).all()
        v, t = m.predict_proba(b.masked)[:, 1], m.predict_proba(h.masked)[:, 1]
        p = {"A": (v, t), "B": (z["val_p"], z["hidden_p"]), "C": ((v + z["val_p"]) / 2, (t + z["hidden_p"]) / 2)}
        return src, h, {k: (x, x >= best_cutoff(b.scam, w)) for k, (w, x) in p.items()}

    hid = {s: (h, r) for s, h, r in joblib.Parallel(n_jobs=3)(joblib.delayed(hidden)(s) for s in SOURCES)}
    err = pd.DataFrame({s: {k: error(h.scam, r[k][1]) for k in "ABC"} for s, (h, r) in hid.items()})
    out["unseen_source_error"] = err.round(2).to_dict("index")
    rng, gains = np.random.default_rng(0), {"B": [], "C": []}
    for _ in range(1000):
        g = {"B": [], "C": []}
        for h, r in hid.values():
            i = rng.integers(0, len(h), len(h))
            y = h.scam.values[i]
            base = error(y, r["A"][1][i])
            for k in g:
                g[k].append(base - error(y, r[k][1][i]))
        for k in g:
            gains[k].append(np.mean(g[k]))

    # Marks 2 and 3: the whole app (rules + model + its own tuned settings) on the old test.
    df = add_rules(full[full.split.isin(["val", "holdout"])]).drop(columns="flags")
    va, ho = df[df.split == "val"], df[df.split == "holdout"]
    trained = joblib.load(ROOT / "models/scam_classifier.joblib")["model"]
    av, ah = (trained.predict_proba(x.masked)[:, 1] for x in (va, ho))

    real = add_rules(real_rows()).drop(columns="flags")
    ar = trained.predict_proba(real.masked)[:, 1]

    def table(d, p, share, sus, scam):
        v, lab = decide(d.assign(p=p), share, sus, scam), d.label.values
        return dict(scam_called_safe=int(((lab == "scam") & (v == "safe")).sum()), safe_called_scam=int(((lab == "safe") & (v == "scam")).sum()),
                    scam_called_scam=int(((lab == "scam") & (v == "scam")).sum()), safe_called_safe=int(((lab == "safe") & (v == "safe")).sum()))

    live, ls = Classifier(release.RELEASES / LIVE), Settings.load(release.RELEASES / LIVE)
    old = {k: table(d, live.model.predict_proba(d.masked)[:, 1], ls.classifier_share, ls.suspicious_from, ls.scam_from)
           for k, d in (("old_test", ho), ("real_test", real))}
    out["live_" + LIVE] = old

    def app(pv, ph, pr, key):
        rows = []
        for s, (h, r) in hid.items():
            x = pd.Series(r[key][0], index=h.id.values)
            part = va[va.source == s]
            rows.append(part.assign(p=x[part.id].values))
        (share, sus, scam, least), _ = choose(va.assign(p=pv), pd.concat(rows))
        r, was = table(real, pr, share, sus, scam), old["real_test"]
        return dict(settings=[share, sus, scam], val_cost=least, **table(ho, ph, share, sus, scam), real_test=r,
                    mark4_real=r["scam_called_scam"] > was["scam_called_scam"] and all(r[m] <= was[m] for m in ("safe_called_scam", "scam_called_safe")))

    runs = sorted((np.load(f) for f in RUNS.glob("lr*.npz")), key=lambda z: -float(z["score"]))
    lr = max((float(z["score"]), float(z["lr"])) for z in runs if int(z["seed"]) == 0)[1]
    seeds = [z for z in runs if float(z["lr"]) == lr]
    out["learning_rate"], out["app"] = lr, {"A": app(av, ah, ar, "A")}
    for z in seeds:
        assert (z["val_id"] == va.id.values).all() and (z["holdout_id"] == ho.id.values).all() and (z["real_id"] == real.id.values).all()
        n = int(z["seed"])
        out["app"][f"B seed {n}"] = app(z["val_p"], z["holdout_p"], z["real_p"], "B")
        out["app"][f"C seed {n}"] = app((av + z["val_p"]) / 2, (ah + z["holdout_p"]) / 2, (ar + z["real_p"]) / 2, "C")
    a = out["app"]["A"]
    out["result"] = {"A": dict(replaces_live=a["mark4_real"] and all(a[m] <= old["old_test"][m] for m in ("scam_called_safe", "safe_called_scam")))}
    for k in "BC":
        good = {int(z["seed"]): all(out["app"][f"{k} seed {int(z['seed'])}"][m] <= a[m] for m in ("scam_called_safe", "safe_called_scam")) for z in seeds}
        ship = int(seeds[0]["seed"])  # best val score
        out["result"][k] = dict(
            gain=round(float((err.loc["A"] - err.loc[k]).mean()), 2), gain_95=np.percentile(gains[k], [2.5, 97.5]).round(2).tolist(),
            mark1_unseen=bool((err.loc["A"] - err.loc[k]).mean() >= MIN_GAIN and (err.loc[k] - err.loc["A"]).max() <= MAX_LOSS_ONE_SOURCE),
            ship_seed=ship, mark2_old_test=good[ship], mark3_two_seeds=sum(good.values()) >= 2,
            mark4_real=out["app"][f"{k} seed {ship}"]["mark4_real"])
    (ROOT / "reports/choose_model.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
