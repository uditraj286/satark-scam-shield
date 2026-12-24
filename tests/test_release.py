import json

import pytest

from satark import release


def build(home, name, text="x"):
    src = {}
    for f in release.FILES:
        src[f] = home / f"src_{f}"
        src[f].write_text(text)
    return release.make(name, "test", src, home=home / "releases")


def test_switch_and_go_back(tmp_path):
    home = tmp_path / "releases"
    build(tmp_path, "a"), build(tmp_path, "b", "y")
    for name in ("a", "b", "a"):
        release.use(name, home)
        assert release.active(home).name == name


def test_mixed_or_missing_files_are_refused(tmp_path):
    home = tmp_path / "releases"
    a = build(tmp_path, "a")
    release.use("a", home)
    b = build(tmp_path, "b", "y")
    (b / "combiner.json").write_text("settings of another model")
    for bad in ("b", "nope"):
        with pytest.raises(SystemExit):
            release.use(bad, home)
    assert release.active(home) == a


def test_a_release_is_never_overwritten(tmp_path):
    build(tmp_path, "a")
    with pytest.raises(SystemExit):
        build(tmp_path, "a", "y")


@pytest.mark.skipif(not (release.RELEASES / "ACTIVE").exists(), reason="no release")
def test_the_live_release_is_intact():
    assert release.check(release.active())
    assert json.loads((release.active() / "combiner.json").read_text())["scam_from"] > 0
