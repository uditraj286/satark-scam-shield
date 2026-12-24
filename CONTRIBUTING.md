# Contributing

## Setup

```bash
uv sync
.venv/bin/python -m pytest -q
```

## Rules that keep the results honest

1. **Never tune on the locked test.** `data/test/team_test.csv` is frozen by hash. Do not change rules or models because of what you see in it.
2. **Write the pass rule first.** Decide what a new model must beat before you look at its result. See [ADR-002](docs/ADR-002.md) for an example that failed and was not shipped.
3. **Only write numbers you measured.** Put the script and the raw output next to the claim.
4. **No private messages.** Use invented names, phone numbers and account numbers.
5. **Check the license.** New data needs a clear license and a row in [DATA.md](DATA.md).

## Changing a rule

Rules are in `config/rules.yaml`. Add at least one scam that should match and one genuine message that should not to `tests/test_rules.py`.

## Changing the model

Releases are never overwritten. Pack a new one, then switch to it:

```bash
.venv/bin/python -m satark.release make v5 "what changed"
.venv/bin/python -m satark.release use v5
```
