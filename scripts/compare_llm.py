"""LLM reason vs template reason on 30 holdout messages the prompt has never used.

Messages: 10 per language (8 scam, 2 safe), picked with a fixed seed before reading them.
Each one is judged in the language its reader would use (en -> English, hi/hinglish -> Hindi).
"""
import json
import statistics as st
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from satark.checker import Checker  # noqa: E402
from satark.cleaner import clean  # noqa: E402
from satark.llm import LLM, messages, parse, reject  # noqa: E402
from train import load  # noqa: E402


def main():
    df = load()
    df = df[(df.split == "holdout") & (df.label != "spam")].drop_duplicates("group_id")
    picked = [r for lang in ("en", "hi", "hinglish") for label, n in (("scam", 8), ("safe", 2))
              for r in df[(df.language == lang) & (df.label == label)].sample(n, random_state=7).itertuples()]
    app, llm = Checker(), LLM()
    llm.ready.result()
    import mlx.core as mx
    rows = []
    for r in picked:
        card, lang = app.check(r.text), "en" if r.language == "en" else "hi"
        labels = [f.label.model_dump() for f in card.flags]
        start = time.monotonic()
        raw = llm.pool.submit(llm.generate, messages(clean(r.text).masked, card.verdict, labels, lang), start + 60).result()
        took, text = time.monotonic() - start, parse(raw)
        rows.append(dict(n=len(rows) + 1, language=r.language, label=r.label, verdict=card.verdict, message=r.masked,
                         flags=[f.id for f in card.flags], template=getattr(card.reason, lang), llm=text or raw,
                         rejected=reject(text, card.verdict, lang), seconds=round(took, 2)))
    secs = sorted(x["seconds"] for x in rows)
    out = dict(messages=len(rows), valid_json=sum(x["rejected"] != "bad JSON" for x in rows),
               passed_checks=sum(x["rejected"] is None for x in rows),
               seconds_median=st.median(secs), seconds_max=secs[-1], peak_gb=round(mx.get_peak_memory() / 1e9, 2), rows=rows)
    (ROOT / "reports/llm_compare.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print({k: v for k, v in out.items() if k != "rows"})
    for x in rows:
        print(f"\n{x['n']}. [{x['language']}, {x['label']} -> {x['verdict']}] {x['message'][:230]}\n   flags {x['flags']}\n   LLM ({x['seconds']}s, {x['rejected'] or 'ok'}): {x['llm']}")


if __name__ == "__main__":
    main()
