import pytest

from satark.classifier import Classifier
from satark.cleaner import clean
from satark.features import prepare
from satark.release import RELEASES

needs_model = pytest.mark.skipif(not (RELEASES / "ACTIVE").exists(), reason="model not trained")


def test_prepare_keeps_hindi_and_hides_numbers():
    assert prepare("खाता 4821 <URL>") == "खाता 0 tagurl"


@needs_model
def test_probability_range_and_type_even_for_empty_text():
    c = Classifier()
    for text in ("", "hello", "आपका खाता आज बंद होगा, केवाईसी अपडेट करें <URL>"):
        r = c.predict(clean(text).masked)
        assert 0 <= r.probability <= 1 and r.scam_type
