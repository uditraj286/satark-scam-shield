"""Score the 100 English messages the team gave (data/test/user_100.csv). Usage: user_100.py [--all]

All but 7 are written as scams. Odd numbers were used to improve the rules; even numbers were only counted.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from satark.checker import Checker  # noqa: E402

d, app = pd.read_csv(ROOT / "data/test/user_100.csv"), Checker()
cards = [app.check(t) for t in d.text]
d["said"], d["score"], d["flags"] = [c.verdict for c in cards], [c.score for c in cards], [" ".join(f.id for f in c.flags) for c in cards]
d["half"] = (d.id % 2).map({1: "odd", 0: "even"})
print(d.groupby(["half", "label"]).said.value_counts().unstack(fill_value=0), "\n", d.groupby("label").said.value_counts().unstack(fill_value=0))
rows = d if "--all" in sys.argv else d[(d.half == "odd") & (d.said != d.label)]
for r in rows.itertuples():
    print(r.id, r.label, "->", r.said, r.score, f"[{r.flags}]", r.text[:150])
