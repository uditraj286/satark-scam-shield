"""The web messages tried for v4: the locked test is unchanged and has no near copy anywhere else."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
FILE = ROOT / "data/processed/messages_v4.csv"
pytestmark = pytest.mark.skipif(not FILE.exists(), reason="run scripts/add_web_data.py first")


def test_locked_and_no_near_copies():
    from add_real_data import lock_of
    from add_web_data import LOCK
    from build_data import GROUP, key, neighbours
    df = pd.read_csv(FILE, keep_default_na=False)
    on = (df.split == "web_test").values
    assert lock_of(df[on]) == LOCK.read_text().strip()
    assert not [1 for i, j, _ in neighbours(df.masked.map(key).tolist(), GROUP) if on[i] != on[j]]


def test_old_rows_did_not_move():
    old = pd.read_csv(ROOT / "data/processed/messages.csv", keep_default_na=False)
    new = pd.read_csv(FILE, keep_default_na=False)
    assert new.head(len(old)).equals(old)
