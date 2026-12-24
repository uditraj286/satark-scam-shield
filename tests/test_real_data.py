"""The real reported messages: locked test, no leaks, no tags that give the source away."""
import re

import pandas as pd
import pytest

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from add_real_data import LABELS, LOCK, NAME, REAL, SYNTH, lock_of  # noqa: E402
from build_data import GROUP, key, neighbours  # noqa: E402
from real_common import plain  # noqa: E402

FILE = ROOT / "data/processed/messages.csv"
pytestmark = pytest.mark.skipif(not FILE.exists(), reason="no data")


@pytest.fixture(scope="module")
def df():
    return pd.read_csv(FILE, keep_default_na=False)


def test_locked(df):
    t = df[df.split == "real_test"]
    assert lock_of(t) == LOCK.read_text().strip()
    assert (t.source == REAL).all() and (t.label == "safe").sum() > 100 and (t.label == "scam").sum() > 100


def test_no_near_copy_of_the_test_anywhere_else(df):
    keys, on = df.masked.map(key).tolist(), (df.split == "real_test").values
    assert not [(i, j) for i, j, _ in neighbours(keys, GROUP) if on[i] != on[j]]


def test_only_our_own_tags_are_left(df):
    new = df[df.source.isin([REAL, SYNTH])]
    ours = {"PHONE", "URL", "EMAIL", "UPI", "ACCOUNT", "OTP", "NAME", "ID", "CARD", "AADHAAR", "PAN"}
    assert set(new.masked.str.findall(r"<([A-Z_]{2,})>").explode().dropna()) <= ours


def test_labels_file_has_each_message_once():
    t = pd.read_csv(LABELS, sep="\t")
    assert t.ref.is_unique and set(t.label) == {"scam", "safe"}


def test_plain_and_names():
    assert plain("Call <PHONE_NUMBER> , <NAMED_ENTITY> now") == "Call <PHONE>, now"
    assert not re.search("<", plain("Pay <US_BANK_NUMBER>"))
    assert NAME.sub(r"\1 Customer", "Dear AMOL TELOR Renew") == "Dear Customer Renew"
    assert NAME.sub(r"\1 Customer", "Dear SBI USER your") == "Dear SBI USER your"
