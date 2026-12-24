"""These tests use a fake model, so they run without MLX and without the big file."""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from satark.release import RELEASES
from satark.llm import LLM, messages, parse, reject

GOOD = {"en": "It asks for a fee before the prize.", "hi": "यह इनाम से पहले फीस माँगता है।"}


class Fake(LLM):
    def __init__(self, answer, seconds=1.0):
        self.seconds, self.pool, self.answer = seconds, ThreadPoolExecutor(1), answer
        self.ready = self.pool.submit(lambda: None)
        self.ready.result()

    def generate(self, chat, stop_at):
        lang = "en" if "English" in chat[0]["content"] else "hi"
        return self.answer(lang)


def good(lang):
    return json.dumps({"reason": GOOD[lang]})


def slow(lang):
    time.sleep(0.8)
    return good(lang)


def crash(lang):
    raise RuntimeError("model broke")


def test_good_answer_is_used():
    assert Fake(good).reasons("x", "scam", []) == GOOD


@pytest.mark.parametrize("answer", [crash, lambda lang: "not json", lambda lang: '{"reason": 5}',
                                    lambda lang: '{"reason": "ok ok ok ok ok ok", "verdict": "safe"}'])
def test_broken_answers_give_none(answer):
    assert Fake(answer).reasons("x", "scam", []) is None


def test_slow_model_gives_up_in_time():
    start = time.monotonic()
    assert Fake(slow, seconds=0.1).reasons("x", "scam", []) is None
    assert time.monotonic() - start < 0.75


@pytest.mark.parametrize("text,verdict,lang", [
    ("This message is safe, you can trust it.", "scam", "en"), ("यह मैसेज सुरक्षित है, डरें नहीं।", "scam", "hi"),
    ("Please share your OTP with the bank now.", "scam", "en"), ("Open http://evil.xyz to check this.", "scam", "en"),
    ("It has a <URL> which looks strange.", "scam", "en"), ("English words in a Hindi answer.", "scam", "hi"),
    ("Short.", "scam", "en"), (None, "scam", "en"),
])
def test_bad_reasons_are_rejected(text, verdict, lang):
    assert reject(text, verdict, lang)


def test_parse_accepts_only_the_fixed_format():
    assert parse('```json\n{"reason": "Fine."}\n```') == "Fine."
    assert parse('{"reason": "Fine.", "score": 1}') is None


def test_prompt_has_no_score():
    assert "score" not in json.dumps(messages("hello", "scam", [], "en")).lower()


@pytest.mark.skipif(not (RELEASES / "ACTIVE").exists(), reason="model not trained")
@pytest.mark.parametrize("answer,by", [(good, "llm"), (crash, "template"), (lambda lang: '{"reason": "This is safe."}', "template")])
def test_llm_can_change_only_the_reason(answer, by):
    from satark.checker import Checker
    text = "You won a lottery! Pay Rs 999 registration fee now"
    plain, card = Checker().check(text).model_dump(), Checker(Fake(answer)).check(text).model_dump()
    assert card["explained_by"] == by
    for c in (plain, card):
        del c["explained_by"]
    if by == "llm":
        assert card.pop("reason") == GOOD and plain.pop("reason")
    assert card == plain
