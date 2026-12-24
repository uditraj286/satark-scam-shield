"""Shared steps for the real reported messages (IMC 2025, through scam-shield-sms and the original file)."""
import hashlib
import re

import pandas as pd

from build_data import GROUP, RAW, clean, key, neighbours

INDIA = re.compile(r"\b(?:sbi|hdfc|icici|axis bank|aadha+r|paytm|airtel|jio|upi|inr|lakhs?|crore|kotak|pnb|bsnl|irctc|phonepe|"
                   r"flipkart|bijli|kyc|pan ?card|rapido|ola|swiggy|zomato|india|indian|delhi|mumbai|rupees?|trai|uidai|yono|idbi|"
                   r"vodafone idea|fastag|dth|tatasky|mseb|bescom|epfo|redbus|makemytrip)\b|₹|\brs\.? ?[\d<]", re.I)
# These tags exist only in the new files. Left in, a model would learn "this tag = scam".
TO_OURS = {"PHONE_NUMBER": "<PHONE>", "EMAIL_ADDRESS": "<EMAIL>", "URL": "<URL>", "UK_NHS": "<PHONE>"}
DIGITS = {"NUMBER", "US_BANK_NUMBER", "US_DRIVER_LICENSE", "US_PASSPORT", "US_SSN", "CREDIT_CARD", "MEDICAL_LICENSE", "US_ITIN"}


def plain(text: str) -> str:
    """Swap foreign tags for ours or for digits, and repair the gaps that removed words left behind."""
    def swap(m):
        tag = m[1]
        if tag in TO_OURS:
            return f" {TO_OURS[tag]} "
        if tag in DIGITS:
            return str(int(hashlib.sha256(f"{m.start()}{text}".encode()).hexdigest(), 16) % 9000 + 1000)
        return " "
    text = re.sub(r"<([A-Z_]+)>", swap, str(text))
    text = re.sub(r"\s+([,.!?:;।])", r"\1", text)
    return " ".join(text.split())


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df.text.map(plain)
    c = [clean(t) for t in df.text]
    df["masked"], df["language"] = [x.masked for x in c], [x.language for x in c]
    df["key"] = df.masked.map(key)
    return df[df.key.str.len() >= 8].drop_duplicates("key").reset_index(drop=True)


def groups(keys: list[str]):
    """Union of near copies: returns one root number per message."""
    return join(len(keys), [(i, j) for i, j, _ in neighbours(keys, GROUP)])


def join(n: int, pairs):
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for i, j in pairs:
        parent[find(i)] = find(j)
    return [find(i) for i in range(n)]


def shield() -> pd.DataFrame:
    return pd.concat([pd.read_csv(RAW / f"scamshield_sms/{f}.csv").assign(ref=lambda d, f=f: [f"{f}:{i}" for i in d.index])
                      for f in ("train", "val", "test")], ignore_index=True)


def imc_hindi() -> pd.DataFrame:
    x = pd.read_csv(RAW / "imc/data.csv", low_memory=False)
    return x[x.text.notna()].assign(ref=lambda d: [f"imc:{i}" for i in d.index])
