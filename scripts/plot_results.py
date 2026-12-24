"""Picture of the old-data vs new-data classifier at the same cut-off. Usage: plot_results.py OLD_MODEL"""
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from train import ROOT, load, report

INK, GREY, OLD, NEW = "#1a1a19", "#5f5e5a", "#b9b8b2", "#2a78d6"
df = load()
old, new = joblib.load(sys.argv[1]), joblib.load(ROOT / "models/scam_classifier.joblib")
cut = old["cutoff"]
plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
fig, axes = plt.subplots(2, 2, figsize=(12, 7.6), facecolor="white")
for col, (split, name) in enumerate((("holdout", "Old test"), ("india_test", "New India test"))):
    rows = df[df.split == split]
    r = [report(rows.scam, m["model"].predict_proba(rows.masked)[:, 1], cut) for m in (old, new)]
    scams, safe = int(rows.scam.sum()), int((rows.scam == 0).sum())
    for ax, key, total, title in ((axes[0, col], "scam_caught", scams, "Scams caught (more is better)"),
                                  (axes[1, col], "false_alarms", safe, "False alarms on safe messages (fewer is better)")):
        for y, (x, colour, label) in enumerate(zip(r, (OLD, NEW), ("Old data", "New data"))):
            n = int(x[key])
            print(split, key, label, n, total)
            ax.barh(y, 100, height=.5, color="#f1f0ec")
            ax.barh(y, 100 * n / total, height=.5, color=colour)
            ax.text(-2, y, label, ha="right", va="center", fontsize=12, color=INK)
            ax.text(102, y, f"{n} of {total}", va="center", fontsize=13, color=INK, weight="bold")
        ax.set(xlim=(0, 100), ylim=(1.6, -.6))
        ax.axis("off")
        ax.set_title(f"{name}\n{title}", loc="left", fontsize=13, color=INK, linespacing=1.5)
fig.subplots_adjust(left=.09, right=.91, top=.79, bottom=.13, wspace=.55, hspace=.55)
fig.text(.03, .945, "100 new Indian scam pairs: little change so far", fontsize=21, weight="bold", color=INK)
fig.text(.03, .895, f"Word-based classifier only, same cut-off ({cut:.3f}) for both. Bars show the share of messages.", fontsize=12.5, color=GREY)
fig.text(.03, .035, "The India test is small (20 scam, 20 safe) and written by AI. The transformer is still training, so it is not shown.", fontsize=11.5, color=GREY)
fig.savefig(ROOT / "reports/new_data_result.png", dpi=150)
