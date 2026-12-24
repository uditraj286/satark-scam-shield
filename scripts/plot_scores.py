"""Two result pictures from the saved reports: model v1 to v3, and the scam groups. Usage: plot_scores.py OUTFOLDER"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R, OUT = Path(__file__).resolve().parents[1] / "reports", Path(sys.argv[1])
INK, SOFT = "#1a1a19", "#5f5e5a"
plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
ver = json.loads((R / "versions.json").read_text())
V = ("v1", "v2", "v3")


def clean(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#c9c9c9")
    ax.tick_params(length=0, labelsize=14, labelcolor=INK)


fig, axes = plt.subplots(1, 2, figsize=(13, 6.6), facecolor="white")
for ax, (part, word, title) in zip(axes, (("scam", "safe", "Scams missed (called Safe)"), ("safe", "scam", "False alarms (genuine called Scam)"))):
    n = [ver[v][f"real/{part}"][word] for v in V]
    total = sum(ver["v3"][f"real/{part}"].values())
    ax.bar(("v1", "v2", "v3 (live)"), n, width=.55, color=["#b9bfc6", "#b9bfc6", "#138808"])
    for i, x in enumerate(n):
        ax.text(i, x + .4, x, ha="center", fontsize=22, weight="bold", color=INK)
    ax.set(ylim=(0, 26), yticks=[])
    ax.set_title(f"{title}\nout of {total}", loc="left", fontsize=15, color=INK, linespacing=1.5)
    clean(ax)
fig.subplots_adjust(left=.04, right=.97, top=.74, bottom=.17, wspace=.12)
fig.text(.04, .925, "Model score: v1 to v3 on 282 real Indian SMS", fontsize=23, weight="bold", color=INK)
fig.text(.04, .872, "Lower is better", fontsize=14, color=SOFT)
fig.text(.04, .035, "Whole app, today's rules with each model. v3 trained on other messages from the same source.\n"
         "One false alarm of v3 was fixed after we saw it in this test (first run: 6).", fontsize=11.5, color=SOFT, linespacing=1.5)
fig.savefig(OUT / "1 Model score v1 to v3.png", dpi=140)

u = json.loads((R / "cluster_names.json").read_text())["unseen"]
names = {"digital_arrest": "Digital arrest", "kyc": "KYC", "otp": "OTP"}
rows = sorted((int(x.split("/")[0]) / int(x.split("/")[1]), names.get(t, t.capitalize()), x) for t, x in u["by_type"].items())
fig, ax = plt.subplots(figsize=(13, 7.2), facecolor="white")
ax.barh([r[1] for r in rows], [100 * r[0] for r in rows], height=.62, color="#138808")
for i, (s, _, x) in enumerate(rows):
    ax.text(100 * s + 1, i, f"{100 * s:.0f}%  ({x.replace('/', ' of ')})", va="center", fontsize=14, color=INK)
ax.set(xlim=(0, 108), xticks=[])
clean(ax)
ax.spines["bottom"].set_visible(False)
fig.subplots_adjust(left=.13, right=.98, top=.83, bottom=.1)
fig.text(.03, .93, f"Cluster score: {u['same_type']} of {u['checked']} unseen scams in the right type ({100 * u['same_type'] / u['checked']:.0f}%)", fontsize=22, weight="bold", color=INK)
fig.text(.03, .88, "16 groups, 9 scam types. Longer bar is better", fontsize=14, color=SOFT)
fig.text(.03, .03, "Checked on scams the groups were not built from. Groups only help name the scam type, not Scam or Safe.", fontsize=11.5, color=SOFT)
fig.savefig(OUT / "4 Cluster score.png", dpi=140)
