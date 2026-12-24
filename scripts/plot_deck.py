"""The scam group map for the slides: wide, one colour. Usage: plot_deck.py OUT.png"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from sklearn.manifold import TSNE

from cluster_compare import ROOT
from cluster_final import run
from name_clusters import TITLES

df, X = run()
names = yaml.safe_load((ROOT / "config/clusters.yaml").read_text(encoding="utf-8"))
kind = df.cluster.map(lambda c: names[c]["type"])
P = TSNE(2, perplexity=35, random_state=42, init="pca").fit_transform(X)
plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
fig, axes = plt.subplots(2, 5, figsize=(15.4, 6.1), facecolor="white")
order = sorted(TITLES, key=lambda t: (t == "other", -(kind == t).sum()))
for ax, t in zip(axes.flat, order):
    on = (kind == t).values
    ax.scatter(*P[~on].T, s=5, c="#d5d5d5", linewidths=0)
    ax.scatter(*P[on].T, s=11, c="#138808", linewidths=0)
    ax.set(xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_color("#d5d5d5")
    ax.set_title(f"{TITLES[t]}: {on.sum()}", loc="left", fontsize=17, color="#212121")
ax = axes.flat[-1]
ax.axis("off")
ax.text(0.02, .5, f"{len(df):,} scams\n16 groups\n9 types", fontsize=22, color="#212121", va="center", linespacing=1.5)
fig.tight_layout(h_pad=1.4, w_pad=.8)
fig.savefig(sys.argv[1], dpi=150)
print(len(df), {t: int((kind == t).sum()) for t in order})
