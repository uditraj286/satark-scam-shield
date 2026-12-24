<div align="center">

# Satark Scam Shield

**Paste a message. Find out if it is a scam, and why.**

An offline scam checker for English, Hindi and Hinglish.

![The Satark home page](docs/images/home.png)

</div>

Satark reads an SMS, WhatsApp message or call script and returns a verdict, a risk score, the exact words that look dangerous, and one clear next step. It runs entirely on your computer.

- **Private.** Messages are never saved, logged or sent anywhere.
- **Explains itself.** 21 red flags, each highlighted in the message.
- **Bilingual.** Every answer is available in English and Hindi.
- **Light.** The scoring model needs no GPU and no cloud service.

## Quick start

You need macOS and [uv](https://docs.astral.sh/uv/). Internet is needed once, for the first setup.

```bash
git clone https://github.com/uditraj286/satark-scam-shield.git
cd satark-scam-shield
./start.sh
```

The browser opens by itself. Press Control+C to stop. The trained models are included.

## What you get

| Fake KYC message | Genuine-style bank alert |
|---|---|
| ![Scam, 96 out of 100](docs/images/kyc.png) | ![Safe, 0 out of 100](docs/images/bank.png) |

## How it works

```mermaid
flowchart LR
    A[Message] --> B[Cleaner<br/>masks numbers, links, names]
    B --> C[21 red flag rules]
    B --> D[Classifier<br/>TF-IDF + logistic regression]
    C -- 40% --> E[Score 0 to 100]
    D -- 60% --> E
    E --> F[Verdict, reason, next step]
    F --> G[Safety guard]
    G --> H[Result card]
```

| Score | Verdict |
|---|---|
| 55 to 100 | Scam |
| 20 to 54 | Suspicious |
| 0 to 19 | Safe |

Some requests set a minimum score. Asking for an OTP, PIN or password scores at least 75, with exceptions such as delivery and cab codes. If the language is unknown or the text is too short, the app never says Safe.

### Design decisions

- **Rules and a small model, not an LLM.** The rules point to the exact words behind a warning. We tested a small local LLM for writing explanations: 15 of 30 were wrong or broken, so it is off by default. It can never change a verdict. [ADR-001](docs/ADR-001.md)
- **No transformer.** A fine-tuned one missed the improvement target we had set in advance. [ADR-002](docs/ADR-002.md)
- **Versioned models.** Each release packs a model with its settings and hashes. If one fails to load, the app falls back to another. [ADR-003](docs/ADR-003.md)

## Results

Measured on the live model, v3, with the full system.

| Test | Messages | Scam | Suspicious | Safe |
|---|---|---|---|---|
| Team test, locked | 50 scam | **48** | 2 | 0 |
| | 50 genuine | 0 | 6 | **44** |
| Reported Indian SMS | 155 scam | **128** | 23 | 4 |
| | 127 genuine | 5 | 25 | **97** |
| Harder web test | 71 scam | **30** | 19 | 22 |
| | 47 genuine | 4 | 9 | **34** |

How to read this:

- **The team test is small.** It has 100 messages from one writer.
- **The reported SMS test is a little easy.** v3 trained on other messages from the same source, and the labels were made with AI help.
- **The web test shows the weak spot.** 22 of 71 scams were called Safe. New styles of scam can get through.

All measurements, including failed experiments, are in [RESULTS.md](RESULTS.md).

## Limits

- "Safe" means no strong sign was found. It is not a guarantee.
- It reads text only. It does not open links, look up numbers or read images.
- It cannot verify who sent a message, so genuine payment reminders may look Suspicious.
- Most Hindi and Hinglish training messages are synthetic.

## API

```bash
curl -X POST http://127.0.0.1:8000/check \
  -H "Content-Type: application/json" \
  -d '{"text": "Share the OTP sent to your phone to unblock your account."}'
```

Shortened reply:

```json
{
  "verdict": "scam",
  "score": 75,
  "language": "en",
  "scam_type": "otp",
  "reason": {"en": "It asks for a secret code, password or card details. A real bank never asks for these."},
  "next_step": {"en": "Do not share any code. Call your bank on the number printed on your card."}
}
```

`GET /flags` lists every red flag and what it means.

## Project layout

| Path | What is inside |
|---|---|
| `satark/` | Cleaner, rules, classifier, scoring, guard and API |
| `config/` | Red flags, advice and score settings |
| `web/` | The page, in plain HTML, CSS and JavaScript |
| `models/releases/` | Trained models v1, v2 and v3 |
| `scripts/` | Data, training and evaluation |
| `tests/` | Automated tests |
| `docs/` | Decision records, demo script and Q&A |

Most of the detailed documents are written in Hinglish.

## Development

```bash
uv sync
.venv/bin/python -m pytest -q
.venv/bin/python scripts/evaluate_team_test.py
```

Tests that need the training data are skipped until you build it.

To retrain, first save the [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) model in `models/multilingual-e5-small`. Then run:

```bash
uv sync --all-groups
bash scripts/download_data.sh
.venv/bin/python scripts/build_data.py
.venv/bin/python scripts/add_india_pairs.py
.venv/bin/python scripts/add_real_data.py
.venv/bin/python scripts/embed.py
.venv/bin/python scripts/name_clusters.py
.venv/bin/python scripts/train.py
.venv/bin/python scripts/tune_combiner.py
```

After `name_clusters.py`, check the group names in `config/clusters.yaml`, because groups can change with the data. Numbers may differ slightly after a rebuild.

## Data

The dataset has 9,973 messages, and 7,787 of them were used for training. It is not included here because it contains other people's messages. [DATA.md](DATA.md) lists every source, its license and its problems.

Phone numbers and payment IDs in the published team test were replaced with dummy ones. The verdicts and scores stayed the same.

## Credits

Built by [Udit Raj](https://github.com/uditraj286) with [Claude](https://claude.com/claude-code) as AI coding assistant. Thanks to the team who helped with the test messages, and to the authors of the open datasets in [DATA.md](DATA.md).

Code is under the [MIT License](LICENSE). The datasets keep their own licenses.

> **Lost money to a scam in India?** Call **1930** quickly or report at [cybercrime.gov.in](https://cybercrime.gov.in).
