"""Fine-tune multilingual-e5-small on our messages: scam or not, and which scam type.

The word table (embeddings) is frozen, which saves most of the memory. Settings and the
best epoch are chosen on `val` only.
"""
from __future__ import annotations

import argparse
import os
import time

os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import torch
from sklearn.metrics import average_precision_score
from transformers import AutoModel, AutoTokenizer

from train import ROOT, load, weights

BASE = ROOT / "models/multilingual-e5-small"
MURIL = ROOT / "models/muril"  # tried in round 2, much bigger
TYPES = ["bill", "delivery", "digital_arrest", "job", "kyc", "loan", "lottery", "other", "otp"]
MAX_TOKENS, BATCH = 128, 16
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
torch.mps.set_per_process_memory_fraction(0.7) if DEVICE == "mps" else None


class Net(torch.nn.Module):
    def __init__(self, base=BASE):
        super().__init__()
        self.base = base
        self.body = AutoModel.from_pretrained(base)
        self.drop = torch.nn.Dropout(0.1)
        self.scam = torch.nn.Linear(self.body.config.hidden_size, 1)
        self.kind = torch.nn.Linear(self.body.config.hidden_size, len(TYPES))
        for p in self.body.embeddings.parameters():
            p.requires_grad = False

    def forward(self, input_ids, attention_mask):
        h = self.body(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        m = attention_mask.unsqueeze(-1).to(h.dtype)
        v = self.drop((h * m).sum(1) / m.sum(1))
        return self.scam(v).squeeze(-1), self.kind(v)


_tok = {}


def encode(texts, base=BASE):
    if base not in _tok:
        _tok[base] = AutoTokenizer.from_pretrained(base)
    # Fixed lengths (multiples of 32) keep the Mac GPU from rebuilding its program each step.
    return _tok[base](["query: " * (base == BASE) + t for t in texts], padding=True, truncation=True, max_length=MAX_TOKENS,
                pad_to_multiple_of=32, return_tensors="pt").to(DEVICE)


def predict(net, texts, batch=64):
    net.eval()
    texts = list(texts)
    order = np.argsort([len(t) for t in texts])
    p, k = np.zeros(len(texts)), np.zeros(len(texts), dtype=int)
    with torch.no_grad():
        for s in range(0, len(texts), batch):
            idx = order[s:s + batch]
            x = encode([texts[i] for i in idx], net.base)
            a, b = net(x["input_ids"], x["attention_mask"])
            p[idx], k[idx] = torch.sigmoid(a).cpu().numpy(), b.argmax(1).cpu().numpy()
    return p, np.array(TYPES)[k]


def val_score(va, p):
    """Same yardstick as train.py: average precision, each language counts the same."""
    return float(np.mean([average_precision_score(g.scam, p[(va.language == k).values]) for k, g in va.groupby("language")]))


def finetune(tr, va, lr=5e-5, epochs=3, seed=0, max_steps=None, say=print, base=BASE):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = Net(base).to(DEVICE)
    body = [p for p in net.body.parameters() if p.requires_grad]
    opt = torch.optim.AdamW([{"params": body, "lr": lr},
                             {"params": [*net.scam.parameters(), *net.kind.parameters()], "lr": lr * 10}], weight_decay=0.01)
    w, y, text = weights(tr, "soft"), tr.scam.values, tr.masked.values
    kind = np.array([TYPES.index(t) if t in TYPES else -1 for t in tr.type])
    total = epochs * (len(tr) // BATCH)
    plan = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / (0.1 * total), max(0.0, (total - s) / (0.9 * total))))
    best, keep, step, start = -1.0, None, 0, time.time()
    for epoch in range(epochs):
        net.train()
        # Similar lengths go together (less padding), but batches come in random order.
        order = rng.permutation(len(tr))
        order = np.concatenate([c[np.argsort([len(text[i]) for i in c])] for c in np.array_split(order, max(1, len(tr) // 800))])
        batches = [order[s:s + BATCH] for s in range(0, len(tr) - BATCH + 1, BATCH)]
        rng.shuffle(batches)
        for idx in batches:
            x = encode([text[i] for i in idx], base)
            a, b = net(x["input_ids"], x["attention_mask"])
            wt = torch.tensor(w[idx], dtype=torch.float32, device=DEVICE)
            yt = torch.tensor(y[idx], dtype=torch.float32, device=DEVICE)
            kt = torch.tensor(kind[idx], device=DEVICE)
            on = (kt >= 0).float()
            loss = (wt * torch.nn.functional.binary_cross_entropy_with_logits(a, yt, reduction="none")).mean()
            kl = torch.nn.functional.cross_entropy(b, kt.clamp(min=0), reduction="none")
            loss = loss + 0.3 * (on * kl).sum() / on.sum().clamp(min=1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            plan.step()
            step += 1
            if max_steps and step == max_steps:
                torch.mps.synchronize()
                return net, dict(seconds=time.time() - start, steps=step, loss=float(loss.detach()))
        p, _ = predict(net, va.masked)
        s = val_score(va, p)
        say(f"  lr {lr} seed {seed} epoch {epoch + 1}: val {s:.4f} ({time.time() - start:.0f}s)", flush=True)
        if s > best:
            best, keep = s, {k: v.detach().cpu().clone() for k, v in net.state_dict().items() if not k.startswith("body.embeddings")}
    net.load_state_dict(keep, strict=False)
    return net, dict(val=best, seconds=time.time() - start)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--trial", type=int, default=50)
    a.add_argument("--muril", action="store_true")
    a = a.parse_args()
    steps, base = a.trial, MURIL if a.muril else BASE
    df = load()
    tr, va = df[df.split == "train"], df[df.split == "val"]
    _, info = finetune(tr, va, max_steps=steps, base=base)
    per = info["seconds"] / steps
    print(info, f"| {per:.3f} s/step | one epoch {per * (len(tr) // BATCH) / 60:.1f} min",
          f"| GPU memory {torch.mps.driver_allocated_memory() / 1e9:.2f} GB")
