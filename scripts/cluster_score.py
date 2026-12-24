"""How good are the scam groups? Everything here is counted on messages the groups were not built from.

1. How many groups: for each K, name every group by the most common known type among its train rows,
   then count how many `val` rows with a known type land in a group of that type.
2. The groups in use (16, named by hand in config/clusters.yaml): right type on each unseen part.
Writes reports/cluster_score.json. Usage: cluster_score.py"""
import json

import pandas as pd
import yaml
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from cluster_compare import ROOT, centre, fit_rows, load
from cluster_final import K, run


def main():
    df, vec = load()
    tr = fit_rows(df)
    v = centre(df, vec)
    X = PCA(30, random_state=42).fit(v[tr]).transform(v)
    known, out = (df.scam_type != "").values, {"by_k": {}}
    val = known & (df.split == "val").values
    for k in (8, 12, 16, 20, 24, 30):
        right = []
        for seed in range(10):  # one run depends on luck
            c = pd.Series(KMeans(k, n_init=5, random_state=seed).fit(X[tr]).predict(X))
            name = df.scam_type[tr & known].groupby(c[tr & known]).agg(lambda s: s.mode()[0])
            right.append((c.map(name) == df.scam_type).values[val].mean())
        out["by_k"][k] = {"val_mean": round(float(pd.Series(right).mean()), 3), "std": round(float(pd.Series(right).std()), 3), "rows": int(val.sum())}
    got, _ = run()
    names = yaml.safe_load((ROOT / "config/clusters.yaml").read_text(encoding="utf-8"))
    ok = got.cluster.map(lambda c: names[c]["type"]) == got.scam_type
    out["k_in_use"] = K
    part = known & ~tr
    out["in_use"] = {f"{s} / {src}": [int(g.sum()), len(g)] for (s, src), g in ok[part].groupby([got.split[part], got.source[part]])}
    out["in_use_by_type"] = {t: [int(g.sum()), len(g)] for t, g in ok[part & (got.split != "train")].groupby(got.scam_type)}
    (ROOT / "reports/cluster_score.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
