"""Score the 50 AI-written messages from the team's sheet (data/test/file_50.csv).

The sheet marks them "test only", so they are never used for training, and they are not the hand-written team test.
Usage: file_50.py NAME=releasefolder ...   (no argument: the live release)
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from satark import checker  # noqa: E402

live = checker.active
d = pd.read_csv(ROOT / "data/test/file_50.csv")
for name, folder in dict(a.split("=") for a in sys.argv[1:]).items() or {"live": ""}.items():
    checker.active = (lambda f=folder: Path(f)) if folder else live
    app = checker.Checker()
    cards = [app.check(t) for t in d.text]
    d["verdict"], d["score"] = [c.verdict for c in cards], [c.score for c in cards]
    print(f"\n== {name} {live() if not folder else folder}")
    print(pd.crosstab([d.language, d.label], d.verdict, margins=True).to_string())
    want = d.label
    for r in d[d.verdict != want].itertuples():
        print(f"{r.id:3} {r.label:4} -> {r.verdict} {r.score} | {r.text}")
