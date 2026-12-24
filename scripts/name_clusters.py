"""Phase 2d: put names on clusters, check them on unseen rows, save types, draw the plot."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from sklearn.manifold import TSNE

from cluster_compare import ROOT
from cluster_final import run

INK, SOFT, GREY, BLUE = "#191919", "#666666", "#d9d9d9", "#257de0"
TITLES = {"digital_arrest": "Digital arrest", "kyc": "KYC / account block", "otp": "OTP / card theft",
          "job": "Job", "lottery": "Lottery / prize", "delivery": "Delivery", "loan": "Loan", "bill": "Bill",
          "other": "Other"}


def main():
    df, X = run()
    names = yaml.safe_load((ROOT / "config/clusters.yaml").read_text(encoding="utf-8"))
    for c, info in names.items():
        share = df[df.cluster == c].masked.str.contains(info["anchor"], case=False, regex=True).mean()
        if not share >= 0.6:
            raise SystemExit(f"Cluster {c} no longer looks like '{info['name']}' ({share:.0%}). Name the clusters again.")
    df["cluster_type"] = df.cluster.map(lambda c: names[c]["type"])
    result = {}
    for part, rows in (("train", df.split == "train"), ("unseen", df.split != "train")):
        g = df[rows & (df.scam_type != "")]
        result[part] = {"checked": len(g), "same_type": int((g.scam_type == g.cluster_type).sum())}
        result[part]["by_type"] = {t: f"{int((h.cluster_type == t).sum())}/{len(h)}" for t, h in g.groupby("scam_type")}
    # A type given by the source is trusted first; the cluster fills the gaps.
    df["final_type"] = df.scam_type.where(df.scam_type != "", df.cluster_type)
    df[["id", "cluster", "cluster_type", "final_type"]].to_csv(ROOT / "data/processed/scam_types.csv", index=False)
    result["final_types"] = df.final_type.value_counts().to_dict()
    result["type_by_language"] = {t: g.language.value_counts().to_dict() for t, g in df.groupby("final_type")}
    (ROOT / "reports/cluster_names.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=1))

    P = TSNE(2, perplexity=35, random_state=42, init="pca").fit_transform(X)
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    fig, axes = plt.subplots(3, 3, figsize=(12.8, 9.6), facecolor="white")
    for ax, (t, title) in zip(axes.flat, TITLES.items()):
        on = (df.cluster_type == t).values
        ax.scatter(*P[~on].T, s=9, c=GREY, linewidths=0)
        ax.scatter(*P[on].T, s=20, c=BLUE, edgecolors="white", linewidths=0.4)
        ax.set_title(title, loc="left", fontsize=15, color=INK, fontweight="bold", pad=16)
        ax.text(0, 1.015, f"{on.sum()} messages", transform=ax.transAxes, fontsize=11, color=SOFT)
        ax.set_xticks([]), ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#e6e6e6")
    fig.suptitle(f"{len(df):,} scam messages, grouped by meaning", x=0.03, y=0.985, ha="left", fontsize=21,
                 color=INK, fontweight="bold")
    fig.text(0.03, 0.925, "Each dot is one message. Close dots have a similar meaning. Blue shows one scam type in each box.",
             fontsize=12.5, color=SOFT)
    fig.text(0.03, 0.015, "KMeans with 16 groups, named by hand into 9 types. English, Hindi and Hinglish. 2D view: t-SNE.",
             fontsize=10.5, color=SOFT)
    fig.subplots_adjust(left=0.03, right=0.97, top=0.85, bottom=0.05, hspace=0.32, wspace=0.06)
    fig.savefig(ROOT / "reports/scam_clusters.png", dpi=150)


if __name__ == "__main__":
    main()
