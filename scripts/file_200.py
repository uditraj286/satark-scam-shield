"""Score the team's 200-item file (data/test/file_200.csv). Its rows DESCRIBE messages, they are not messages.

Never used for training, as the file itself asks. Usage: file_200.py [--all]
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from satark.checker import Checker  # noqa: E402

d, app = pd.read_csv(ROOT / "data/test/file_200.csv"), Checker()
cards = [app.check(t) for t in d.text]
d["said"], d["score"], d["flags"] = [c.verdict for c in cards], [c.score for c in cards], [" ".join(f.id for f in c.flags) for c in cards]
print(d.groupby("label").said.value_counts().unstack(fill_value=0))
print(d.groupby(["label", "kind"]).said.value_counts().unstack(fill_value=0).to_string())
if "--all" in sys.argv:
    for r in d.itertuples():
        print(r.id, r.label, "->", r.said, r.score, f"[{r.flags}]", r.text)
