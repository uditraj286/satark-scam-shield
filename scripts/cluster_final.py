"""Phase 2c: final KMeans clusters. Fit on train rows, then place val/holdout rows."""
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from cluster_compare import ROOT, centre, fit_rows, load

K = 16


def run():
    df, vec = load()
    tr = fit_rows(df)
    v = centre(df, vec)
    pca = PCA(30, random_state=42).fit(v[tr])
    X = pca.transform(v)
    km = KMeans(K, n_init=20, random_state=42).fit(X[tr])
    df["cluster"] = km.predict(X)
    df["distance"] = km.transform(X).min(1)
    return df, X


if __name__ == "__main__":
    df, _ = run()
    df[["id", "cluster", "distance"]].to_csv(Path(ROOT) / "data/processed/scam_clusters.csv", index=False)
    for c, g in df.groupby("cluster"):
        known = g[g.scam_type != ""].scam_type.value_counts().to_dict()
        print(f"\n## {c}: {len(g)} | {g.language.value_counts().to_dict()} | {g.source.value_counts().to_dict()}\n   known: {known}")
        near = g.sort_values("distance")
        for t in list(near.masked.head(4)) + list(g.sample(min(6, len(g)), random_state=1).masked):
            print("  -", t[:125])
