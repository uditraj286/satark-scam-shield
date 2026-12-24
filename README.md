<div align="center">

# 🛡️ Satark Scam Shield

**Paste a message. Find out if it is a scam, and why.**

An offline scam checker for English, Hindi and Hinglish.

[![Tests](https://github.com/uditraj286/satark-scam-shield/actions/workflows/tests.yml/badge.svg)](https://github.com/uditraj286/satark-scam-shield/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-0a4fd0.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Runs offline](https://img.shields.io/badge/Runs-offline-138808)

[About](#about) · [Quick start](#quick-start) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [Results](#results) · [Limits](#limits) · [API](#api)

![The Satark home page](docs/images/home.png)

</div>

## About

**Satark** (सतर्क) means *alert* in Hindi.

Scam messages copy the way banks, couriers, employers and even the police write. They rush you, scare you or promise you money, so that you act before you think. Many people in India receive them in Hindi or in Hinglish, which is Hindi typed in English letters.

Satark gives you a second opinion before you act. Paste an SMS, a WhatsApp message or a call script, and it answers four questions:

| Question | What Satark shows |
|---|---|
| Is this a scam? | **Scam**, **Suspicious** or **Safe**, with a risk score from 0 to 100 |
| Why? | The exact risky words, highlighted and explained |
| What kind? | One of 9 types, such as KYC, OTP, job, lottery or digital arrest |
| What do I do now? | One clear next step, and the 1930 helpline |

**Who it is for:** families, students and older people who want a quick check, and anyone learning how an explainable machine learning project is built and tested.

**Where it came from:** Satark was built for a school AI workshop in December 2026. The goal was a tool that runs on an ordinary 8 GB laptop, keeps messages private, and is honest about its mistakes.

### Highlights

- 🔒 **Private.** Messages are never saved, logged or sent anywhere.
- 🔍 **Explains itself.** 21 red flags, each with a reason and advice on how to check.
- 🗣️ **Three languages in, two out.** Reads English, Hindi and Hinglish. Answers in English and Hindi.
- ⚡ **Light and fast.** Median reply of 3.9 ms on an Apple M2, measured on the first version. No GPU or cloud service.
- 🧪 **Tested in the open.** Failed experiments and weak spots are published too.

## Quick start

You need macOS and [uv](https://docs.astral.sh/uv/). Internet is needed once, for the first setup.

```bash
git clone https://github.com/uditraj286/satark-scam-shield.git
cd satark-scam-shield
./start.sh
```

The browser opens by itself. Press Control+C to stop. The trained models are included.

## Screenshots

### Scam and safe, side by side

| Fake KYC message: 96 | Genuine-style bank alert: 0 |
|---|---|
| ![A fake KYC message marked Scam, 96 out of 100](docs/images/kyc.png) | ![A bank alert marked Safe, 0 out of 100](docs/images/bank.png) |

The coloured words are the evidence. Each number matches a red flag explained below the message.

### Full answers in Hindi

![A digital arrest call marked as a scam, with the whole answer in Hindi](docs/images/arrest-hi.png)

This is a "digital arrest" call, where someone pretends to be the police and keeps you on a video call. The advice is to cut the call and tell your family.

<details>
<summary><b>Small screen layout</b></summary>
<br>
<img src="docs/images/small-screen.png" width="320" alt="The result card on a narrow screen">

The page adapts to narrow windows. The app itself opens only on the computer that runs it.

</details>

<details>
<summary><b>Red flag guide inside the app</b></summary>
<br>
<img src="docs/images/red-flag-guide.png" alt="The guide that lists strong, medium and small signs">
</details>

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

1. **Cleaner.** Finds the language and hides phone numbers, OTPs, account numbers, links and some names.
2. **Rules.** Look for 21 red flags, such as a request for an OTP or a fake link.
3. **Classifier.** Turns words and letter patterns into numbers, then estimates how scam-like the message is.
4. **Score.** Combines both: 60% classifier and 40% rules.
5. **Reason and advice.** Uses sentences written in advance, so the app cannot invent a reason.
6. **Safety guard.** Blocks any answer that asks for a secret or contains an unknown link.

| Score | Verdict | Meaning |
|---|---|---|
| 55 to 100 | 🔴 Scam | Strong signs. Do not reply or pay. |
| 20 to 54 | 🟠 Suspicious | Not sure. Stop and check with an official source. |
| 0 to 19 | 🟢 Safe | No strong sign found. This is not a guarantee. |

Some requests set a minimum score. Asking for an OTP, PIN or password scores at least 75, with exceptions such as delivery and cab codes. If the language is unknown or the text is too short, the app never says Safe.

<details>
<summary><b>All 21 red flags</b></summary>
<br>

| Strength | Red flag | Why it matters |
|---|---|---|
| Strong | PIN to receive money | You never need a PIN to receive money. Entering it sends money out. |
| Strong | Police or agency threat | It uses the name of police or an agency to scare you. No government agency investigates on a phone or video call. |
| Strong | Asks for OTP, PIN, password or card details | It asks for a secret code, password or card details. A real bank never asks for these. |
| Strong | Install an app or share screen | It wants you to install an app or share your screen. This can give a stranger control of your phone. |
| Strong | Keeps you alone and quiet | It tells you to stay on the call or hide this from others. Scammers do this so nobody can warn you. |
| Strong | Electricity cut threat | It threatens to cut your electricity soon. Check your bill only in the official app or office. |
| Strong | Relative or friend in sudden trouble | Someone says they are in trouble and need money now. Call the person on their old number first. |
| Strong | Guaranteed profit | Nobody can promise guaranteed profit. |
| Strong | Suspicious link | The link looks fake or hides where it goes. |
| Strong | Prize, lottery or free money | It promises a prize or money you never applied for. |
| Strong | Easy income offer | It promises easy money for little work. |
| Medium | Asks for personal details | It wants your ID numbers or personal details by message. Scammers can misuse them later. |
| Medium | Pay a fee first | It asks you to pay a small fee first. Real jobs, prizes and loans do not work like this. |
| Medium | Threat to block or stop | It says your account, card or number will be blocked, to make you panic. |
| Medium | Too-easy loan | It offers a loan without normal checks. |
| Medium | KYC / PAN / Aadhaar update | It wants a KYC, PAN or Aadhaar update by message. Do this only at your bank or in its app. |
| Medium | "Verification" story | It says a check or verification is pending but not what it is. Scammers use this to make you reply. |
| Medium | Asks you to send money | It asks you to send money. |
| Medium | Refund or cashback bait | It uses a refund, cashback or reward to make you click or call. |
| Small | Rush and pressure | It pushes you to act fast so you do not stop and think. |
| Small | Has a link | It has a link. Open the official app yourself instead. |

</details>

### Design decisions

| Decision | Reason |
|---|---|
| Rules and a small model, not an LLM | Rules point to the exact words behind a warning. A small local LLM got 15 of 30 explanations wrong or broken, so it is off by default and can never change a verdict. [ADR-001](docs/ADR-001.md) |
| No transformer | A fine-tuned one missed the improvement target we had set in advance. [ADR-002](docs/ADR-002.md) |
| Versioned model releases | Each release packs a model with its settings and hashes. If one fails to load, the app falls back to another. [ADR-003](docs/ADR-003.md) |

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

### From v1 to v3

![Scams missed fell from 13 to 4, and false alarms from 17 to 5, between v1 and v3](docs/images/model-score.png)

These are the two most harmful mistakes: calling a scam Safe, and calling a genuine message a Scam. Adding real reported Indian SMS to the training data reduced both on this test.

![All verdicts for v1, v2 and v3 on the reported Indian SMS and on the older test](reports/versions.png)

The full picture also shows the cost. On the older test, v3 marks more genuine messages Suspicious than v2 did: 18 instead of 6.

### Scam types

![1,988 scam messages drawn as dots, with each of the 9 scam types highlighted in its own box](reports/scam_clusters.png)

Each dot is one scam message, and close dots have a similar meaning. A language model turned each message into numbers, KMeans made 16 groups, and we named them as 9 types. "Other" is spread out because it mixes many kinds of scam.

![Share of unseen scams placed in the right type: 72 percent overall, from 84 percent for bills to 55 percent for OTP](docs/images/cluster-score.png)

On 349 scams that the groups had not seen, 253 landed in the right type (72%). Bill and delivery scams were easiest, OTP scams hardest. The groups only helped to name scam types. They never decide between Scam and Safe.

<details>
<summary><b>The same groups in one compact picture</b></summary>
<br>

![The 9 scam types with the number of messages in each: KYC 358, lottery 308, digital arrest 150, job 147, delivery 138, OTP 130, bill 102, loan 90, other 565](reports/deck_clusters.png)

KYC and account-block scams are the largest named type, with 358 messages. Lottery and prize scams follow with 308.

</details>

<details>
<summary><b>An experiment that changed little: 200 AI-written messages</b></summary>
<br>

![Adding 100 AI-written message pairs barely changed the results](reports/new_data_result.png)

This was the step from v1 to v2, with the classifier alone. Adding 100 AI-written pairs of scam and safe messages moved the India test from 15 to 17 of 20, and changed the older test hardly at all. That is why v3 used real reported messages instead. The note about the transformer in the picture is from that day. It was finished later and was not used.

</details>

All measurements, including failed experiments, are in [RESULTS.md](RESULTS.md). Model history is in the [CHANGELOG](CHANGELOG.md).

## Limits

- "Safe" means no strong sign was found. It is not a guarantee.
- It reads text only. It does not open links, look up numbers or read images.
- It cannot verify who sent a message, so genuine payment reminders may look Suspicious.
- Most Hindi and Hinglish training messages are synthetic.

## Tech stack

| Part | Built with |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Classifier | scikit-learn: TF-IDF and logistic regression |
| Rules and advice | YAML files and regular expressions |
| Scam groups (training only) | multilingual-e5-small, PCA, KMeans |
| Page | Plain HTML, CSS and JavaScript, no framework |
| Tests | pytest and GitHub Actions |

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
| `.github/` | Automatic tests, issue and pull request forms |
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

## What could come next

- More real Hindi and Hinglish messages, shared with permission
- Better detection of new scam styles, the weakest result above
- A larger test set from more than one writer

## Contributing

Ideas, fixes and wrong-verdict reports are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, and never post a private message or a real phone number. For security problems, see [SECURITY.md](SECURITY.md).

## Credits

Built by [Udit Raj](https://github.com/uditraj286) with [Claude](https://claude.com/claude-code) as AI coding assistant. Thanks to the team who helped with the test messages, and to the authors of the open datasets in [DATA.md](DATA.md).

## License

Code is under the [MIT License](LICENSE): you may use, change and share it if you keep the license notice. The datasets keep their own licenses.

> [!IMPORTANT]
> **Lost money to a scam in India?** Call **1930** quickly or report at [cybercrime.gov.in](https://cybercrime.gov.in).
