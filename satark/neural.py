"""Run our fine-tuned small transformer on the CPU, fully offline.

A release may hold `net.pt` (weights), `net_config.json` and `net_tokenizer.json`.
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
import torch
from tokenizers import Tokenizer
from transformers import AutoConfig, AutoModel

FILES = ("net.pt", "net_config.json", "net_tokenizer.json")
MAX_TOKENS = 128


class Net:
    def __init__(self, folder: Path):
        self.tok = Tokenizer.from_file(str(folder / "net_tokenizer.json"))
        self.tok.enable_truncation(MAX_TOKENS)
        self.tok.no_padding()
        saved = torch.load(folder / "net.pt", map_location="cpu", weights_only=True)
        body = {k[5:]: v.float() for k, v in saved.items() if k.startswith("body.")}
        self.weight, self.bias = saved["scam.weight"].float()[0], saved["scam.bias"].float()[0]
        with torch.device("meta"):  # no time wasted on random starting weights
            self.body = AutoModel.from_config(AutoConfig.from_pretrained(folder / "net_config.json"))
        self.body.load_state_dict(body, strict=True, assign=True)
        for name, b in list(self.body.named_buffers()):  # tables that are not saved with the weights
            if b.is_meta:
                part, _, leaf = name.rpartition(".")
                fill = torch.arange(b.shape[-1]).expand(b.shape).clone() if leaf == "position_ids" else torch.zeros(b.shape, dtype=b.dtype)
                self.body.get_submodule(part).register_buffer(leaf, fill, persistent=False)
        self.body.eval()

    @torch.inference_mode()
    def probability(self, masked: str) -> float:
        ids = torch.tensor([self.tok.encode("query: " + masked).ids])
        h = self.body(input_ids=ids, attention_mask=torch.ones_like(ids)).last_hidden_state[0]
        p = float(torch.sigmoid(h.mean(0) @ self.weight + self.bias))
        if not 0 <= p <= 1:  # also catches NaN
            raise ValueError("the transformer gave no usable number")
        return p
