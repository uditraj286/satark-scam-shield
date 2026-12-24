"""The transformer is optional: without it, or with a broken one, the app must still work."""
import shutil

import pytest

from satark import checker, release

pytestmark = pytest.mark.skipif(not (release.RELEASES / "ACTIVE").exists(), reason="no release")


def test_a_broken_transformer_falls_back_to_an_older_release(tmp_path, monkeypatch, capsys):
    good = release.active()
    small = next(d for d in release.usable() if not (d / "net.pt").exists())
    bad = tmp_path / "v9"
    shutil.copytree(small, bad)
    (bad / "net.pt").write_bytes(b"broken")
    monkeypatch.setattr(checker, "active", lambda: bad)
    monkeypatch.setattr(checker, "usable", lambda: [good, small])
    app = checker.Checker()
    assert app.release == good.name
    assert "could not be loaded" in capsys.readouterr().err
    assert app.check("Your SBI account is blocked. Update PAN now: http://sbi-kyc.xyz").verdict == "scam"


def test_a_release_with_a_transformer_is_checked_fully(tmp_path):
    src = {f: tmp_path / f for f in release.FILES}
    net = tmp_path / "net"
    net.mkdir()
    for f in src.values():
        f.write_text("x")
    for f in release.NET_FILES:
        (net / f).write_text("n")
    d = release.make("a", "t", src, home=tmp_path / "r", net=net)
    assert release.check(d)
    (d / "net.pt").write_text("changed")
    assert not release.check(d)
    (d / "net.pt").unlink()
    assert not release.check(d)


@pytest.mark.skipif(not (release.active() / "net.pt").exists(), reason="the live release has no transformer")
def test_live_transformer_gives_a_number_and_works_with_long_text():
    from satark.neural import Net
    net = Net(release.active())
    for text in ("hi", "नमस्ते " * 2000, "Your OTP is <OTP>"):
        assert 0 <= net.probability(text) <= 1
