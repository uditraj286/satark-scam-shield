"""Picture of the whole app, v1 / v2 / v3, on the real Indian test and the old test."""
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from real_test import rows
from satark import checker, release
from train import ROOT, load

INK, GREY = "#1a1a19", "#5f5e5a"
KINDS = (("scam", "Said Scam", "#c0392b", "white"), ("suspicious", "Said Suspicious", "#f2b45a", INK), ("safe", "Said Safe", "#2e7d4f", "white"))
VERSIONS = ("v1", "v2", "v3")


def count(version, tests):
    checker.active = lambda: release.RELEASES / version
    app = checker.Checker()
    assert app.release == version
    out = {}
    for name, d in tests.items():
        said = [app.check(t).verdict for t in d.text]
        for label in ("scam", "safe"):
            out[f"{name}/{label}"] = {k: sum(v == k for v, y in zip(said, d.label) if y == label) for k, *_ in KINDS}
    return out


def main():
    full = load()
    tests = {"real": rows(), "old": full[(full.split == "holdout") & (full.label != "spam")]}
    got = dict(zip(VERSIONS, joblib.Parallel(3)(joblib.delayed(count)(v, tests) for v in VERSIONS)))
    (ROOT / "reports/versions.json").write_text(json.dumps(got, indent=1))
    print(json.dumps(got))
    plt.rcParams["font.family"] = ["Helvetica Neue", "Arial", "DejaVu Sans"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 7.4), facecolor="white")
    for c, (t, title) in enumerate((("real", "Real Indian SMS (new test)"), ("old", "Old test (mostly older or AI-written)"))):
        for r, (label, name) in enumerate((("scam", "Scam messages"), ("safe", "Genuine messages"))):
            ax = axes[r, c]
            total = sum(got["v1"][f"{t}/{label}"].values())
            for y, v in enumerate(VERSIONS):
                left = 0
                for k, _, colour, text in KINDS:
                    n = got[v][f"{t}/{label}"][k]
                    w = 100 * n / total
                    ax.barh(y, w, left=left, height=.62, color=colour, edgecolor="white", linewidth=2)
                    if w > 1.5 * len(str(n)) + .7:
                        ax.text(left + w / 2, y, n, ha="center", va="center", color=text, fontsize=13, weight="bold")
                    left += w
                ax.text(-2, y, v + (" (live)" if v == "v3" else ""), ha="right", va="center", fontsize=12.5, color=INK, weight="bold" if v == "v3" else "normal")
            ax.set(xlim=(0, 100), ylim=(2.5, -.5))
            ax.axis("off")
            ax.set_title((title + "\n" if r == 0 else "") + f"{name}: {total}", loc="left", fontsize=13, color=INK, linespacing=1.7)
    fig.subplots_adjust(left=.085, right=.98, top=.78, bottom=.13, wspace=.2, hspace=.32)
    fig.text(.02, .945, "v3 gives far fewer false alarms on real Indian SMS", fontsize=21, weight="bold", color=INK)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=k[2]) for k in KINDS], [k[1] for k in KINDS], loc="upper left", bbox_to_anchor=(.012, .93), ncol=3, frameon=False, fontsize=12.5)
    fig.text(.02, .055, "Whole app: today's rules + each classifier. Very small parts have no number.", fontsize=11.5, color=GREY)
    fig.text(.02, .02, "v3 trained on other messages from the same source as the real test. One false alarm was fixed after we saw it here (first run: 6).", fontsize=11.5, color=GREY)
    fig.savefig(ROOT / "reports/versions.png", dpi=140)


if __name__ == "__main__":
    main()
