"""Which model the app runs. A release folder holds a model and the settings tuned for it,
so the two can never be mixed. `models/releases/ACTIVE` names the one in use.

    .venv/bin/python -m satark.release                 show releases
    .venv/bin/python -m satark.release make v2 "note"  pack models/*.joblib + config/combiner.json
    ... make v3 "note" models/net                      also pack a fine-tuned transformer
    .venv/bin/python -m satark.release use v1          switch (then restart the app)
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "models" / "releases"
FILES = ("scam_classifier.joblib", "scam_type.joblib", "combiner.json")
NET_FILES = ("net.pt", "net_config.json", "net_tokenizer.json")  # only in releases with the transformer


def active(home: Path = RELEASES) -> Path:
    return home / (home / "ACTIVE").read_text().strip()


def digest(folder: Path) -> dict:
    extra = tuple(f for f in NET_FILES if (folder / f).exists())
    return {f: hashlib.sha256((folder / f).read_bytes()).hexdigest() for f in FILES + extra}


def check(folder: Path) -> bool:
    """True when every file is there and is the one that was packed."""
    try:
        return json.loads((folder / "info.json").read_text())["sha256"] == digest(folder)
    except (OSError, KeyError, ValueError):
        return False


def usable(home: Path = RELEASES) -> list[Path]:
    """Intact releases, the active one first, then newer before older. Used if a model fails to load."""
    first = active(home)
    rest = sorted((d for d in home.glob("*") if d.is_dir() and d != first), key=lambda d: d.name, reverse=True)
    return [d for d in (first, *rest) if check(d)]


def make(name: str, note: str, sources: dict[str, Path] | None = None, home: Path = RELEASES, net: Path | None = None) -> Path:
    sources = dict(sources or {f: ROOT / ("config" if f.endswith(".json") else "models") / f for f in FILES})
    if net:
        sources |= {f: net / f for f in NET_FILES}
    folder = home / name
    if folder.exists():
        raise SystemExit(f"{name} already exists. Releases are never overwritten.")
    folder.mkdir(parents=True)
    for f in sources:
        shutil.copy2(sources[f], folder / f)
    (folder / "info.json").write_text(json.dumps(dict(name=name, note=note, sha256=digest(folder)), indent=2))
    return folder


def use(name: str, home: Path = RELEASES):
    if not check(home / name):
        raise SystemExit(f"{name} is missing or damaged. Nothing was changed.")
    (home / "ACTIVE").write_text(name + "\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["make"] and len(args) in (3, 4):
        make(args[1], args[2], net=Path(args[3]) if len(args) == 4 else None)
    elif args[:1] == ["use"] and len(args) == 2:
        use(args[1])
    elif args:
        raise SystemExit(__doc__)
    for d in sorted(x for x in RELEASES.glob("*") if x.is_dir()):
        print("*" if d == active() else " ", d.name, "ok" if check(d) else "DAMAGED", json.loads((d / "info.json").read_text())["note"])
