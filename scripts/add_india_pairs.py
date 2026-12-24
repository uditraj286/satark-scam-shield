"""Add the 100 scam + 100 safe Indian pairs to messages.csv.

New rows go at the end, so the ids and splits of the old rows never move. A pair stays
in one split. Safe to run again: old copies of these rows are replaced.
"""
import csv
import hashlib

import pandas as pd

from build_data import GROUP, OUT, ROOT, clean, key, neighbours

SOURCE, FILE = "satark_india_pairs", ROOT / "data/handmade/india_pairs.tsv"


def pairs() -> pd.DataFrame:
    return pd.read_csv(FILE, sep="\t", keep_default_na=False, quoting=csv.QUOTE_NONE)


def test_is_locked() -> bool:
    lines = FILE.read_text(encoding="utf-8").splitlines()
    now = hashlib.sha256("\n".join(x for x in lines if x.split("\t")[1] == "test").encode()).hexdigest()
    return now == (FILE.parent / "india_pairs_test.sha256").read_text().strip()


def main():
    if not test_is_locked():
        raise SystemExit("The locked test pairs were changed. Restore india_pairs.tsv.")
    old = pd.read_csv(OUT / "messages.csv", keep_default_na=False)
    old = old[old.source != SOURCE]
    new = pairs().assign(source=SOURCE, real_or_synthetic="synthetic")
    new["masked"] = [clean(t).masked for t in new.text]
    new["group_id"] = old.group_id.max() + 1 + new.pair_id
    new["split"] = new.split.replace("test", "india_test")
    new["id"] = range(old.id.max() + 1, old.id.max() + 1 + len(new))
    both = pd.concat([old, new[old.columns]], ignore_index=True)
    leaks = [(i, j) for i, j, _ in neighbours(both.masked.map(key).tolist(), GROUP)
             if j >= len(old) and both.split[i] != both.split[j]]
    if leaks:
        for i, j in leaks:
            print(both.split[i], "|", both.masked[i], "\n ", both.split[j], "|", both.masked[j])
        raise SystemExit("A new message is too close to one in another split.")
    both.to_csv(OUT / "messages.csv", index=False)
    print(len(old), "+", len(new), "=", len(both), "| no near copies across splits")
    print(pd.crosstab([new.split, new.language], new.label))


if __name__ == "__main__":
    main()
