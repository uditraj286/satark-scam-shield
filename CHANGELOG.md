# Changelog

Versions here are model releases in `models/releases/`. Numbers are from 282 reported Indian SMS (155 scam, 127 genuine), using the current rules with each model.

| Release | Scams called Safe | Genuine called Scam | What changed |
|---|---|---|---|
| **v3** (live) | 4 | 5 | Added real reported Indian SMS and service messages |
| v2 | 12 | 23 | Added 200 AI-written Indian messages in matched scam and safe pairs |
| v1 | 13 | 17 | First model |

**Not released:** v4, trained with 1,051 more web messages, caught more new-style scams but made more dangerous mistakes on the older tests. A fine-tuned transformer missed its target. Details are in [RESULTS.md](RESULTS.md).
