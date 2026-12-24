# Security

## Reporting a problem

Please do not open a public issue for a security problem. Use **Security → Report a vulnerability** on this repository if it is available. Otherwise, open an issue that only asks for a private contact, without details.

Never include a real OTP, PIN, password, account number or private message in a report.

## What the app does to protect you

- The server listens on `127.0.0.1` only, and rejects other host names.
- Message text is not saved, logged or sent anywhere. Error replies do not repeat it.
- The page loads nothing from other sites (`Content-Security-Policy: default-src 'self'`).
- A final guard blocks any answer that asks for a secret or contains an unknown link.

## Model files

The files in `models/releases/` are Python pickles (`.joblib`). Loading a pickle can run code, so only use model files from a source you trust. Each release stores SHA-256 hashes that catch damaged or mixed-up files. They do not prove who made them.

## If you have been scammed in India

Call **1930** quickly or report at [cybercrime.gov.in](https://cybercrime.gov.in).
