"""Phase 2a: turn scam messages into multilingual sentence embeddings (offline)."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import AutoModel, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/multilingual-e5-small"


def embed(texts: list[str], batch: int = 32) -> np.ndarray:
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModel.from_pretrained(MODEL).to(device).eval()
    order = np.argsort([len(t) for t in texts])
    out = np.zeros((len(texts), model.config.hidden_size), dtype=np.float32)
    with torch.no_grad():
        for s in range(0, len(texts), batch):
            idx = order[s:s + batch]
            x = tok(["query: " + texts[i] for i in idx], padding=True, truncation=True, max_length=192,
                    return_tensors="pt").to(device)
            h = model(**x).last_hidden_state
            m = x["attention_mask"].unsqueeze(-1)
            v = torch.nn.functional.normalize((h * m).sum(1) / m.sum(1), dim=1)
            out[idx] = v.float().cpu().numpy()
    return out


if __name__ == "__main__":
    df = pd.read_csv(ROOT / "data/processed/messages.csv", keep_default_na=False)
    df = df[df.label == "scam"].reset_index(drop=True)
    text = df.masked.str.replace(r"<[A-Z]+>", " ", regex=True).str.replace(r"\s+", " ", regex=True).tolist()
    vec = embed(text)
    assert np.isfinite(vec).all()
    np.savez(ROOT / "data/processed/scam_embeddings.npz", id=df.id.values, vec=vec)
    print(vec.shape)
