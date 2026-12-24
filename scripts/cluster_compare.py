"""Phase 2b: compare KMeans and HDBSCAN, with and without language centering."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score

ROOT = Path(__file__).resolve().parents[1]


def load():
    df = pd.read_csv(ROOT / "data/processed/messages.csv", keep_default_na=False).set_index("id")
    z = np.load(ROOT / "data/processed/scam_embeddings.npz")
    df = df.loc[z["id"]].reset_index()
    return df, z["vec"]


def fit_rows(df):
    """Rows the groups are built from. Building them again with the real reported messages was tried
    and was not better (95 vs 97 of the same 112 unseen messages), so those are only placed."""
    return ((df.split == "train") & (df.source != "imc_real_india")).values


def centre(df, vec):
    """Remove each language's average (from train rows) so topics group, not languages."""
    out = vec.copy()
    for lang in df.language.unique():
        rows = (df.language == lang).values
        out[rows] -= vec[rows & fit_rows(df)].mean(0)
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def main():
    df, vec = load()
    tr = fit_rows(df)
    known = df.scam_type[tr].values
    k_ok = known != ""
    lang = df.language[tr].values
    rows = []
    for space, v in (("raw", vec), ("language-centred", centre(df, vec))):
        X = PCA(30, random_state=42).fit_transform(v[tr])
        runs = [("KMeans", f"k={k}", KMeans(k, n_init=20, random_state=42).fit_predict(X)) for k in range(8, 21, 2)]
        runs += [("HDBSCAN", f"min_size={m}, min_samples={s}",
                  HDBSCAN(min_cluster_size=m, min_samples=s, copy=True).fit_predict(X))
                 for m in (10, 15, 25) for s in (3, 8)]
        for method, setting, lab in runs:
            on = lab >= 0
            n = len(set(lab[on]))
            both = on & k_ok
            rows.append(dict(space=space, method=method, setting=setting, clusters=n,
                             unplaced_pct=round(100 * (1 - on.mean()), 1),
                             silhouette=round(float(silhouette_score(X[on], lab[on])), 3) if n > 1 else None,
                             type_match_nmi=round(normalized_mutual_info_score(known[both], lab[both]), 3) if n > 1 else None,
                             type_match_ari=round(adjusted_rand_score(known[k_ok], lab[k_ok]), 3),
                             language_nmi=round(normalized_mutual_info_score(lang[on], lab[on]), 3) if n > 1 else None))
    t = pd.DataFrame(rows)
    print(f"train scams: {tr.sum()}, with a known type: {k_ok.sum()}")
    print(t.to_string(index=False))
    (ROOT / "reports/cluster_compare.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
