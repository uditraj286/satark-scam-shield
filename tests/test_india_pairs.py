import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import add_india_pairs as a  # noqa: E402


def test_test_pairs_are_locked():
    assert a.test_is_locked()


def test_every_pair_has_one_scam_and_one_safe_in_one_split():
    df = a.pairs()
    assert len(df) == 200 and (df.groupby("pair_id").split.nunique() == 1).all()
    assert (df.groupby("pair_id").label.apply(lambda x: sorted(x) == ["safe", "scam"])).all()
    assert df.drop_duplicates("pair_id").split.value_counts().to_dict() == {"train": 60, "val": 20, "test": 20}
    assert ((df.scam_type != "") == (df.label == "scam")).all()


@pytest.mark.skipif(not (a.OUT / "messages.csv").exists(), reason="data not built")
def test_groups_never_cross_splits():
    df = pd.read_csv(a.OUT / "messages.csv", keep_default_na=False)
    assert df.groupby("group_id").split.nunique().max() == 1 and df.id.is_unique
