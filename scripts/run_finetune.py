"""Every fine-tuning run for the comparison. Each finished run is saved, so it can be stopped and continued.

1. the best learning rate of round 1 (seed 0), 2. two more seeds, 3. four runs that each
hide one whole source. Only `val` decides anything here; test predictions are just stored.
"""
import gc

import numpy as np
import torch

from finetune import ROOT, finetune, load, predict

RUNS, FINAL = ROOT / "data/processed/runs", ROOT / "models/satark-e5"
SOURCES = ("ridham", "anmol", "mendeley", "imc_real_india")


def without(df, src):
    """Same split as the unseen-source test in train.py."""
    hidden = df[df.source == src]
    rest = df[(df.source != src) & ~df.group_id.isin(set(hidden.group_id))]
    return rest[rest.split == "train"], rest[rest.split == "val"], hidden


def run(name, tr, va, tests, lr, seed):
    file = RUNS / f"{name}.npz"
    if file.exists():
        return float(np.load(file)["score"])
    print(name, flush=True)
    net, info = finetune(tr, va, lr=lr, seed=seed)
    out = dict(score=info["val"], lr=lr, seed=seed, seconds=info["seconds"], val_id=va.id.values, val_p=predict(net, va.masked)[0])
    for part, rows in tests.items():
        p, k = predict(net, rows.masked)
        out |= {f"{part}_id": rows.id.values, f"{part}_p": p, f"{part}_type": k}
    if not name.startswith("hide"):
        torch.save({k: v.detach().cpu().half() for k, v in net.state_dict().items()}, RUNS / f"{name}.pt")
    np.savez(file, **out)
    del net
    gc.collect()
    torch.mps.empty_cache()
    return info["val"]


def main():
    RUNS.mkdir(parents=True, exist_ok=True)
    df = load()
    tr, va = df[df.split == "train"], df[df.split == "val"]
    tests = {"holdout": df[df.split == "holdout"], "india": df[df.split == "india_test"], "real": df[df.split == "real_test"]}
    score = {lr: run(f"lr{lr}_s0", tr, va, tests, lr, 0) for lr in (2e-5,)}  # won against 5e-5 and 1e-4 in round 1
    lr = max(score, key=score.get)
    print("best learning rate", lr, score, flush=True)
    for seed in (1, 2):
        run(f"lr{lr}_s{seed}", tr, va, tests, lr, seed)
    for src in SOURCES:
        a, b, hidden = without(df, src)
        run(f"hide_{src}", a, b, {"hidden": hidden}, lr, 0)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
